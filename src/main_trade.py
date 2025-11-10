from __future__ import annotations
import sys
import traceback

import os
import multiprocessing as mp

import faulthandler
from typing import Optional, Set
import ray
from sqlalchemy import Tuple

from enums.enum_market_trend import EnumMarketTrend
from models.elliott_wave import ElliottWave
from enums.enum_wave_category import to_enum_wave_category
from enums.enum_wave_result import to_wave_result
from enums.enum_wave_type import EnumWaveType, get_all_wave_types, is_valid_enum_wave_type, to_enum_wave_type
from services.data.pg_analysis_result_service import PgAnalysisResultService
from services.data.pg_trading_status_service import PgTradingStatusService
from utils.structure_util import StructureUtil


from enums.enum_timeframe import EnumTimeframe, to_enum_timeframe
from models.job_payload import JobPayload
from services.data.pg_price_service import PgPriceService

from utils.datetime_util import DatetimeUtil
from utils.log_util import LogUtil
from utils.plot_util import PlotUtil
from utils.sys_util import SysUtil
from utils.timeframe_util import TimeframeUtil
from utils.type_util import TypeUtil
from utils.yml_config_util import YmlConfigUtil


#   numba 不要输出调试信息
os.environ["NUMBA_DEBUG"] = "0"
os.environ["NUMBA_LOG_LEVEL"] = "ERROR"

mp.set_start_method("forkserver", force=True)  # force=True 可以覆盖已有设置
faulthandler.enable()

#   最大 cpu 使用核心
config_max_processes = YmlConfigUtil.load_int("scan.config.max_processes", 8)


def is_vscode_debugging():
    return "debugpy" in sys.modules


if is_vscode_debugging():
    print("🐞 正在调试模式（可能是 VSCode 或其他 IDE）")
    ray.init(local_mode=True)
else:
    print("🌼 正常运行")
    ray.init(
        num_cpus=config_max_processes
        # address="auto",
        # runtime_env={
        #     "working_dir": "/Users/de/dewww/dnexts/py-dnexts-elliott-analyzer/src/",
        # },
    )  # 没有 Head 节点，也能启动本机计算
    print(ray.nodes())  # 查看 Ray cluster 节点和 worker 状态


pg_price_service = PgPriceService()
pg_trading_status_service = PgTradingStatusService()


