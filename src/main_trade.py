from __future__ import annotations
import json
import sys
import time
import traceback

import os
import multiprocessing as mp

import faulthandler
from typing import Any, Dict, List, Optional, Tuple

import ray

from entities.tradings import Tradings
from dnextsutils.enums import DNextsEnumMarketTrend, is_valid_dnexts_enum_market_trend, to_dnexts_enum_market_trend
from enums.tradings.enum_order_side import EnumOrderSide
from enums.tradings.enum_order_type import EnumOrderType
from models.elliott_wave import ElliottWave, is_valid_elliott_wave
from dnextsutils.enums import is_valid_dnexts_enum_wave_category
from dnextsutils.enums import (
    DNextsEnumWaveType,
    get_all_dnexts_wave_types,
    get_dnexts_wave_types_with_wave_count,
    is_valid_dnexts_enum_wave_type,
    to_dnexts_enum_wave_type,
)
from models.tradings.trading_pair import TradingPair
from services.data.pg_trading_order_service import PgTradingOrderService
from services.data.pg_trading_service import PgTradingService
from structures.structure_base import StructureBase
from tradings.brokers.broker_binance import BrokerBinance
from utils.broker_util import BrokerUtil
from dnextsutils.utils import DNextsConsoleUtil, DNextsDatetimeUtil
from utils.structure_util import StructureUtil


from dnextsutils.enums import DNextsEnumTimeframe, to_dnexts_enum_timeframe
from models.job_payload import JobPayload
from services.data.pg_price_service import PgPriceService

from dnextsutils.utils import DNextsLogUtil
from dnextsutils.utils import DNextsTimeframeUtil
from dnextsutils.utils import DNextsTypeUtil
from dnextsutils.utils import DNextsYmlConfigUtil
from utils.analysis_event_logger import AnalysisEventLogger
from utils.analysis_log_context import payload_context, prefix_timestamp_range, result_summary, summarize_error

from dnextscompute import PgRunAgent
from dnextscompute import set_run_token, get_run_token


#
#   agent id
#
def _pg_run_agent_on_command(cmd_name: str, args: dict):
    print(f"🌈🌈🌈 cmd_name={ cmd_name }, args={ args }")


_pg_run_agent = PgRunAgent(
    agent_id=DNextsYmlConfigUtil.load_string("agent.agent_id", None),
    on_command=_pg_run_agent_on_command,
)
_pg_run_agent.start()

# ⭐全局注入 RunToken
set_run_token(_pg_run_agent)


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
    DNextsConsoleUtil.info("🐞 正在调试模式（可能是 VSCode 或其他 IDE）")
    ray.init(
        local_mode=True,
        _system_config={"metrics_report_interval_ms": 0},
    )
else:
    DNextsConsoleUtil.info("🌼 正常运行")
    ray.init(
        num_cpus=config_max_processes,
        _system_config={"metrics_report_interval_ms": 0},
        # address="auto",
        # runtime_env={
        #     "working_dir": "/Users/de/dewww/dnexts/py-dnexts-elliott-analyzer/src/",
        # },
    )  # 没有 Head 节点，也能启动本机计算
    DNextsConsoleUtil.info(ray.nodes())  # 查看 Ray cluster 节点和 worker 状态


broker_binance = BrokerBinance()
pg_price_service = PgPriceService()
pg_trading_service = PgTradingService()
pg_trading_order_service = PgTradingOrderService()

const_leverage = DNextsYmlConfigUtil.load_int("brokers.binance.leverage", 5)
const_risk_tolerance = DNextsYmlConfigUtil.load_float("brokers.binance.risk_tolerance", 0.1)


