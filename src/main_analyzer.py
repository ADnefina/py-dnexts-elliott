from __future__ import annotations
import sys
import time
import traceback
import gc

import cProfile
import pstats
from pstats import SortKey
import atexit
import os
import multiprocessing as mp

import faulthandler
import ray
from ray.exceptions import ActorDiedError, RayTaskError


from database import create_database_engine, create_session_provider
from models.elliott_wave import ElliottWave
from dnextsutils.enums import to_dnexts_enum_wave_category
from dnextsutils.enums import to_dnexts_enum_wave_result
from dnextsutils.enums import is_valid_dnexts_enum_wave_type, to_dnexts_enum_wave_type
from services.data.pg_analysis_service import PgAnalysisService
from structures.structure_base import StructureBase
from utils.structure_util import StructureUtil


from dnextsutils.enums import DNextsEnumTimeframe, to_dnexts_enum_timeframe
from dnextsutils.utils import DNextsRuntimeUtil
from models.job_payload import JobPayload
from services.data.pg_price_service import PgPriceService

from dnextsutils.utils import DNextsDatetimeUtil
from dnextsutils.utils import DNextsLogUtil
from utils.plot_util import PlotUtil
from dnextsutils.utils import DNextsSysUtil
from dnextsutils.utils import DNextsYmlConfigUtil
from utils.analysis_event_logger import AnalysisEventLogger
from utils.analysis_log_context import payload_context, prefix_timestamp_range, result_summary, summarize_error

from dnextscompute import ComputeDatabase, PgRunAgent, RunCheckpoint, RayRunControl
from dnextscompute import StopRequestedError, EnumComputeCommandType


#   numba 不要输出调试信息
os.environ["NUMBA_DEBUG"] = "0"
os.environ["NUMBA_LOG_LEVEL"] = "ERROR"

mp.set_start_method("forkserver", force=True)  # force=True 可以覆盖已有设置
faulthandler.enable()

#   最大 cpu 使用核心
config_max_processes = DNextsYmlConfigUtil.load_int("scan.config.max_processes", 8)


def is_vscode_debugging():
    return "debugpy" in sys.modules


if is_vscode_debugging():
    print("🐞 正在调试模式（可能是 VSCode 或其他 IDE）")
    ray.init(
        local_mode=True,
        _system_config={"metrics_report_interval_ms": 0},
    )
else:
    print("🌼 正常运行")
    ray.init(
        num_cpus=config_max_processes,
        include_dashboard=False,
        # _system_config={"metrics_report_interval_ms": 0},
        # _metrics_export_port=None,
        # address="auto",
        # runtime_env={
        #     "working_dir": "/Users/de/dewww/dnexts/py-dnexts-elliott-analyzer/src/",
        # },
    )  # 没有 Head 节点，也能启动本机计算
    print(ray.nodes())  # 查看 Ray cluster 节点和 worker 状态

enable_profiler = DNextsYmlConfigUtil.load_bool("profiler.enable", False)
if enable_profiler:
    # 获取当前项目路径（只保留这个目录下的函数）
    PROJECT_DIR = os.path.abspath(os.path.dirname(__file__))

    # 1. 创建性能分析器
    profiler = cProfile.Profile()
    profiler.enable()

    # 2. 程序退出时自动输出结果
    def print_profile_results():
        print("\n=== 性能分析结果（仅显示项目代码，按总耗时排序） ===")
        stats = pstats.Stats(profiler).sort_stats(SortKey.TIME)

        # 过滤条件：只保留文件路径包含 PROJECT_DIR 的记录
        def is_project_func(func_info):
            filename = func_info[0]
            return PROJECT_DIR in os.path.abspath(filename)

        stats_list = [entry for entry in stats.stats.items() if is_project_func(entry[0])]

        # 打印
        for idx, (func, (cc, nc, tt, ct, callers)) in enumerate(
            sorted(stats_list, key=lambda x: x[1][2], reverse=True)[:10], start=1
        ):
            filename, lineno, funcname = func
            print(f"{idx:>2}. {os.path.relpath(filename, PROJECT_DIR)}:{lineno} -> {funcname}")
            print(f"    调用次数: {nc}, 本函数耗时: {tt:.6f}s, 总耗时: {ct:.6f}s\n")

        # 保存结果以便可视化
        stats.dump_stats("profile_results.prof")
        print("\n性能数据已保存到 profile_results.prof，可用 snakeviz 查看：")
        print("    snakeviz profile_results.prof")

    atexit.register(print_profile_results)