def detect_wave() -> Tuple[Optional[JobPayload], Optional[Set[ElliottWave]]]:
    scan_symbol = YmlConfigUtil.load_string("scan.data_frame.symbol", "BTC/USDT")
    scan_exchange = YmlConfigUtil.load_string("scan.data_frame.exchange", "binance")
    scan_timeframe = to_enum_timeframe(YmlConfigUtil.load_string("scan.data_frame.timeframe", EnumTimeframe.one_week))
    scan_timeframe_stop = to_enum_timeframe(YmlConfigUtil.load_string("scan.data_frame.timeframe_stop", EnumTimeframe.one_hour))
    scan_skip = YmlConfigUtil.load_int("scan.data_frame.skip", 5)

    timestamp_start = 0
    timestamp_end = pg_price_service.query_latest_timestamp(
        symbol=scan_symbol, exchange=scan_exchange, timeframe=scan_timeframe
    )

    #   TODO
    #   必须是有方向的
    all_wave_types = get_all_wave_types()
    for market_trend in [EnumMarketTrend.UPTREND, EnumMarketTrend.DOWNTREND]:
        for wave_type in all_wave_types:

            if not is_valid_enum_wave_type(wave_type):
                raise ValueError(f"无法启动，无效的 wave_type={wave_type}")

            #   ⭐️
            structure_type = to_enum_wave_type(wave_type)

            #
            payload = JobPayload(
                market_trend=market_trend,
                symbol=scan_symbol,
                exchange=scan_exchange,
                timeframe=scan_timeframe,
                timeframe_stop=scan_timeframe_stop,
                skip=scan_skip,
                timestamp_start=timestamp_start,
                timestamp_end=timestamp_end,
            )
            structure_cls_name = StructureUtil.type_to_class_name(structure_type)
            structure_cls = StructureUtil.load_structure_class(class_name=structure_cls_name)
            structure_instance = structure_cls.remote(job_payload=payload)

            #
            win_size_min, win_size_max = StructureUtil.get_safe_candle_range(
                wave_type=structure_type, timeframe=payload.timeframe
            )
            if 0 == win_size_min:
                raise ValueError(f"invalid timeframe[{scan_timeframe}]")

            #
            while True:
                #
                LogUtil.info("🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀")
                LogUtil.info(f"🏀 will start a new ImpulseStructure detection using latest_timestamp={timestamp_end}")

                dataframe_count = pg_price_service.query_dataframe_count(
                    symbol=scan_symbol,
                    exchange=scan_exchange,
                    timeframe=scan_timeframe,
                    timestamp_start=payload.timestamp_start,
                    timestamp_end=payload.timestamp_end,
                )
                if dataframe_count < win_size_max:
                    LogUtil.info(
                        f"💡💡💡 dataframe_count={dataframe_count} is less than win_size_max={win_size_max}, so the constraint on timestamp_start is discarded."
                    )
                    payload.timestamp_start = 0

                #
                #   verified_waves =
                #   [
                #       [MonoWaveUp, MonoWaveDown, MonoWaveUp, MonoWaveDown, MonoWaveUp],
                #       ...
                #   ]
                #
                err, verified_wave_set = ray.get(structure_instance.detect.remote())
                if isinstance(verified_wave_set, set) and len(verified_wave_set) > 0:
                    LogUtil.success("✅ 发现目标")
                    unique_set = set()  #   这个 set 主要是用于除重
                    wave: ElliottWave
                    for wave in verified_wave_set:
                        if not wave:
                            continue

                        if wave in unique_set:
                            LogUtil.warning("🐱 已经存在的波浪，不重复绘制")
                            continue
                        unique_set.add(wave)
                        #
                        # chart_title = (
                        #     f"[{ wave.wave_timestamp_start / 1000 } ~ { wave.wave_timestamp_end / 1000 }] "
                        #     f"cat: { to_enum_wave_category( wave.wave_category ).value } / "
                        #     f"type: { to_enum_wave_type( wave.wave_type ).value } / "
                        #     f"tf: { to_enum_timeframe( wave.timeframe ).value } / "
                        #     f"res: { to_wave_result( wave.wave_result ).value } / "
                        #     f"opt: { wave.wave_option }"
                        # )
                        # PlotUtil.plot_ohlc_chart(elliott_wave=wave, timeframe=scan_timeframe, title=chart_title)
                    #
                    return payload, unique_set
                else:
                    LogUtil.warning(f"⚠️ detect error: {err}")

                #
                count = pg_price_service.query_previous_count(
                    symbol=scan_symbol, exchange=scan_exchange, timeframe=scan_timeframe, timestamp=timestamp_end
                )
                if count is None or count < win_size_min:
                    LogUtil.success(f"😂 数据库用尽，结束扫描！ count={count}, latest_timestamp={timestamp_end}")
                    break

                #
                timestamp_end = pg_price_service.query_previous_timestamp(
                    symbol=scan_symbol, exchange=scan_exchange, timeframe=scan_timeframe, timestamp=timestamp_end
                )

                LogUtil.info(f"⚽️ will start the next detection using latest_timestamp={timestamp_end}")
    #
    return None, None


def lock_trading_status(
    payload: JobPayload,
    elliott_wave: ElliottWave,
):
    trading_status_id: int = pg_trading_status_service.lock_trading(payload=payload, elliott_wave=elliott_wave)
    return trading_status_id


def complete_trading(
    payload: JobPayload,
    elliott_wave: ElliottWave,
    trading_status_id: int,
):
    pass


def is_trading_completed(trading_status_id: int):
    pass


#
#   子浪预测
#
def predict_subwaves(
    payload: JobPayload,
    elliott_wave: ElliottWave,
    trading_status_id: int,
) -> Optional[ElliottWave]:

    child_timeframe = TimeframeUtil.get_child_timeframe(timeframe=payload.timeframe)
    child_timeframe_stop = TimeframeUtil.get_child_timeframe(timeframe=payload.timeframe_stop)
    if child_timeframe_stop is None:
        child_timeframe_stop = payload.timeframe_stop

    timestamp_end = pg_price_service.query_latest_timestamp(
        symbol=payload.symbol,
        exchange=payload.exchange,
        timeframe=child_timeframe,
    )
    child_payload = payload.derive(
        timeframe=child_timeframe,
        timeframe_stop=child_timeframe_stop,
        wave_type=None,
        market_trend=payload.market_trend.opposite(),
        timestamp_start=elliott_wave.wave_timestamp_end,  #   从被锁定的波浪的末端开始
        timestamp_end=timestamp_end,  #   最新日期结束
    )

    err, structure_type_list = StructureUtil.any_allowed_child_structure(
        job_payload=child_payload,
        allowed_structures=[
            EnumWaveType.TRIANGLE_CONTRACTING,
            EnumWaveType.TRIANGLE_EXPANDING,
            EnumWaveType.FLAT,
            EnumWaveType.ZIGZAG,
            EnumWaveType.ZIGZAG_DOUBLE,
            EnumWaveType.ZIGZAG_TRIPLE,
            EnumWaveType.SIDEWAYS_DOUBLE,
            EnumWaveType.SIDEWAYS_TRIPLE,
        ],
    )
    if err is None:
        #   发现目标
        pass

        #
    return None


