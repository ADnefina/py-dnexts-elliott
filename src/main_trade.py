from __future__ import annotations
import json
import sys
import time
import traceback

import os
import multiprocessing as mp

import faulthandler
from typing import Optional, Set
import ray
from sqlalchemy import Tuple

from enums.enum_market_trend import EnumMarketTrend, is_valid_enum_market_trend, to_enum_market_trend
from enums.tradings.enum_order_side import EnumOrderSide
from enums.tradings.enum_order_type import EnumOrderType
from enums.tradings.enum_trading_status import EnumTradingStatus
from models.elliott_wave import ElliottWave
from enums.enum_wave_category import is_valid_enum_wave_category
from enums.enum_wave_type import EnumWaveType, get_all_wave_types, is_valid_enum_wave_type, to_enum_wave_type
from models.tradings.trading_pair import TradingPair
from services.data.pg_trading_order_service import PgTradingOrderService
from services.data.pg_trading_service import PgTradingService
from tradings.brokers.broker_binance import BrokerBinance
from utils.broker_util import BrokerUtil
from utils.structure_util import StructureUtil


from enums.enum_timeframe import EnumTimeframe, to_enum_timeframe
from models.job_payload import JobPayload
from services.data.pg_price_service import PgPriceService

from utils.log_util import LogUtil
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


broker_binance = BrokerBinance()
pg_price_service = PgPriceService()
pg_trading_service = PgTradingService()
pg_trading_order_service = PgTradingOrderService()