# @profile
def run_analyzer():
    #
    #   remove all images in the images folder
    #
    DNextsSysUtil.delete_all_files("logs")
    DNextsSysUtil.delete_all_files("images")

    #
    pg_price_service = PgPriceService()
    pg_analysis_service = PgAnalysisService()
    analysis_run_id = AnalysisEventLogger.current_run_id()

    #   清理缓存
    deleted = pg_analysis_service.clear_all()
    print(f"❇️ Deleted { deleted } cache records")

    #
    #   扫描配置
    #
    #   todo
    #   以后从数据库配置中读取
    #    timeframe: "1d" # 开始扫描的timeframe
    #    : "1h"  # 终止扫描的timeframe
    scan_wave_types = DNextsYmlConfigUtil.load_array("scan.data_frame.wave_types", None)
    if not isinstance(scan_wave_types, list) or 0 == len(scan_wave_types):
        raise ValueError(f"invalid scan_wave_types={ scan_wave_types }")
    for scan_wave_type in scan_wave_types:
        if not is_valid_dnexts_enum_wave_type(scan_wave_type):
            raise ValueError(f"invalid scan_wave_types.scan_wave_type={ scan_wave_type }")

    #
    scan_compute_window_max_level = DNextsYmlConfigUtil.load_string("scan.config.compute_window_max_level", "normal")
    scan_min_candles = DNextsYmlConfigUtil.load_int("scan.config.min_candles", 3)

    #
    scan_pair = DNextsYmlConfigUtil.load_string("scan.data_frame.pair", "BTC/USDT")
    scan_exchange = DNextsYmlConfigUtil.load_string("scan.data_frame.exchange", "binance")
    scan_timeframe = to_dnexts_enum_timeframe(DNextsYmlConfigUtil.load_string("scan.data_frame.timeframe", DNextsEnumTimeframe.one_week))
    scan_timeframe_stop = to_dnexts_enum_timeframe(DNextsYmlConfigUtil.load_string("scan.data_frame.timeframe_stop", DNextsEnumTimeframe.one_hour))
    scan_skip = DNextsYmlConfigUtil.load_int("scan.data_frame.skip", 15)

    scan_time_start = DNextsYmlConfigUtil.load_string("scan.data_frame.time_start", None)  # 允许为空
    scan_time_end = DNextsYmlConfigUtil.load_string("scan.data_frame.time_end", None)

    scan_max_queries_per_wave_type = DNextsYmlConfigUtil.load_int(
        "scan.data_frame.max_queries_per_wave_type",
        0,
    )
    scan_max_found_per_wave_type = DNextsYmlConfigUtil.load_int(
        "scan.data_frame.max_found_per_wave_type",
        0,
    )
    if scan_max_queries_per_wave_type < 0:
        raise ValueError(f"invalid scan_max_queries_per_wave_type={scan_max_queries_per_wave_type}")

    if scan_max_found_per_wave_type < 0:
        raise ValueError(f"invalid scan_max_found_per_wave_type={scan_max_found_per_wave_type}")

    #
    #   解析配置
    #
    timestamp_start = 0
    timestamp_end = 0
    if DNextsDatetimeUtil.is_valid_iso_datetime(scan_time_start):
        timestamp_start = DNextsDatetimeUtil.iso_to_timestamp(scan_time_start)

    if DNextsDatetimeUtil.is_valid_iso_datetime(scan_time_end):
        timestamp_end = DNextsDatetimeUtil.iso_to_timestamp(scan_time_end)
    else:
        timestamp_end = pg_price_service.query_latest_timestamp(
            pair=scan_pair, exchange=scan_exchange, timeframe=scan_timeframe
        )
    if not DNextsDatetimeUtil.is_valid_millisecond_timestamp(timestamp_end):
        raise ValueError(f"无法启动，无效的 latest_timestamp={timestamp_end}")

    #   pivot_timestamps
    scan_pivot_timestamps = DNextsYmlConfigUtil.load_array("scan.data_frame.pivot_timestamps", None)

    # latest_timestamp = 1752508800000  #   4H | 2025年7月14日 16:00:00
    # latest_timestamp = 1513526400000  #   2017年12月18日
    # latest_timestamp = 1736467200000
    # latest_timestamp = 1651449600000

    # latest_timestamp = 1626652800000
    # latest_timestamp = 1636329600000  #   2021-11-08
    # latest_timestamp = 1636905600000  #   2021年11月15日 00:00:00
    # latest_timestamp = 1643558400000  #   2022年1月31日
    # latest_timestamp = 1737619200000  #   2025年01月20日
    # latest_timestamp = 1738348800000  #   2025年02月01日

    # timestamp_start = 1630886400000
    # latest_timestamp = 1632096000000
    # timeframe = DNextsEnumTimeframe.ONE_DAY
    # timeframe_stop = DNextsEnumTimeframe.ONE_HOUR

    # timeframe = DNextsEnumTimeframe.FOUR_HOURS
    # timeframe_stop = DNextsEnumTimeframe.ONE_HOUR
    # timestamp_start = DNextsDatetimeUtil.iso_to_timestamp("2025-09-01 12:00:00")
    # timestamp_end = DNextsDatetimeUtil.iso_to_timestamp("2025-09-19 20:00:00")
    # structure_type = DNextsEnumWaveType.IMPULSE  #   ⭐️
    # structure_type = DNextsEnumWaveType.ZIGZAG_TRIPLE  #   ⭐️

    #
    base_payload = JobPayload(
        log_run_id=analysis_run_id,
        pair=scan_pair,
        exchange=scan_exchange,
        timeframe=scan_timeframe,
        timeframe_stop=scan_timeframe_stop,
        skip=scan_skip,
        timestamp_start=timestamp_start,
        timestamp_end=timestamp_end,
    )
    AnalysisEventLogger.emit(
        "SCAN_CONFIG",
        payload_context(
            base_payload,
            scan_wave_types=[str(wave_type) for wave_type in scan_wave_types],
            compute_window_max_level=scan_compute_window_max_level,
            max_queries_per_wave_type=scan_max_queries_per_wave_type,
            max_found_per_wave_type=scan_max_found_per_wave_type,
            min_candles=scan_min_candles,
        ),
    )
    if scan_pivot_timestamps is not None:
        #   用户指定 pivot_timestamp_dict
        scan_pivot_timestamps = DNextsDatetimeUtil.iso_to_timestamps(scan_pivot_timestamps)
        if JobPayload.is_valid_pivot_timestamps(scan_pivot_timestamps):
            base_payload = base_payload.derive(
                pivot_timestamp_dict={
                    scan_timeframe: scan_pivot_timestamps,
                }
            )

    #
    #   扫描每一种可能的波浪类型
    #
    initial_timestamp_end = timestamp_end
    for scan_wave_type in scan_wave_types:
        timestamp_end = initial_timestamp_end
        scan_query_count = 0
        scan_found_count = 0

        #   run checkpoint
        RunCheckpoint.check()

        structure_type = to_dnexts_enum_wave_type(scan_wave_type)  #   ⭐️
        structure_cls_name = StructureUtil.type_to_class_name(structure_type)
        structure_cls: StructureBase = StructureUtil.load_structure_class(class_name=structure_cls_name)

        #
        compute_window = StructureUtil.calc_compute_window(
            wave_type=structure_type,
            timeframe=base_payload.timeframe,
            skip=base_payload.skip,
            min_candles=scan_min_candles,
        )
        DNextsLogUtil.info(f"💎 compute_window={compute_window.as_dict()}, " f"max_level={scan_compute_window_max_level}")
        #   TODO
        #   compute_window 增加 is_valid 函数

        #
        unique_set = set()  #   这个 set 主要是用于除重
        while True:
            if scan_max_queries_per_wave_type > 0 and scan_query_count >= scan_max_queries_per_wave_type:
                DNextsLogUtil.success(
                    f"🔚 reach max query limit for scan_wave_type={scan_wave_type}, "
                    f"scan_query_count={scan_query_count}, "
                    f"max={scan_max_queries_per_wave_type}"
                )
                break

            # 1. 当前 timestamp_end 只计数一次
            scan_query_count += 1

            #   run checkpoint
            RunCheckpoint.check()

            #
            DNextsLogUtil.info("🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀")
            DNextsLogUtil.info(
                prefix_timestamp_range(
                    f"🏀 will start a new ImpulseStructure detection using latest_timestamp={timestamp_end}",
                    timestamp_start,
                    timestamp_end,
                )
            )
            scan_id = f"{scan_pair}-{scan_exchange}-{scan_timeframe.value}-{structure_type.value}-{timestamp_end}"
            AnalysisEventLogger.emit(
                "SCAN_ATTEMPT_START",
                payload_context(
                    base_payload,
                    scan_id=scan_id,
                    scan_wave_type=structure_type,
                    timestamp_end=timestamp_end,
                    query_index=scan_query_count,
                ),
            )

            last_err = None
            verified_wave_set = None
            hit_payload = None
            hit_compute_window_level = None
            hit_compute_window_max = None
            attempt_summaries = []
            # 2. 同一个 timestamp_end 下逐级尝试
            for compute_window_level, compute_window_max in compute_window.iter_until(scan_compute_window_max_level):
                attempt_id = f"{scan_id}-{compute_window_level}"
                loop_payload = base_payload.derive(
                    timestamp_end=timestamp_end,
                    job_id=None,
                    child_timeframe=None,
                    parent_job_id=None,
                    parent_candidate_id=None,
                    log_scan_id=scan_id,
                    log_attempt_id=attempt_id,
                    compute_window_level=compute_window_level,
                    compute_window_min=compute_window.min,
                    compute_window_max=compute_window_max,
                )
                DNextsLogUtil.info(
                    prefix_timestamp_range(
                        (
                            f"🧮 try compute_window_level={compute_window_level}, "
                            f"win_size_min={compute_window.min}, win_size_max={compute_window_max}, "
                            f"timestamp_start={loop_payload.timestamp_start}, timestamp_end={loop_payload.timestamp_end}"
                        ),
                        loop_payload.timestamp_start,
                        loop_payload.timestamp_end,
                    )
                )
                dataframe_count = pg_price_service.query_dataframe_count(
                    pair=scan_pair,
                    exchange=scan_exchange,
                    timeframe=scan_timeframe,
                    timestamp_start=loop_payload.timestamp_start,
                    timestamp_end=loop_payload.timestamp_end,
                )
                if dataframe_count < compute_window_max:
                    DNextsLogUtil.info(
                        f"💡 dataframe_count={dataframe_count} is less than "
                        f"compute_window_max={compute_window_max}, so timestamp_start is discarded."
                    )
                    loop_payload.timestamp_start = 0

                #
                #   verified_waves =
                #   [
                #       [MonoWaveUp, MonoWaveDown, MonoWaveUp, MonoWaveDown, MonoWaveUp],
                #       ...
                #   ]
                #
                structure_instance: StructureBase = structure_cls(job_payload=loop_payload)
                err, verified_wave_set = structure_instance.detect()
                last_err = err
                attempt_summary = {
                    "attempt_id": attempt_id,
                    "compute_window_level": compute_window_level,
                    "compute_window_max": compute_window_max,
                    "job_id": loop_payload.job_id,
                    **result_summary(err, verified_wave_set),
                }
                attempt_summaries.append(attempt_summary)

                if isinstance(verified_wave_set, set) and len(verified_wave_set) > 0:
                    hit_payload = loop_payload
                    break

            #
            # 3. 内层所有窗口结束后，再统一处理成功/失败
            #
            if isinstance(verified_wave_set, set) and len(verified_wave_set) > 0:
                # 处理 unique_set / scan_found_count / plot
                hit_compute_window_level = compute_window_level
                hit_compute_window_max = compute_window_max
                DNextsLogUtil.success(
                    f"✅ found target, compute_window_level={hit_compute_window_level}, "
                    f"compute_window_max={hit_compute_window_max}"
                )
                AnalysisEventLogger.emit(
                    "SCAN_FOUND",
                    payload_context(
                        hit_payload,
                        scan_id=scan_id,
                        attempts=attempt_summaries,
                        compute_window_level=hit_compute_window_level,
                        compute_window_max=hit_compute_window_max,
                        found_count=len(verified_wave_set),
                    ),
                )
                wave: ElliottWave
                for wave in verified_wave_set:
                    if not wave:
                        continue

                    if wave in unique_set:
                        DNextsLogUtil.warning("🐱 已经存在的波浪，不重复绘制")
                        continue
                    unique_set.add(wave)
                    scan_found_count += 1  #   增加成功计数器

                    #
                    chart_title = (
                        f"[{ wave.wave_timestamp_start / 1000 } ~ { wave.wave_timestamp_end / 1000 }] "
                        f"cat: { to_dnexts_enum_wave_category( wave.wave_category ).value } / "
                        f"type: { to_dnexts_enum_wave_type( wave.wave_type ).value } / "
                        f"tf: { to_dnexts_enum_timeframe( wave.timeframe ).value } / "
                        f"res: { to_dnexts_enum_wave_result( wave.wave_result ).value } / "
                        f"opt: { wave.wave_option }"
                    )
                    PlotUtil.plot_ohlc_chart(elliott_wave=wave, timeframe=scan_timeframe, title=chart_title)
            else:
                DNextsLogUtil.warning(f"⚠️ detect error: {last_err}")
                AnalysisEventLogger.emit(
                    "SCAN_ATTEMPT_END",
                    payload_context(
                        base_payload,
                        scan_id=scan_id,
                        timestamp_end=timestamp_end,
                        result="FAIL",
                        attempts=attempt_summaries,
                        error_summary=summarize_error(last_err),
                    ),
                    level="WARNING",
                )

            #   判断是否达到最大成功发现计数器
            if scan_max_found_per_wave_type > 0 and scan_found_count >= scan_max_found_per_wave_type:
                DNextsLogUtil.success(
                    f"🎯 reach max found limit for scan_wave_type={scan_wave_type}, "
                    f"scan_found_count={scan_found_count}, "
                    f"max={scan_max_found_per_wave_type}"
                )
                break

            #   手动垃圾处理
            DNextsRuntimeUtil.maybe_collect_garbage()  # 强制进行垃圾回收

            # 4. 当前 timestamp_end 的所有窗口都处理完，最后才移动 timestamp
            count, previous_timestamp = pg_price_service.query_previous_scan_state(
                pair=scan_pair,
                exchange=scan_exchange,
                timeframe=scan_timeframe,
                timestamp=timestamp_end,
            )
            if count is None or count < compute_window.min:
                DNextsLogUtil.success(f"😂 数据库用尽，结束扫描！ count={count}, latest_timestamp={timestamp_end}")
                break
            if not DNextsDatetimeUtil.is_valid_millisecond_timestamp(previous_timestamp):
                DNextsLogUtil.success(
                    f"😂 数据库用尽，结束扫描！ previous_timestamp={previous_timestamp}, latest_timestamp={timestamp_end}"
                )
                break

            #
            timestamp_end = previous_timestamp

            #
            DNextsLogUtil.info(f"⚽️ will start the next detection using latest_timestamp={timestamp_end}")
            # break