#
#   查询交易所的订单
#
def get_order(
    payload: JobPayload,
    elliott_wave: ElliottWave,
    trading_status_id: int,
):
    pass


#
#   在交易所下单
#
def place_order(
    payload: JobPayload,
    elliott_wave: ElliottWave,
    trading_status_id: int,
):
    pass


def complete_order(
    payload: JobPayload,
    elliott_wave: ElliottWave,
    trading_status_id: int,
):
    pass


#
#   左侧交易
#
def counter_trend_trading(
    payload: JobPayload,
    elliott_wave: ElliottWave,
    trading_status_id: int,
):
    method_name = "counter_trend_trading"
    if not TypeUtil.is_int(trading_status_id) or trading_status_id <= 0:
        raise ValueError(f"{ method_name } :: invalid trading_status_id={ trading_status_id }")

    #   如果订单被止损
    complete_trading(
        payload=payload,
        elliott_wave=elliott_wave,
        trading_status_id=trading_status_id,
    )

    #   1，获取当前的阶段
    current_following_step: int = pg_trading_status_service.get_current_following_step(id=trading_status_id)

    #
    if 0 == current_following_step:
        #   此时，无订单
        #   1 💎 根据趋势方向下单，设置止损，无法设置止盈
        place_order(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_status_id=trading_status_id,
        )
        #   2 探索第一个子浪
        child_elliott_wave: ElliottWave = predict_subwaves(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_status_id=trading_status_id,
        )
        #   3 探索到第一个子浪后，保存数据库；
        if child_elliott_wave:
            pg_trading_status_service.update_followed_subwave(
                id=trading_status_id,
                subwave=child_elliott_wave,
            )

    elif 1 == current_following_step:
        #   1 此时有订单，✅ 订单结账
        if get_order():
            complete_order(
                payload=payload,
                elliott_wave=elliott_wave,
                trading_status_id=trading_status_id,
            )
        #   2 探索第二个子浪
        child_elliott_wave: ElliottWave = predict_subwaves(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_status_id=trading_status_id,
        )
        #   2 探索到第二个子浪，保存数据库
        if child_elliott_wave:
            pg_trading_status_service.update_followed_subwave(
                id=trading_status_id,
                subwave=child_elliott_wave,
            )
        #   3 第三子浪开始
        #     💎 根据趋势方向下单，设置止损，无法设置止盈
        place_order(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_status_id=trading_status_id,
        )

    elif 2 == current_following_step:
        #   此时有单
        #   1 探索第三个子浪
        child_elliott_wave: ElliottWave = predict_subwaves(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_status_id=trading_status_id,
        )
        #   2 探索到第三个子浪，保存数据库
        if child_elliott_wave:
            pg_trading_status_service.update_followed_subwave(
                id=trading_status_id,
                subwave=child_elliott_wave,
            )

    elif 3 == current_following_step:
        #   此时有订单，✅ 订单结账
        if get_order():
            complete_order(
                payload=payload,
                elliott_wave=elliott_wave,
                trading_status_id=trading_status_id,
            )
        #   1 探索第四子浪
        child_elliott_wave: ElliottWave = predict_subwaves(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_status_id=trading_status_id,
        )
        #   2 探索到第四个子浪，保存数据库
        if child_elliott_wave:
            pg_trading_status_service.update_followed_subwave(
                id=trading_status_id,
                subwave=child_elliott_wave,
            )

    elif 4 == current_following_step:
        #   此时，无订单
        #   1 探索第五子浪
        child_elliott_wave: ElliottWave = predict_subwaves(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_status_id=trading_status_id,
        )
        #   2 探索到第五个子浪，保存数据库
        if child_elliott_wave:
            pg_trading_status_service.update_followed_subwave(
                id=trading_status_id,
                subwave=child_elliott_wave,
            )
        #   结束
        complete_trading(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_status_id=trading_status_id,
        )


