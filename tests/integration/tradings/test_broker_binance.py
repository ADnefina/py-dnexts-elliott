import os

import pytest

from enums.tradings.enum_order_side import EnumOrderSide
from enums.tradings.enum_order_type import EnumOrderType
from enums.tradings.enum_position_side import EnumPositionSide
from tradings.brokers.broker_binance import BrokerBinance
from dnextsutils.utils import DNextsTypeUtil


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_BINANCE_LIVE_TESTS") != "1",
    reason="Binance live trading tests require RUN_BINANCE_LIVE_TESTS=1 and valid exchange credentials.",
)


def test_get_server_timestamp():
    broker_binance = BrokerBinance()
    timestamp = broker_binance.get_server_timestamp()
    assert timestamp
    assert timestamp > 0
    assert 1e12 < timestamp < 2e12


def test_query_exchange_info():
    broker_binance = BrokerBinance()
    info = broker_binance.query_exchange_info()
    print(info)


def test_get_balance():
    broker_binance = BrokerBinance()
    binance = broker_binance.get_balance()
    assert binance is not None
    assert binance >= 0


def test_calculate_position():
    broker_binance = BrokerBinance()
    info = broker_binance.calculate_position_sizing(
        asset="USDT",
        symbol="BTCUSDT",
        leverage=5,
        order_type=EnumOrderType.MARKET,
        price=0,
        stop_loss_price=9000,
        risk_tolerance=0.01,
    )
    assert info
    assert info.max_quantity > 0
    assert info.required_margin > 0
    assert info.risk_amount > 0
    assert info.price_diff > 0
    assert info.position_value > 0


def test_get_open_orders():
    broker_binance = BrokerBinance()
    open_orders = broker_binance.get_open_orders()
    assert isinstance(open_orders, list)
    print(open_orders)

    symbol = "BTCUSDT"
    if len(open_orders) > 0:
        btcusdt_open_orders = broker_binance.get_open_orders(symbol=symbol)
        assert isinstance(btcusdt_open_orders, list)
        print(btcusdt_open_orders)
        for order in btcusdt_open_orders:
            order_info = broker_binance.get_order(symbol=symbol, order_id=order["orderId"])
            assert order_info
            assert order_info["orderId"] == order["orderId"]
            assert order_info["orderId"] == symbol
            print(order_info)


def test_get_open_orders_stop_market():
    broker_binance = BrokerBinance()
    symbol = "BTCUSDT"
    stop_market_open_orders = broker_binance.get_open_orders(symbol=symbol, order_type=EnumOrderType.STOP_MARKET)
    assert isinstance(stop_market_open_orders, list)
    print(stop_market_open_orders)
    for order in stop_market_open_orders:
        order_info = broker_binance.get_order(symbol=symbol, order_id=order["orderId"])
        assert order_info
        assert order_info["orderId"] == order["orderId"]
        assert order_info["orderId"] == symbol
        print(order_info)


def test_get_order_reduce_only():
    broker_binance = BrokerBinance()
    symbol = "BTCUSDT"

    orderId = 790573766547
    order_info = broker_binance.get_order(symbol=symbol, order_id=orderId)
    assert order_info
    assert order_info["orderId"] == orderId
    assert order_info["symbol"] == symbol
    assert order_info["reduceOnly"]  #   平仓订单
    print(order_info)


def test_get_all_orders1():
    broker_binance = BrokerBinance()
    symbol = "BTCUSDT"

    order_id = 790282134598
    btcusdt_order_list = broker_binance.get_all_orders(
        symbol=symbol,
        order_id=order_id,  #   获取此订单后的所有订单
        exclude_order_id=order_id,
    )
    assert isinstance(btcusdt_order_list, list)
    assert len(btcusdt_order_list) > 0
    order = btcusdt_order_list[0]
    assert order["orderId"] == 790573766547
    assert order["symbol"] == symbol
    assert order["reduceOnly"]


def test_get_positions():
    broker_binance = BrokerBinance()
    positions = broker_binance.get_positions()
    assert isinstance(positions, list)
    print(positions)

    symbol = "BTCUSDT"
    if len(positions) > 0:
        btcusdt_positions = broker_binance.get_positions(symbol=symbol)
        assert isinstance(btcusdt_positions, list)
        print(btcusdt_positions)
        """
        [
            {'symbol': 'BTCUSDT', 'positionAmt': '0.063', 'entryPrice': '121329.0', 'breakEvenPrice': '121389.6645', 'markPrice': '121575.80000000', 'unRealizedProfit': '15.54840000', 'liquidationPrice': '84248.78466848', 'leverage': '10', 'maxNotionalValue': '230000000', 'marginType': 'cross', 'isolatedMargin': '0.00000000', 'isAutoAddMargin': 'false', 'positionSide': 'LONG', 'notional': '7659.27540000', 'isolatedWallet': '0', 'updateTime': 1759895244544, 'isolated': False, 'adlQuantile': 2}, 
            {'symbol': 'BTCUSDT', 'positionAmt': '0.000', 'entryPrice': '0.0', 'breakEvenPrice': '0.0', 'markPrice': '121575.80000000', 'unRealizedProfit': '0.00000000', 'liquidationPrice': '0', 'leverage': '10', 'maxNotionalValue': '230000000', 'marginType': 'cross', 'isolatedMargin': '0.00000000', 'isAutoAddMargin': 'false', 'positionSide': 'SHORT', 'notional': '0', 'isolatedWallet': '0', 'updateTime': 1759893062644, 'isolated': False, 'adlQuantile': 0}
        ]
        """