def detect_main_wave() -> Tuple[Optional[JobPayload], Optional[Set[ElliottWave]]]:
    method_name = "detect_main_wave"

    scan_symbol = YmlConfigUtil.load_string("scan.data_frame.symbol", "BTC/USDT")
    scan_exchange = YmlConfigUtil.load_string("scan.data_frame.exchange", "binance")
    scan_timeframe = to_enum_timeframe(YmlConfigUtil.load_string("scan.data_frame.timeframe", EnumTimeframe.one_week))
    scan_timeframe_stop = to_enum_timeframe(YmlConfigUtil.load_string("scan.data_frame.timeframe_stop", EnumTimeframe.one_hour))
    scan_skip = YmlConfigUtil.load_int("scan.data_frame.skip", 5)

    timestamp_start = 0
    timestamp_end = pg_price_service.query_latest_timestamp(
        symbol=scan_symbol, exchange=scan_exchange, timeframe=scan_timeframe
    )

    #   必须是有明确方向的波浪
    all_wave_types = [
        EnumWaveType.IMPULSE,
        EnumWaveType.DIAGONAL_LEADING,
        EnumWaveType.DIAGONAL_ENDING,
        EnumWaveType.ZIGZAG,
        EnumWaveType.ZIGZAG_DOUBLE,
        EnumWaveType.ZIGZAG_TRIPLE,
    ]
    combinations = [
        (market_trend, wave_type)
        for market_trend in [EnumMarketTrend.UPTREND, EnumMarketTrend.DOWNTREND]  #   两个方向组合
        for wave_type in all_wave_types
    ]

    for market_trend, wave_type in combinations:
        if not is_valid_enum_market_trend(market_trend):
            raise ValueError(f"{ method_name } 无法启动，无效的 market_trend={market_trend}")
        if not is_valid_enum_wave_type(wave_type):
            raise ValueError(f"{ method_name } 无法启动，无效的 wave_type={wave_type}")

        #
        market_trend = to_enum_market_trend(market_trend)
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
        win_size_min, win_size_max = StructureUtil.get_safe_candle_range(wave_type=structure_type, timeframe=payload.timeframe)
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
                LogUtil.debug(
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

            LogUtil.debug(f"⚽️ will start the next detection using latest_timestamp={timestamp_end}")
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
    if not is_valid_enum_wave_category(elliott_wave.wave_category):
        raise ValueError(f"{ method_name } :: invalid elliott_wave.wave_category={ elliott_wave.wave_category }")

    child_timeframe = TimeframeUtil.get_child_timeframe(timeframe=payload.timeframe)
    child_timeframe_stop = TimeframeUtil.get_child_timeframe(timeframe=payload.timeframe_stop)
    if child_timeframe_stop is None:
        child_timeframe_stop = payload.timeframe_stop

    #   查询最新时间
    timestamp_end = pg_price_service.query_latest_timestamp(
        symbol=payload.symbol,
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

    allowed_structures = get_all_wave_types()
    err, structure_type_list = StructureUtil.any_allowed_child_structure(
        job_payload=child_payload,
        allowed_structures=allowed_structures,
    )
    if err is None and isinstance(structure_type_list, list) and len(structure_type_list) > 0:
        #   发现目标
        return structure_type_list[0]

    #
    return None


#
#   查询交易所的订单
#
def exchange_get_orders(
    payload: JobPayload,
    elliott_wave: ElliottWave,
    trading_id: int,
):
    pass


def exchange_close_orders():
    pass


#
#   在交易所下单
#
def exchange_place_order(
    trading_id: int,
    subwave_no: int,
    leverage: int,  #   1
    order_side: EnumOrderSide,
    order_type: EnumOrderType,
    price: float,  #   当 order_type = EnumOrderType.MARKET，此值无效
    take_profit_price: float,  #   止盈价格
    stop_loss_price: float,  #   止损
    risk_tolerance: float = 0.01,  #   奉献容忍度
    exchange: str = "binance",
    pair: str = "BTC/USDT",
):
    method_name = "place_order"

    max_allowed_drift_seconds = 5 * 60
    if not is_timestamp_drift_within_limit(exchange=exchange, pair=pair, max_allowed_drift_seconds=max_allowed_drift_seconds):
        raise RuntimeError(
            f"{ method_name } :: timestamp drift between { exchange } server and database latest quote exceeds { max_allowed_drift_seconds } seconds"
        )

    trading_pair: TradingPair = BrokerUtil.parse_trading_pair(pair_str=pair)
    if trading_pair is None:
        raise RuntimeError(f"{ method_name } :: invalid trading_pair={ trading_pair }")

    broker_binance = BrokerBinance()
    res = broker_binance.place_otoco_order_by_risk_tolerance(
        asset=trading_pair.quote_asset,
        symbol=trading_pair.symbol,
        leverage=leverage,
        order_side=order_side,
        order_type=order_type,
        price=price,
        take_profit_price=take_profit_price,
        stop_loss_price=stop_loss_price,
        risk_tolerance=risk_tolerance,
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


def is_position_closed(
    trading_id: int,
):
    method_name = "is_position_closed"
    trading = pg_trading_service.get_by_id(id=trading_id)
    if trading is None:
        raise ValueError(f"{ method_name } :: invalid trading={ trading }")
    if not TypeUtil.is_non_empty_str(trading.exchange_open_order_id):
        raise ValueError(f"{ method_name } :: invalid trading.exchange_open_order_id={ trading.exchange_open_order_id }")
    if not TypeUtil.is_non_empty_str(trading.symbol):
        raise ValueError(f"{ method_name } :: invalid trading.symbol={ trading.symbol }")

    symbol = trading.symbol.replace("/", "").upper()
    open_order_id = int(trading.exchange_open_order_id)
    order_list = broker_binance.get_all_orders(
        symbol=symbol,
        order_id=open_order_id,
        exclude_order_id=open_order_id,
    )
    if isinstance(order_list, list) and len(order_list) > 0:
        order = order_list[0]
        if order and "reduceOnly" in order and order["reduceOnly"] == True:
            return True

    return False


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
        symbol=pair, exchange=exchange, timeframe=EnumTimeframe.one_minutes
    )
    if latest_quote_timestamp is None:
        return False
    #
    drift = abs(exchange_server_timestamp - latest_quote_timestamp)
    return drift <= max_allowed_drift_seconds


const_leverage = 5
const_risk_tolerance = 0.1


#
#   左侧交易
#
def counter_trend_trading(
    payload: JobPayload,
    elliott_wave: ElliottWave,
    trading_id: int,
):
    method_name = "counter_trend_trading"
    if not TypeUtil.is_int(trading_id) or trading_id <= 0:
        raise ValueError(f"{ method_name } :: invalid trading_id={ trading_id }")

    #   payload.symbol = "BTC/USDT"
    trading_pair: TradingPair = BrokerUtil.parse_trading_pair(payload.symbol)
    if trading_pair is None:
        raise ValueError(f"{ method_name } :: failed to parse payload.symbol={ payload.symbol }")

    #   1，获取当前的阶段
    current_following_step: int = pg_trading_service.get_current_following_step(id=trading_id)
    last_subwave_extreme_price = elliott_wave.get_last_subwave_extreme_price()
    if last_subwave_extreme_price is None:
        raise ValueError(f"{ method_name } :: failed to get last_subwave_extreme_price={ last_subwave_extreme_price }")

    live_price = BrokerBinance().get_price(symbol=trading_pair.symbol)
    if live_price is None:
        raise ValueError(f"{ method_name } :: failed to get live_price={ live_price }, payload.symbol={ payload.symbol }")

    #
    if 0 == current_following_step:
        #   此时已经有 0 个已探明子浪
        #   此时，无订单
        #   第一浪与锁定的波浪方向相反
        #   1 💎 根据趋势方向下单，设置止损，无法设置止盈
        order_side = EnumOrderSide.BUY if EnumMarketTrend.DOWNTREND == elliott_wave.market_trend else EnumOrderSide.SELL
        if EnumOrderSide.BUY == order_side:
            take_profit_price = live_price * 2
        else:
            take_profit_price = live_price / 2

        if not exchange_get_orders():
            exchange_place_order(
                trading_id=trading_id,
                subwave_no=1,
                leverage=const_leverage,  #   1
                order_side=order_side,
                order_type=EnumOrderType.MARKET,
                price=0,  #   当 order_type = EnumOrderType.MARKET，此值无效
                take_profit_price=take_profit_price,  #   止盈价格
                stop_loss_price=last_subwave_extreme_price,  #   止损
                risk_tolerance=const_risk_tolerance,  #   奉献容忍度
                exchange=payload.exchange,
                pair=payload.symbol,  #   payload.symbol 其实就是 pair
            )

        #   2 探索第一个子浪
        child_elliott_wave: ElliottWave = predict_subwave(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_id=trading_id,
        )
        #   3 探索到第一个子浪后，保存数据库；
        if child_elliott_wave:
            pg_trading_service.update_followed_subwave(
                id=trading_id,
                subwave=child_elliott_wave,
            )

    elif 1 == current_following_step:
        #   此时已经有 1 个已探明子浪
        #   1 此时有订单，✅ 订单结账
        if exchange_get_orders():
            exchange_close_orders(
                payload=payload,
                elliott_wave=elliott_wave,
                trading_id=trading_id,
            )
        #   2 探索第二个子浪
        child_elliott_wave: ElliottWave = predict_subwave(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_id=trading_id,
        )
        #   2 探索到第二个子浪，保存数据库
        if child_elliott_wave:
            pg_trading_service.update_followed_subwave(
                id=trading_id,
                subwave=child_elliott_wave,
            )
            #   3 第三子浪开始
            #     💎 根据趋势方向下单，设置止损，无法设置止盈
            if not exchange_get_orders():
                exchange_place_order(
                    payload=payload,
                    elliott_wave=elliott_wave,
                    trading_id=trading_id,
                )

    elif 2 == current_following_step:
        #   此时已经有 2 个已探明子浪
        #   此时有单
        #   1 探索第三个子浪
        child_elliott_wave: ElliottWave = predict_subwave(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_id=trading_id,
        )
        #   2 探索到第三个子浪，保存数据库
        if child_elliott_wave:
            pg_trading_service.update_followed_subwave(
                id=trading_id,
                subwave=child_elliott_wave,
            )
            #   此时有订单，✅ 订单结账
            if exchange_get_orders():
                exchange_close_orders(
                    payload=payload,
                    elliott_wave=elliott_wave,
                    trading_id=trading_id,
                )
    elif 3 == current_following_step:
        #   此时已经有 3 个已探明子浪
        #   1 探索第四子浪

        #
        #   TODO
        #   尝试探索主浪是否符合某种波浪
        #

        child_elliott_wave: ElliottWave = predict_subwave(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_id=trading_id,
        )
        #   2 探索到第四个子浪，保存数据库
        if child_elliott_wave:
            pg_trading_service.update_followed_subwave(
                id=trading_id,
                subwave=child_elliott_wave,
            )

    elif 4 == current_following_step:
        #   此时已经有 4 个已探明子浪
        #   此时，无订单
        #   1 探索第五子浪
        child_elliott_wave: ElliottWave = predict_subwave(
            payload=payload,
            elliott_wave=elliott_wave,
            trading_id=trading_id,
        )
        #   2 探索到第五个子浪，保存数据库
        if child_elliott_wave:
            pg_trading_service.update_followed_subwave(
                id=trading_id,
                subwave=child_elliott_wave,
            )
        #   结束
        pg_trading_service.complete_trading(id=trading_id)


def call_sleep(seconds: float = 5):
    # 暂停 seconds 秒
    time.sleep(seconds)


#
#   main
#
def main():
    method_name = "main"
    while True:
        payload: JobPayload
        payload, wave_set = Set[ElliottWave] = detect_main_wave()
        if wave_set is None or 0 == len(wave_set):
            call_sleep()
            continue

        # for wave in wave_set:
        # 取第一个元素
        wave: ElliottWave = list(wave_set)[0]
        trading_id: int = pg_trading_service.lock_trading(payload=payload, elliott_wave=wave)
        if not TypeUtil.is_int(trading_id) or trading_id <= 0:
            LogUtil.error(f"{ method_name } :: ❌ failed to lock_trading")
            call_sleep()
            continue

        #
        while True:
            #   如果订单被平仓（止盈/止损/用户手动）
            if is_position_closed(trading_id=trading_id):
                pg_trading_service.complete_trading(id=trading_id)
                break

            if EnumTradingStatus.COMPLETED == pg_trading_service.get_status_by_id(id=trading_id):
                break

            #   左侧交易
            counter_trend_trading()

            #   休息片刻
            call_sleep()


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