def follow_order():
    pass


def call_sleep():
    pass


def main():
    payload: JobPayload
    payload, wave_set = Set[ElliottWave] = detect_wave()
    if wave_set is not None and len(wave_set) > 0:
        wave: ElliottWave
        for wave in wave_set:
            trading_status_id = lock_trading_status(payload=payload, elliott_wave=wave)
            if TypeUtil.is_int(trading_status_id) and trading_status_id > 0:
                #
                while True:
                    if is_trading_completed():
                        break
                    #
                    counter_trend_trading()
                    call_sleep()

    else:
        call_sleep()


# @profile
def main():
    #
    #   remove all images in the images folder
    #
    SysUtil.delete_all_files("images")

    #
    pg_price_service = PgPriceService()
    pg_detect_cache_service = PgAnalysisResultService()

    #   清理缓存
    deleted = pg_detect_cache_service.clear_all()
    print(f"❇️ Deleted { deleted } cache records")

    #
    #   扫描配置
    #
    #   todo
    #   以后从数据库配置中读取
    #    timeframe: "1d" # 开始扫描的timeframe
    #    : "1h"  # 终止扫描的timeframe
    scan_wave_type = YmlConfigUtil.load_string("scan.data_frame.wave_type", None)
    scan_symbol = YmlConfigUtil.load_string("scan.data_frame.symbol", "BTC/USDT")
    scan_exchange = YmlConfigUtil.load_string("scan.data_frame.exchange", "binance")
    scan_timeframe = to_enum_timeframe(YmlConfigUtil.load_string("scan.data_frame.timeframe", EnumTimeframe.one_week))
    scan_timeframe_stop = to_enum_timeframe(YmlConfigUtil.load_string("scan.data_frame.timeframe_stop", EnumTimeframe.one_hour))
    scan_skip = YmlConfigUtil.load_int("scan.data_frame.skip", 15)

    scan_time_start = YmlConfigUtil.load_string("scan.data_frame.time_start", None)  # 允许为空
    scan_time_end = YmlConfigUtil.load_string("scan.data_frame.time_end", None)

    #
    #   解析配置
    #
    timestamp_start = 0
    timestamp_end = 0
    if DatetimeUtil.is_valid_iso_datetime(scan_time_start):
        timestamp_start = DatetimeUtil.iso_to_timestamp(scan_time_start)

    if DatetimeUtil.is_valid_iso_datetime(scan_time_end):
        timestamp_end = DatetimeUtil.iso_to_timestamp(scan_time_end)
    else:
        timestamp_end = pg_price_service.query_latest_timestamp(
            symbol=scan_symbol, exchange=scan_exchange, timeframe=scan_timeframe
        )
    if not DatetimeUtil.is_valid_millisecond_timestamp(timestamp_end):
        raise ValueError(f"无法启动，无效的 latest_timestamp={timestamp_end}")

    #   pivot_timestamps
    scan_pivot_timestamps = YmlConfigUtil.load_array("scan.data_frame.pivot_timestamps", None)

    if not is_valid_enum_wave_type(scan_wave_type):
        raise ValueError(f"无法启动，无效的 scan_wave_type={scan_wave_type}")
    if scan_time_end is None:
        raise ValueError(f"无法启动，无效的 scan_time_end={scan_time_end}")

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
    # timeframe = EnumTimeframe.ONE_DAY
    # timeframe_stop = EnumTimeframe.ONE_HOUR

    # timeframe = EnumTimeframe.FOUR_HOURS
    # timeframe_stop = EnumTimeframe.ONE_HOUR
    # timestamp_start = DatetimeUtil.iso_to_timestamp("2025-09-01 12:00:00")
    # timestamp_end = DatetimeUtil.iso_to_timestamp("2025-09-19 20:00:00")
    # structure_type = EnumWaveType.IMPULSE  #   ⭐️
    # structure_type = EnumWaveType.ZIGZAG_TRIPLE  #   ⭐️

    structure_type = to_enum_wave_type(scan_wave_type)  #   ⭐️

    #
    payload = JobPayload(
        symbol=scan_symbol,
        exchange=scan_exchange,
        timeframe=scan_timeframe,
        timeframe_stop=scan_timeframe_stop,
        skip=scan_skip,
        timestamp_start=timestamp_start,
        timestamp_end=timestamp_end,
    )
    if scan_pivot_timestamps is not None:
        #   用户指定 pivot_timestamp_dict
        scan_pivot_timestamps = DatetimeUtil.iso_to_timestamps(scan_pivot_timestamps)
        if JobPayload.is_valid_pivot_timestamps(scan_pivot_timestamps):
            payload = payload.derive(
                pivot_timestamp_dict={
                    scan_timeframe: scan_pivot_timestamps,
                }
            )

    structure_cls_name = StructureUtil.type_to_class_name(structure_type)
    structure_cls = StructureUtil.load_structure_class(class_name=structure_cls_name)
    structure_instance = structure_cls.remote(job_payload=payload)

    #
    win_size_min, win_size_max = StructureUtil.get_safe_candle_range(wave_type=structure_type, timeframe=payload.timeframe)
    if 0 == win_size_min:
        raise ValueError(f"invalid timeframe[{scan_timeframe}]")

    #
    unique_set = set()  #   这个 set 主要是用于除重
    while True:
        #
        LogUtil.info("🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀")
        LogUtil.info(f"🏀 will start a new ImpulseStructure detection using latest_timestamp={timestamp_end}")

        dataframe_count = pg_price_service.query_dataframe_count(
            symbol=scan_symbol,
            exchange=scan_exchange,
            timeframe=scan_timeframe,
            timestamp_start=payload.timestamp_start,
            timestamp_end=payload.timestamp_end,
        )
        if dataframe_count < win_size_max:
            LogUtil.info(
                f"💡💡💡 dataframe_count={dataframe_count} is less than win_size_max={win_size_max}, so the constraint on timestamp_start is discarded."
            )
            payload.timestamp_start = 0

        #
        #   verified_waves =
        #   [
        #       [MonoWaveUp, MonoWaveDown, MonoWaveUp, MonoWaveDown, MonoWaveUp],
        #       ...
        #   ]
        #
        err, verified_wave_set = ray.get(structure_instance.detect.remote())
        if isinstance(verified_wave_set, set) and len(verified_wave_set) > 0:
            LogUtil.success("✅ 发现目标")
            wave: ElliottWave
            for wave in verified_wave_set:
                if not wave:
                    continue

                if wave in unique_set:
                    LogUtil.warning("🐱 已经存在的波浪，不重复绘制")
                    continue
                unique_set.add(wave)
                #
                chart_title = (
                    f"[{ wave.wave_timestamp_start / 1000 } ~ { wave.wave_timestamp_end / 1000 }] "
                    f"cat: { to_enum_wave_category( wave.wave_category ).value } / "
                    f"type: { to_enum_wave_type( wave.wave_type ).value } / "
                    f"tf: { to_enum_timeframe( wave.timeframe ).value } / "
                    f"res: { to_wave_result( wave.wave_result ).value } / "
                    f"opt: { wave.wave_option }"
                )
                PlotUtil.plot_ohlc_chart(elliott_wave=wave, timeframe=scan_timeframe, title=chart_title)
        else:
            LogUtil.warning(f"⚠️ dectect error: {err}")

        #   手动垃圾处理
        # gc.collect()

        #
        count = pg_price_service.query_previous_count(
            symbol=scan_symbol, exchange=scan_exchange, timeframe=scan_timeframe, timestamp=timestamp_end
        )
        if count is None or count < win_size_min:
            LogUtil.success(f"😂 数据库用尽，结束扫描！ count={count}, latest_timestamp={timestamp_end}")
            break

        #
        timestamp_end = pg_price_service.query_previous_timestamp(
            symbol=scan_symbol, exchange=scan_exchange, timeframe=scan_timeframe, timestamp=timestamp_end
        )

        LogUtil.info(f"⚽️ will start the next detection using latest_timestamp={timestamp_end}")


#
#   主程序入口
#
if __name__ == "__main__":
    try:
        main()

        # 确保释放资源
        ray.shutdown()

    except Exception as e:
        LogUtil.error("The program crashed, an exception was caught: %s", str(e))
        LogUtil.error(traceback.format_exc())
    finally:
        LogUtil.stop()