def detect_main_wave(
    timestamp_start: Optional[int] = None,
    timestamp_end: Optional[int] = None,
    market_trends: Optional[List[DNextsEnumMarketTrend]] = None,
    wave_types: Optional[List[DNextsEnumWaveType]] = None,
) -> Tuple[Optional[JobPayload], Optional[ElliottWave]]:
    method_name = "detect_main_wave"
    analysis_run_id = AnalysisEventLogger.current_run_id()

    scan_compute_window_max_level = DNextsYmlConfigUtil.load_string("scan.config.compute_window_max_level", "normal")
    scan_min_candles = DNextsYmlConfigUtil.load_int("scan.config.min_candles", 3)

    scan_pair = DNextsYmlConfigUtil.load_string("scan.data_frame.pair", "BTC/USDT")
    scan_exchange = DNextsYmlConfigUtil.load_string("scan.data_frame.exchange", "binance")
    scan_timeframe = to_dnexts_enum_timeframe(
        DNextsYmlConfigUtil.load_string("scan.data_frame.timeframe", DNextsEnumTimeframe.one_week)
    )
    scan_timeframe_stop = to_dnexts_enum_timeframe(
        DNextsYmlConfigUtil.load_string("scan.data_frame.timeframe_stop", DNextsEnumTimeframe.one_hour)
    )
    scan_skip = DNextsYmlConfigUtil.load_int("scan.data_frame.skip", 5)
    scan_max_queries_per_wave_type = DNextsYmlConfigUtil.load_int(
        "scan.data_frame.max_queries_per_wave_type",
        0,
    )
    scan_max_found_per_wave_type = DNextsYmlConfigUtil.load_int(
        "scan.data_frame.max_found_per_wave_type",
        0,
    )
    if scan_max_queries_per_wave_type < 0:
        raise ValueError(f"{ method_name } invalid scan_max_queries_per_wave_type={scan_max_queries_per_wave_type}")
    if scan_max_found_per_wave_type < 0:
        raise ValueError(f"{ method_name } invalid scan_max_found_per_wave_type={scan_max_found_per_wave_type}")

    #   参数组合
    scan_timestamp_start = timestamp_start if DNextsTypeUtil.is_int(timestamp_start) else 0
    if not DNextsTypeUtil.is_int(timestamp_end):
        timestamp_end = pg_price_service.query_latest_timestamp(
            pair=scan_pair, exchange=scan_exchange, timeframe=scan_timeframe
        )
    if not DNextsDatetimeUtil.is_valid_millisecond_timestamp(timestamp_end):
        raise ValueError(f"{ method_name } invalid timestamp_end={ timestamp_end }")

    if isinstance(market_trends, list):
        if not all(is_valid_dnexts_enum_market_trend(mt) for mt in market_trends):
            raise ValueError(f"{ method_name } invalid market_trends={ market_trends }")
        scan_all_market_trends = market_trends
    else:
        scan_all_market_trends = [DNextsEnumMarketTrend.UPTREND, DNextsEnumMarketTrend.DOWNTREND]

    if isinstance(wave_types, list):
        if not all(is_valid_dnexts_enum_wave_type(wt) for wt in wave_types):
            raise ValueError(f"{ method_name } invalid wave_types={ wave_types }")
        scan_all_main_wave_types = wave_types
    else:
        #   默认扫描的 必须是有明确方向的波浪
        scan_all_main_wave_types = [
            DNextsEnumWaveType.IMPULSE,
            DNextsEnumWaveType.DIAGONAL_LEADING,
            DNextsEnumWaveType.DIAGONAL_ENDING,
            DNextsEnumWaveType.ZIGZAG,
            DNextsEnumWaveType.ZIGZAG_DOUBLE,
            DNextsEnumWaveType.ZIGZAG_TRIPLE,
        ]

    #
    main_combinations = [
        (market_trend, wave_type)
        for market_trend in scan_all_market_trends
        for wave_type in scan_all_main_wave_types  #   两个方向组合
    ]

    initial_timestamp_end = timestamp_end
    for market_trend, wave_type in main_combinations:
        if not is_valid_dnexts_enum_market_trend(market_trend):
            raise ValueError(f"{ method_name } 无法启动，无效的 market_trend={market_trend}")
        if not is_valid_dnexts_enum_wave_type(wave_type):
            raise ValueError(f"{ method_name } 无法启动，无效的 wave_type={wave_type}")

        #
        timestamp_end = initial_timestamp_end
        scan_query_count = 0
        scan_found_count = 0
        unique_set = set()  #   这个 set 主要是用于除重
        market_trend = to_dnexts_enum_market_trend(market_trend)
        structure_type = to_dnexts_enum_wave_type(wave_type)

        #
        base_payload = JobPayload(
            log_run_id=analysis_run_id,
            market_trend=market_trend,
            pair=scan_pair,
            exchange=scan_exchange,
            timeframe=scan_timeframe,
            timeframe_stop=scan_timeframe_stop,
            skip=scan_skip,
            timestamp_start=scan_timestamp_start,
            timestamp_end=timestamp_end,
        )
        structure_cls_name = StructureUtil.type_to_class_name(structure_type)
        structure_cls = StructureUtil.load_structure_class(class_name=structure_cls_name)

        #
        compute_window = StructureUtil.calc_compute_window(
            wave_type=structure_type,
            timeframe=base_payload.timeframe,
            skip=base_payload.skip,
            min_candles=scan_min_candles,
        )
        AnalysisEventLogger.emit(
            "SCAN_CONFIG",
            payload_context(
                base_payload,
                scan_wave_type=structure_type,
                compute_window=compute_window.as_dict(),
                compute_window_max_level=scan_compute_window_max_level,
                max_queries_per_wave_type=scan_max_queries_per_wave_type,
                max_found_per_wave_type=scan_max_found_per_wave_type,
                min_candles=scan_min_candles,
            ),
        )

        #
        while True:
            if scan_max_queries_per_wave_type > 0 and scan_query_count >= scan_max_queries_per_wave_type:
                DNextsLogUtil.success(
                    f"🔚 reach max query limit for market_trend={market_trend}, "
                    f"wave_type={wave_type}, "
                    f"scan_query_count={scan_query_count}, "
                    f"max={scan_max_queries_per_wave_type}"
                )
                break

            # 1. 当前 timestamp_end 只计数一次
            scan_query_count += 1

            #
            DNextsLogUtil.info("🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀🏀")
            DNextsLogUtil.info(
                prefix_timestamp_range(
                    f"🏀 will start a new ImpulseStructure detection using latest_timestamp={timestamp_end}",
                    scan_timestamp_start,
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
                    hit_compute_window_level = compute_window_level
                    hit_compute_window_max = compute_window_max
                    break

            #
            # 3. 内层所有窗口结束后，再统一处理成功/失败
            #
            if isinstance(verified_wave_set, set) and len(verified_wave_set) > 0:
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
                    scan_found_count += 1
                    #
                    # chart_title = (
                    #     f"[{ wave.wave_timestamp_start / 1000 } ~ { wave.wave_timestamp_end / 1000 }] "
                    #     f"cat: { to_dnexts_enum_wave_category( wave.wave_category ).value } / "
                    #     f"type: { to_dnexts_enum_wave_type( wave.wave_type ).value } / "
                    #     f"tf: { to_dnexts_enum_timeframe( wave.timeframe ).value } / "
                    #     f"res: { to_dnexts_enum_wave_result( wave.wave_result ).value } / "
                    #     f"opt: { wave.wave_option }"
                    # )
                    # PlotUtil.plot_ohlc_chart(elliott_wave=wave, timeframe=scan_timeframe, title=chart_title)
                #
                if scan_max_found_per_wave_type > 0 and scan_found_count >= scan_max_found_per_wave_type:
                    DNextsLogUtil.success(
                        f"🎯 reach max found limit for market_trend={market_trend}, "
                        f"wave_type={wave_type}, "
                        f"scan_found_count={scan_found_count}, "
                        f"max={scan_max_found_per_wave_type}"
                    )
                random_wave = next(iter(unique_set)) if len(unique_set) > 0 else None
                return hit_payload, random_wave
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

            DNextsLogUtil.debug(f"⚽️ will start the next detection using latest_timestamp={timestamp_end}")
    #
    return None, None


#
#   子浪预测
#
def predict_subwave(
    payload: JobPayload,
    elliott_wave: ElliottWave,
    trading_id: int,
) -> Optional[ElliottWave]:

    method_name = "predict_subwave"
    if not isinstance(payload, JobPayload):
        raise ValueError(f"{ method_name } :: invalid payload={ payload }")
    if not isinstance(elliott_wave, ElliottWave):
        raise ValueError(f"{ method_name } :: invalid elliott_wave={ elliott_wave }")
    if not is_valid_dnexts_enum_wave_category(elliott_wave.wave_category):
        raise ValueError(f"{ method_name } :: invalid elliott_wave.wave_category={ elliott_wave.wave_category }")

    child_timeframe = DNextsTimeframeUtil.get_child_timeframe(timeframe=payload.timeframe)
    child_timeframe_stop = DNextsTimeframeUtil.get_child_timeframe(timeframe=payload.timeframe_stop)
    if child_timeframe_stop is None:
        child_timeframe_stop = payload.timeframe_stop

    #   查询最新时间
    timestamp_end = pg_price_service.query_latest_timestamp(
        pair=payload.pair,
        exchange=payload.exchange,
        timeframe=child_timeframe,
    )
    #   构建子浪查询 payload
    child_payload = payload.derive(
        timeframe=child_timeframe,
        timeframe_stop=child_timeframe_stop,
        wave_type=None,
        market_trend=payload.market_trend.opposite(),
        timestamp_start=elliott_wave.wave_timestamp_end,  #   从被锁定的波浪的末端开始
        timestamp_end=timestamp_end,  #   最新日期结束
    )

    allowed_structures = get_all_dnexts_wave_types()
    err, structure_type_list = StructureUtil.any_allowed_child_structure(
        elliott_wave=elliott_wave,
        job_payload=child_payload,
        allowed_structures=allowed_structures,
    )
    if err is None and isinstance(structure_type_list, list) and len(structure_type_list) > 0:
        #   发现目标
        return structure_type_list[0]

    #
    return None


def exchange_get_positions(
    payload: JobPayload,
) -> Optional[List[Dict[str, Any]]]:
    method_name = "is_position_closed"
    if not isinstance(payload, JobPayload):
        raise ValueError(f"{ method_name } :: invalid payload={ payload }")
    if payload.symbol is None:
        raise ValueError(f"{ method_name } :: invalid payload.symbol={ payload.symbol }")

    return broker_binance.get_positions(symbol=payload.symbol)

    # main_order = pg_trading_order_service.get_by_order_role(
    #     trading_id=trading_id,
    #     subwave_no=subwave_no,
    #     order_role="main",
    # )
    # if main_order is None:
    #     raise ValueError(f"{ method_name } :: main_order not found, trading_id={ trading_id }, subwave_no={ subwave_no }")

    # main_order_id = int(main_order.order_id)
    # order_list = broker_binance.get_all_orders(
    #     symbol=trading_pair.symbol,
    #     order_id=main_order_id,
    #     exclude_order_id=main_order_id,
    # )
    # if isinstance(order_list, list) and len(order_list) > 0:
    #     order = order_list[0]
    #     if order and "reduceOnly" in order and order["reduceOnly"] == True:
    #         return True

    # return False


#
#   查询交易所的订单
#
def exchange_get_open_orders(
    payload: JobPayload,
):
    method_name = "exchange_get_open_orders"

    if not isinstance(payload, JobPayload):
        raise ValueError(f"{ method_name } :: invalid payload={ payload }")
    if payload.symbol is None:
        raise ValueError(f"{ method_name } :: invalid payload.symbol={ payload.symbol }")

    broker_binance = BrokerBinance()
    return broker_binance.get_open_orders(symbol=payload.symbol)


def exchange_close_positions(
    payload: JobPayload,
) -> bool:
    method_name = "exchange_get_open_orders"

    if not isinstance(payload, JobPayload):
        raise ValueError(f"{ method_name } :: invalid payload={ payload }")
    if payload.symbol is None:
        raise ValueError(f"{ method_name } :: invalid payload.symbol={ payload.symbol }")

    broker_binance = BrokerBinance()
    return broker_binance.close_positions(symbol=payload.symbol)


#
#   在交易所下单
#
def exchange_place_order(
    payload: JobPayload,
    trading_id: int,
    subwave_no: int,
    order_side: EnumOrderSide,
    order_type: EnumOrderType,
    price: float,  #   当 order_type = EnumOrderType.MARKET，此值无效
    take_profit_price: float,  #   止盈价格
    stop_loss_price: float,  #   止损
) -> bool:
    method_name = "exchange_place_order"

    if not isinstance(payload, JobPayload):
        raise ValueError(f"{ method_name } :: invalid payload={ payload }")
    if payload.pair is None:
        raise ValueError(f"{ method_name } :: invalid payload.pair={ payload.pair }")
    if subwave_no not in [1, 2, 3, 4, 5]:
        raise ValueError(f"{ method_name } :: invalid subwave_no={ subwave_no }")

    max_allowed_drift_seconds = 5 * 60
    if not is_timestamp_drift_within_limit(
        exchange=payload.exchange, pair=payload.pair, max_allowed_drift_seconds=max_allowed_drift_seconds
    ):
        raise ValueError(
            f"{ method_name } :: timestamp drift between { payload.exchange } server and database latest quote exceeds { max_allowed_drift_seconds } seconds"
        )

    trading_pair: TradingPair = BrokerUtil.parse_trading_pair(pair_str=payload.pair)
    if trading_pair is None:
        raise ValueError(f"{ method_name } :: invalid trading_pair={ trading_pair }")

    broker_binance = BrokerBinance()
    res = broker_binance.place_otoco_order_by_risk_tolerance(
        asset=trading_pair.quote_asset,
        symbol=trading_pair.symbol,
        leverage=const_leverage,
        order_side=order_side,
        order_type=order_type,
        price=price,
        take_profit_price=take_profit_price,
        stop_loss_price=stop_loss_price,
        risk_tolerance=const_risk_tolerance,  # 风险承受度
    )
    if res:
        exchange_main_order_id = str(res["main"]["order_id"])
        exchange_take_profit_order_id = str(res["take_profit"]["order_id"])
        exchange_stop_loss_order_id = str(res["stop_loss"]["order_id"])
        main_trading_order_id = pg_trading_order_service.save_order(
            trading_id=trading_id,
            subwave_no=subwave_no,
            order_side=order_side,
            order_role="main",
            order_id=exchange_main_order_id,
            order_info=json.dumps(res["main"]),
        )
        take_profit_trading_order_id = pg_trading_order_service.save_order(
            trading_id=trading_id,
            subwave_no=subwave_no,
            order_side=order_side,
            order_role="take_profit",
            order_id=exchange_take_profit_order_id,
            order_info=json.dumps(res["take_profit"]),
        )
        stop_loss_trading_order_id = pg_trading_order_service.save_order(
            trading_id=trading_id,
            subwave_no=subwave_no,
            order_side=order_side,
            order_role="stop_loss",
            order_id=exchange_stop_loss_order_id,
            order_info=json.dumps(res["stop_loss"]),
        )
        if main_trading_order_id > 0 and take_profit_trading_order_id > 0 and stop_loss_trading_order_id > 0:
            return True
    #
    return False


#
#   安全开仓
#
def exchange_open_position_safely(
    payload: JobPayload,
    trading_id: int,
    subwave_no: int,
    order_side: EnumOrderSide,
    take_profit_price: float,
    stop_loss_price: float,
    order_type: EnumOrderType = EnumOrderType.MARKET,
    price: float = 0,
) -> bool:
    """
    如果已有仓位返回 True；否则下 MARKET 单并返回 exchange_place_order 的结果。
    名称用 get_or_create_position，语义为：拿到已有的仓位，否则创建一个。
    """
    # 假定 exchange_get_positions 返回真值表示存在仓位
    if exchange_get_positions(payload=payload):
        return True

    return exchange_place_order(
        payload=payload,
        trading_id=trading_id,
        subwave_no=subwave_no,
        order_side=order_side,
        order_type=order_type,
        price=price,  #   当 order_type = EnumOrderType.MARKET，此值无效
        take_profit_price=take_profit_price,  #   止盈价格
        stop_loss_price=stop_loss_price,  #   止损价格
    )


#
#   安全平仓
#
def exchange_close_positions_safely(
    payload: JobPayload,
) -> bool:
    if not exchange_get_positions(payload=payload):
        return True

    return exchange_close_positions(
        payload=payload,
    )


#
#   检查「交易所时间」与「报价数据时间」的偏差是否在允许范围内
#
def is_timestamp_drift_within_limit(
    exchange: str = "binance",
    pair: str = "BTC/USDT",
    max_allowed_drift_seconds: int = 60,
) -> bool:

    broker_binance = BrokerBinance()
    exchange_server_timestamp = broker_binance.get_server_timestamp()
    if exchange_server_timestamp is None:
        return False
    latest_quote_timestamp = pg_price_service.query_latest_timestamp(
        pair=pair, exchange=exchange, timeframe=DNextsEnumTimeframe.one_minutes
    )
    if latest_quote_timestamp is None:
        return False
    #
    drift = abs(exchange_server_timestamp - latest_quote_timestamp)
    return drift <= max_allowed_drift_seconds


#
#   左侧交易
#   left-side entry
#
def counter_trend_trading(
    payload: JobPayload,
    elliott_wave: ElliottWave,
    trading_id: int,
):
    method_name = "counter_trend_trading"

    if not isinstance(payload, JobPayload):
        raise ValueError(f"{ method_name } :: invalid payload={ payload }")
    if not is_valid_elliott_wave(elliott_wave):
        raise ValueError(f"{ method_name } :: invalid elliott_wave={ elliott_wave }")
    if not DNextsTypeUtil.is_int(trading_id) or trading_id <= 0:
        raise ValueError(f"{ method_name } :: invalid trading_id={ trading_id }")

    #   1，获取当前的阶段
    current_following_step: int = pg_trading_service.get_current_following_step(id=trading_id)
    DNextsConsoleUtil.info(f"{ method_name } :: current_following_step={ current_following_step }")

    #   2，计算止损价格
    last_subwave_extreme_price = elliott_wave.get_last_subwave_extreme_price()
    DNextsConsoleUtil.info(f"{ method_name } :: last_subwave_extreme_price={ last_subwave_extreme_price }")
    if last_subwave_extreme_price is None:
        raise ValueError(f"{ method_name } :: failed to get last_subwave_extreme_price={ last_subwave_extreme_price }")

    #   3，获得当前价格
    live_price = BrokerBinance().get_price(symbol=payload.symbol)
    DNextsConsoleUtil.info(f"{ method_name } :: symbol={ payload.symbol }, live_price={ live_price }")
    if live_price is None:
        raise ValueError(f"{ method_name } :: failed to get live_price={ live_price }, payload.pair={ payload.pair }")

    #   4，计算止盈价格
    #   所以止盈价格 take_profit_price 就故意设置的无法到达，然后通过检测波浪来出发平仓
    order_side = EnumOrderSide.BUY if DNextsEnumMarketTrend.DOWNTREND == elliott_wave.market_trend else EnumOrderSide.SELL
    if EnumOrderSide.BUY == order_side:
        take_profit_price = live_price * 2
    else:
        take_profit_price = live_price / 2

    #   下一个市场趋势
    next_market_trend = to_dnexts_enum_market_trend(elliott_wave.market_trend).opposite()
    DNextsConsoleUtil.info(f"{ method_name } :: next_market_trend={ next_market_trend }")

    #
    if 0 == current_following_step:
        #
        #   🍉 开仓 counter_trend_trading#1
        #
        #   此时：无已探明子浪，无仓位，无挂单
        #   第一子浪与锁定的主浪方向相反
        #   可以设置止损，无法设置止盈
        placed_order = exchange_open_position_safely(
            payload=payload,
            trading_id=trading_id,
            subwave_no=1,
            order_side=order_side,
            take_profit_price=take_profit_price,
            stop_loss_price=last_subwave_extreme_price,
        )
        DNextsConsoleUtil.info(f"{ method_name } :: exchange_open_position_safely={ placed_order }")
        if placed_order:
            #   探索第一个子浪
            DNextsConsoleUtil.info(f"{ method_name } :: will predict subwave #1")
            child_elliott_wave: ElliottWave = predict_subwave(
                payload=payload,
                elliott_wave=elliott_wave,
                trading_id=trading_id,
            )
            if child_elliott_wave:
                DNextsConsoleUtil.info(
                    f"{ method_name } :: found subwave #1 wave_category={ child_elliott_wave.wave_category.value }, wave_type={ child_elliott_wave.wave_type.value }"
                    f"wave_timestamp_start={ child_elliott_wave.wave_timestamp_start }, wave_timestamp_end={ child_elliott_wave.wave_timestamp_end }"
                )
                #   一子浪平仓
                #   此时有仓位，✅ 平仓
                closed_orders = exchange_close_positions_safely(
                    payload=payload,
                )
                DNextsConsoleUtil.info(f"{ method_name } :: exchange_close_positions_safely={ closed_orders }")
                if closed_orders:
                    #   标记第一个子浪 current_following_step = 1
                    err, affected_rows = pg_trading_service.update_followed_subwave(
                        id=trading_id,
                        subwave=child_elliott_wave,
                        predicted_subwave_no=1,
                    )
                    DNextsConsoleUtil.info(
                        f"{ method_name } :: update_followed_subwave err={ err }, affected_rows={ affected_rows }"
                    )
                else:
                    DNextsConsoleUtil.info(
                        f"{ method_name } :: failed to close the position. please check the logs for details"
                    )
            else:
                DNextsConsoleUtil.info(f"{ method_name } :: no subwave found")
        else:
            DNextsConsoleUtil.info(
                f"{ method_name } :: failed to exchange_open_position_safely. please check the logs for details"
            )

    elif 1 == current_following_step:
        #   探索第二个子浪
        DNextsConsoleUtil.info(f"{ method_name } :: will predict subwave #2")
        child_elliott_wave: ElliottWave = predict_subwave(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_id=trading_id,
        )
        if child_elliott_wave:
            DNextsConsoleUtil.info(
                f"{ method_name } :: found subwave #2 wave_category={ child_elliott_wave.wave_category.value }, wave_type={ child_elliott_wave.wave_type.value }"
                f"wave_timestamp_start={ child_elliott_wave.wave_timestamp_start }, wave_timestamp_end={ child_elliott_wave.wave_timestamp_end }"
            )
            #
            #   🍉 开仓 counter_trend_trading#2
            #
            #   第三子浪开始
            #     💎 根据趋势方向下单，设置止损，无法设置止盈
            placed_order = exchange_open_position_safely(
                payload=payload,
                trading_id=trading_id,
                subwave_no=3,
                order_side=order_side,
                take_profit_price=take_profit_price,
                stop_loss_price=last_subwave_extreme_price,
            )
            DNextsConsoleUtil.info(f"{ method_name } :: exchange_open_position_safely={ placed_order }")
            if placed_order:
                #   标记第二个子浪 current_following_step = 2
                err, affected_rows = pg_trading_service.update_followed_subwave(
                    id=trading_id,
                    subwave=child_elliott_wave,
                    predicted_subwave_no=2,
                )
                DNextsConsoleUtil.info(
                    f"{ method_name } :: update_followed_subwave err={ err }, affected_rows={ affected_rows }"
                )
            else:
                DNextsConsoleUtil.info(
                    f"{ method_name } :: failed to exchange_open_position_safely. please check the logs for details"
                )
        else:
            DNextsConsoleUtil.info(f"{ method_name } :: no subwave found")

    elif 2 == current_following_step:
        #   此时已经有 2 个已探明子浪
        #   此时有仓位，探索第三个子浪
        DNextsConsoleUtil.info(f"{ method_name } :: will predict subwave #3")
        child_elliott_wave: ElliottWave = predict_subwave(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_id=trading_id,
        )
        #   2 探索到第三个子浪，保存数据库（ current_following_step = 3 ）
        if child_elliott_wave:
            DNextsConsoleUtil.info(
                f"{ method_name } :: found subwave #3 wave_category={ child_elliott_wave.wave_category.value }, wave_type={ child_elliott_wave.wave_type.value }"
                f"wave_timestamp_start={ child_elliott_wave.wave_timestamp_start }, wave_timestamp_end={ child_elliott_wave.wave_timestamp_end }"
            )
            #   三子浪平仓
            #   此时有仓位，✅ 平仓
            closed_orders = exchange_close_positions_safely(
                payload=payload,
            )
            DNextsConsoleUtil.info(f"{ method_name } :: exchange_close_positions_safely={ closed_orders }")
            if closed_orders:
                #   标记第三个子浪 current_following_step = 3
                err, affected_rows = pg_trading_service.update_followed_subwave(
                    id=trading_id,
                    subwave=child_elliott_wave,
                    predicted_subwave_no=3,
                )
                DNextsConsoleUtil.info(
                    f"{ method_name } :: update_followed_subwave err={ err }, affected_rows={ affected_rows }"
                )

                #
                #   三子浪主浪确认
                #   尝试探索主浪是否符合某种波浪
                #
                DNextsConsoleUtil.info(
                    f"{ method_name } :: will detect_main_wave #wave_count=3 timestamp_start={ elliott_wave.wave_timestamp_end }, "
                    f"timestamp_end={ child_elliott_wave.wave_timestamp_end }"
                    f"market_trends={ next_market_trend.value }"
                )
                next_payload, next_wave = detect_main_wave(
                    timestamp_start=elliott_wave.wave_timestamp_end,  #   从上一个主浪结束的位置开始
                    timestamp_end=child_elliott_wave.wave_timestamp_end,  #   到子浪结束的时间戳
                    market_trends=[next_market_trend],
                    wave_types=get_dnexts_wave_types_with_wave_count(wave_count=3),
                )
                if next_wave is not None:
                    DNextsConsoleUtil.info(f"{ method_name } :: ✅ detect_main_wave #wave_count=3 successfully")
                    #   结束子浪预测，让程序自己去探索新的主浪
                    pg_trading_service.complete_trading(id=trading_id)
                else:
                    DNextsConsoleUtil.info(f"{ method_name } :: ❌ detect_main_wave #wave_count=3 failed")
        else:
            DNextsConsoleUtil.info(f"{ method_name } :: subwave #3 not found")

    elif 3 == current_following_step:
        #   探索第四子浪
        DNextsConsoleUtil.info(f"{ method_name } :: will predict subwave #4")
        child_elliott_wave: ElliottWave = predict_subwave(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_id=trading_id,
        )
        if child_elliott_wave:
            DNextsConsoleUtil.info(
                f"{ method_name } :: found subwave #4 wave_category={ child_elliott_wave.wave_category.value }, wave_type={ child_elliott_wave.wave_type.value }"
                f"wave_timestamp_start={ child_elliott_wave.wave_timestamp_start }, wave_timestamp_end={ child_elliott_wave.wave_timestamp_end }"
            )
            #   标记第四个子浪 current_following_step = 4
            err, affected_rows = pg_trading_service.update_followed_subwave(
                id=trading_id,
                subwave=child_elliott_wave,
                predicted_subwave_no=4,
            )
            DNextsConsoleUtil.info(f"{ method_name } :: update_followed_subwave err={ err }, affected_rows={ affected_rows }")
        else:
            DNextsConsoleUtil.info(f"{ method_name } :: subwave #4 not found")

    elif 4 == current_following_step:
        #   探索第五子浪
        DNextsConsoleUtil.info(f"{ method_name } :: will predict subwave #5")
        child_elliott_wave: ElliottWave = predict_subwave(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_id=trading_id,
        )
        if child_elliott_wave:
            DNextsConsoleUtil.info(
                f"{ method_name } :: found subwave #5 wave_category={ child_elliott_wave.wave_category.value }, wave_type={ child_elliott_wave.wave_type.value }"
                f"wave_timestamp_start={ child_elliott_wave.wave_timestamp_start }, wave_timestamp_end={ child_elliott_wave.wave_timestamp_end }"
            )
            #   标记第五个子浪 current_following_step = 5
            err, affected_rows = pg_trading_service.update_followed_subwave(
                id=trading_id,
                subwave=child_elliott_wave,
                predicted_subwave_no=5,
            )
            DNextsConsoleUtil.info(f"{ method_name } :: update_followed_subwave err={ err }, affected_rows={ affected_rows }")

            #   结束子浪预测，让程序自己去探索新的主浪
            pg_trading_service.complete_trading(id=trading_id)

            # DNextsConsoleUtil.info(
            #     f"{ method_name } :: will detect_main_wave #wave_count=5 timestamp_start={ elliott_wave.wave_timestamp_end }, "
            #     f"timestamp_end={ child_elliott_wave.wave_timestamp_end }"
            #     f"market_trends={ next_market_trend.value }"
            # )
            # #
            # #   五子浪主浪确认
            # #   尝试探索主浪是否符合某种波浪
            # #
            # next_payload, next_wave = detect_main_wave(
            #     timestamp_start=elliott_wave.wave_timestamp_end,  #   从上一个主浪结束的位置开始
            #     timestamp_end=child_elliott_wave.wave_timestamp_end,  #   到子浪结束的时间戳
            #     market_trends=[next_market_trend],
            #     wave_types=get_dnexts_wave_types_with_wave_count(wave_count=5),
            # )
            # if next_wave is not None:
            #     DNextsConsoleUtil.info(f"{ method_name } :: ✅ detect_main_wave #wave_count=5 successfully")
            #     #   结束子浪预测，让程序自己去探索新的主浪
            #     pg_trading_service.complete_trading(id=trading_id)
            # else:
            #     DNextsConsoleUtil.info(f"{ method_name } :: ❌ detect_main_wave #wave_count=5 failed")
        else:
            DNextsConsoleUtil.info(f"{ method_name } :: subwave #5 not found")


def call_sleep(seconds: float = 5):
    # 暂停 seconds 秒
    time.sleep(seconds)


#
#   main
#
def main_trade(pg_run_agent: PgRunAgent):
    method_name = "main_trade"

    while True:

        try:
            DNextsConsoleUtil.info(f"{ method_name } :: will query ongoing trading")
            #   查询已经存在的交易
            ongoing_trading: Tradings = pg_trading_service.get_ongoing_trading()
            if ongoing_trading is None:
                payload: JobPayload
                detected_wave: ElliottWave
                DNextsConsoleUtil.info(f"{ method_name } :: detecting the main wave")
                payload, detected_wave = detect_main_wave()
                if detected_wave is not None:
                    DNextsConsoleUtil.info(f"{ method_name } :: find the main elliott wave, try to lock it")
                    DNextsLogUtil.debug(f"{ method_name } :: find the main elliott wave, try to lock it")
                    pg_trading_service.lock_trading(payload=payload, elliott_wave=detected_wave)

            #   确定是否发现并锁定成功
            ongoing_trading: Tradings = pg_trading_service.get_ongoing_trading()
            if ongoing_trading is None:
                DNextsConsoleUtil.error(f"{ method_name } :: failed to detect_main_wave and lock_trading")
                DNextsLogUtil.error(f"{ method_name } :: ⚠️ failed to detect_main_wave and lock_trading")
                call_sleep()
                continue

            #
            #   左侧交易
            #
            DNextsConsoleUtil.info(f"{ method_name } :: will take a counter-trend trade")
            counter_trend_trading(
                payload=ongoing_trading.payload,
                elliott_wave=ongoing_trading.elliott_wave,
                trading_id=ongoing_trading.id,
            )
            DNextsConsoleUtil.info(f"{ method_name } :: completed the counter-trend trade")

            #   休息片刻
            call_sleep()

            # #
            # while True:
            #     #   如果订单被平仓（止盈/止损/用户手动）
            #     positions = exchange_get_positions(trading_id=trading_id)
            #     if not isinstance(positions, list) or 0 == len(positions):
            #         #   没有仓位了
            #         pg_trading_service.complete_trading(id=trading_id)
            #         break

            #     if EnumTradingStatus.COMPLETED == pg_trading_service.get_status_by_id(id=trading_id):
            #         break
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: ⚠️ exception={ str(e) }")
            call_sleep()


#
#   主程序入口
#
if __name__ == "__main__":
    try:
        main_trade()

        # 确保释放资源
        ray.shutdown()

    except Exception as e:
        DNextsLogUtil.error("The program crashed, an exception was caught: %s", str(e))
        DNextsLogUtil.error(traceback.format_exc())
    finally:
        DNextsLogUtil.stop()