def main():

    if is_vscode_debugging():
        return run_analyzer()

    #
    #   正式运行
    #
    engine = create_database_engine()
    session_factory = create_session_provider()
    ComputeDatabase.init(engine=engine, session_factory=session_factory)

    #
    #   agent id
    #
    # ⭐全局控制 Actor
    run_agent_ctrl = RayRunControl.create_global()

    def _pg_run_agent_on_command(cmd_type: EnumComputeCommandType, args: dict):
        print(f"🌈🌈🌈 cmd_type={ cmd_type }, args={ args }")
        if cmd_type == EnumComputeCommandType.start:
            print(f"🌈🌈🌈🐶 cmd_type={ cmd_type }, args={ args }, will set the status to 'Started'")
            run_agent_ctrl.start()
            print(f"🌈🌈🌈✅ cmd_type={ cmd_type }, args={ args }, already set")
        elif cmd_type == EnumComputeCommandType.stop:
            print(f"🌈🌈🌈🐶 cmd_type={ cmd_type }, args={ args }, set the status to 'Stopped'")
            run_agent_ctrl.stop()
            print(f"🌈🌈🌈✅ cmd_type={ cmd_type }, args={ args }, already set")

    run_agent = PgRunAgent(
        agent_id=DNextsYmlConfigUtil.load_string("agent.agent_id", None),
        on_command=_pg_run_agent_on_command,
    )
    run_agent.start()

    while True:
        # stop 状态下阻塞等待 start
        print("⏳⏳⏳ waiting for start command...")
        # _pg_run_agent.wait_until_running()
        run_agent_ctrl.wait_until_running()

        print("✅✅✅ received start, begin business task")
        ray_task_start_time = time.time()

        try:
            run_analyzer()
        except StopRequestedError:
            print("🛑 task stopped safely by user/agent")
        except RayTaskError as e:
            cause = e.cause
            if isinstance(cause, StopRequestedError):
                print("🛑 stopped safely (ray task)")
            else:
                print("🔥 Ray task failed:", repr(cause))
                raise
        except ActorDiedError as e:
            # init 阶段死亡
            if "StopRequestedError" in str(e):
                print("🛑 stopped safely during actor creation")
            else:
                raise
        except Exception as e:
            print("🔥 unexpected driver error:", e)
            raise

        #
        ray_task_end_time = time.time()
        elapsed_ms = (ray_task_end_time - ray_task_start_time) * 1000
        seconds = int(elapsed_ms // 1000)
        milliseconds = int(elapsed_ms % 1000)
        print(f"⏰⏰⏰ Execution time: {seconds}s,{milliseconds}ms")

        # 防止 CPU 空转
        time.sleep(0.5)

        #   分析完后自动停止
        run_agent_ctrl.stop()
        print(f"🌈🌈🌈🍺 switch to 'Stopped' automatically after a single analysis.")


#
#   主程序入口
#
if __name__ == "__main__":
    #   默认 Linux 是 fork，安全起见可以显式设定
    # mp.set_start_method("fork")
    # mp.set_start_method("spawn", force=True)
    # mp.set_start_method("forkserver")  # 或 "spawn"

    try:
        # monitor_memory_growth(main, growth_limit=10, max_depth=5)
        main()

    except Exception as e:
        DNextsLogUtil.error("The program crashed, an exception was caught: %s", str(e))
        DNextsLogUtil.error(traceback.format_exc())
        raise

    finally:
        # 确保释放资源
        ray.shutdown()

    #
    # 手动触发垃圾回收
    #
    DNextsRuntimeUtil.maybe_collect_garbage()  # 强制进行垃圾回收

    # 获取当前未回收的对象列表
    for obj in gc.garbage:
        print(obj)