# def test_place_otoco_order():
#     broker_binance = BrokerBinance()
#     res = broker_binance.place_otoco_order(
#         symbol="BTCUSDT",
#         order_side= EnumOrderSide.BUY,
#         order_type= EnumOrderType.LIMIT,
#         price=121000.00,
#         quantity=0.0001,  # quantity of symbol
#         take_profit_price: float,  #   止盈价格
#         stop_loss_price: float,  #   止损价格
#         test_only: bool = False,
#     ):


def test_cancel_all_orders():
    broker_binance = BrokerBinance()
    res = broker_binance.cancel_orders(
        symbol="BTCUSDT",
        order_type=EnumOrderType.STOP_MARKET,
    )
    print(res)


def test_place_strategy_order_limit():
    broker_binance = BrokerBinance()
    res = broker_binance.place_otoco_order_by_risk_tolerance(
        asset="USDT",
        symbol="BTCUSDT",
        leverage=5,
        order_side=EnumOrderSide.BUY,
        order_type=EnumOrderType.LIMIT,
        price=60000,
        take_profit_price=150000.00,
        stop_loss_price=50000,
        risk_tolerance=0.2,
    )
    # {
    # 'main': {
    #   'symbol': 'BTCUSDT',
    #   'side': 'BUY',
    #   'type': 'LIMIT',
    #   'quantity': '0.002',
    #   'positionSide': 'LONG',
    #   'price': '60000',
    #   'timeInForce': 'GTC',
    #   'timestamp': 1763113482933,
    #   'signature': 'da18b18902b09ddbe57b65634d919446b69387a0901a527370b43ca326ab205e',
    #   'order_id': 821587538890
    # },
    # 'take_profit': {
    #   'symbol': 'BTCUSDT',
    #   'side': 'SELL',
    #   'type': 'TAKE_PROFIT_MARKET',
    #   'stopPrice': '150000.0',
    #   'closePosition': True,
    #   'positionSide': 'LONG',
    #   'timestamp': 1763113491457,
    #   'signature': 'c103251769c72e5eb20e177c896e012aa9b559634b70cd8c2793c2e54df79298',
    #   'order_id': 821587631787
    # },
    # 'stop_loss': {
    #   'symbol': 'BTCUSDT',
    #   'side': 'SELL',
    #   'type': 'STOP_MARKET',
    #   'stopPrice': '50000',
    #   'closePosition': True,
    #   'positionSide': 'LONG',
    #   'timestamp': 1763113493871,
    #   'signature': '47cd2e626ef6e8a7e17ff2c5bba359a00160ce4556388687e9bc9175218b229e',
    #   'order_id': 821587665851
    # }
    # }
    print(res)


def test_place_strategy_order_market():
    broker_binance = BrokerBinance()
    res = broker_binance.place_otoco_order_by_risk_tolerance(
        asset="USDT",
        symbol="BTCUSDT",
        leverage=10,
        order_side=EnumOrderSide.BUY,
        order_type=EnumOrderType.MARKET,
        price=0,
        take_profit_price=150000.00,  #   止盈
        stop_loss_price=110000,
        risk_tolerance=0.01,
    )
    print(res)


def test_set_position_stop_loss_for_buy():

    symbol = "BTCUSDT"
    broker_binance = BrokerBinance()
    current_price = broker_binance.get_price(symbol=symbol)
    assert isinstance(current_price, (float, int))

    res = broker_binance.set_position_stop_loss(
        symbol=symbol,
        position_side=EnumPositionSide.LONG,
        stop_price=current_price - 50000,
    )
    print(res)


def test_set_position_take_profit_for_buy():

    symbol = "BTCUSDT"
    broker_binance = BrokerBinance()
    current_price = broker_binance.get_price(symbol=symbol)
    assert isinstance(current_price, (float, int))

    broker_binance = BrokerBinance()
    res = broker_binance.set_position_take_profit(
        symbol="BTCUSDT",
        position_side=EnumPositionSide.LONG,
        take_price=current_price + 50000,
    )
    print(res)


def test_close_positions():

    symbol = "BTCUSDT"
    broker_binance = BrokerBinance()

    #   开仓
    res = broker_binance.place_otoco_order_by_risk_tolerance(
        asset="USDT",
        symbol=symbol,
        leverage=10,
        order_side=EnumOrderSide.SELL,
        order_type=EnumOrderType.MARKET,
        price=0,
        take_profit_price=80000.00,  #   止盈
        stop_loss_price=110000,
        risk_tolerance=0.2,
    )
    print(res)
    assert res
    assert "success" in res
    assert res["success"] is True

    #   平仓
    res = broker_binance.close_positions(symbol=symbol)
    assert res
    assert isinstance(res, list)
    assert len(res) > 0
    assert DNextsTypeUtil.is_int(res[0]["orderId"])
    assert res[0]["orderId"] > 0


def test_close_positions_close_only():
    symbol = "BTCUSDT"
    broker_binance = BrokerBinance()
    res = broker_binance.close_positions(symbol=symbol)
    assert res


def test_close_positions_half():

    symbol = "BTCUSDT"
    broker_binance = BrokerBinance()

    #   开仓
    res = broker_binance.place_otoco_order_by_risk_tolerance(
        asset="USDT",
        symbol=symbol,
        leverage=10,
        order_side=EnumOrderSide.SELL,
        order_type=EnumOrderType.MARKET,
        price=0,
        take_profit_price=80000.00,  #   止盈
        stop_loss_price=110000,
        risk_tolerance=0.2,
    )
    print(res)
    assert res
    assert "success" in res
    assert res["success"] is True

    #   平仓
    res = broker_binance.close_positions(symbol=symbol, close_ratio=0.5)
    assert res
    assert isinstance(res, list)
    assert len(res) > 0
    assert DNextsTypeUtil.is_int(res[0]["orderId"])
    assert res[0]["orderId"] > 0


if __name__ == "__main__":
    test_close_positions_close_only()
