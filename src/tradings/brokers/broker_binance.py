import json
import time
from typing import Any, Dict, List, Optional, Tuple

from enums.tradings.enum_order_side import EnumOrderSide, is_valid_enum_order_side, to_enum_order_side
from enums.tradings.enum_order_type import EnumOrderType, is_valid_enum_order_type, to_enum_order_type
from enums.tradings.enum_position_side import EnumPositionSide, is_valid_enum_position_side, to_enum_enum_position_side
from enums.tradings.enum_time_in_force import EnumTimeInForce
from models.tradings.position_sizing_result import PositionSizingResult
from models.tradings.symbol_info import SymbolInfo
from tradings.ibroker import IBroker

from binance.um_futures import UMFutures

from dnextsutils.utils import DNextsLogUtil
from dnextsutils.utils import DNextsSysUtil
from dnextsutils.utils import DNextsTypeUtil
from dnextsutils.utils import DNextsYmlConfigUtil


class BrokerBinance(IBroker):
    """
    pip install binance-futures-connector

    合约交易官方文档：
    https://developers.binance.com/docs/zh-CN/derivatives/usds-margined-futures/trade/rest-api
    """

    def __init__(self):
        super().__init__()

        # U本位永续合约 (UMFutures)
        base_url = DNextsYmlConfigUtil.load_string("brokers.binance.base_url", "https://fapi.binance.com")
        api_key = DNextsYmlConfigUtil.load_string("brokers.binance.api_key", "")
        api_secret = DNextsYmlConfigUtil.load_string("brokers.binance.api_secret", "")
        if not DNextsTypeUtil.is_non_empty_str(base_url):
            raise ValueError(f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid base_url={ base_url }")
        if not DNextsTypeUtil.is_non_empty_str(api_key):
            raise ValueError(f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid api_key={ api_key }")
        if not DNextsTypeUtil.is_non_empty_str(api_secret):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid api_secret={ api_secret }"
            )

        # 创建客户端
        self.client = UMFutures(key=api_key, secret=api_secret, base_url=base_url)

    @staticmethod
    def to_exchange_symbol(symbol: str) -> Optional[str]:
        if not DNextsTypeUtil.is_non_empty_str(symbol):
            return None
        return symbol.replace("/", "").upper()

    def get_server_timestamp(self) -> Optional[int]:
        """
        返回交易所服务器时间，13位 int 值，毫秒（milliseconds）
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        try:
            response = self.client.send_request(
                "GET",
                "/fapi/v1/time",
                None,
            )
            if response and "serverTime" in response:
                ts = int(response["serverTime"])
                if 1e12 < ts < 2e12:  # 毫秒
                    return ts
                elif 1e9 < ts < 2e9:  # 秒
                    return ts * 1000
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: exception={ str(e) }")
        #
        return None

    def get_exchange_name(self) -> Optional[str]:
        """返回交易所名称（如 binance、okx）"""
        return "binance"

    #
    #   获取交易所信息
    #
    def query_exchange_info(self) -> Optional[Any]:
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        try:
            response = self.client.send_request(
                "GET",
                "/fapi/v1/exchangeInfo",
                None,
            )
            return response
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: exception={ str(e) }")
        #
        return None

    #
    #   查询精度信息
    #
    def query_symbol_info(self, symbol: str) -> Optional[SymbolInfo]:
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_non_empty_str(symbol):
            raise ValueError(f"{ method_name } :: invalid symbol={ symbol }")

        try:
            # precision_info = None
            info = self.query_exchange_info()
            if info is None or "symbols" not in info:
                return None
            #
            symbol_info = next(item for item in info["symbols"] if item["symbol"] == symbol)
            if (
                symbol_info is None
                or "pricePrecision" not in symbol_info
                or "quantityPrecision" not in symbol_info
                or "filters" not in symbol_info
            ):
                return None

            price_precision = int(symbol_info["pricePrecision"])
            quantity_precision = int(symbol_info["quantityPrecision"])
            if not isinstance(symbol_info["filters"], list):
                return None

            for filter in symbol_info["filters"]:
                filter_type = filter.get("filterType", None)
                max_qty = filter.get("maxQty", None)
                min_qty = filter.get("minQty", None)
                step_size = filter.get("stepSize", None)
                if (
                    "LOT_SIZE" == filter_type
                    and DNextsTypeUtil.is_non_empty_str(max_qty)
                    and DNextsTypeUtil.is_non_empty_str(min_qty)
                    and DNextsTypeUtil.is_non_empty_str(step_size)
                ):
                    max_qty = float(max_qty)
                    min_qty = float(min_qty)
                    step_size = float(step_size)
                    return SymbolInfo(
                        price_precision=price_precision,
                        quantity_precision=quantity_precision,
                        lot_size_max_qty=max_qty,  #   最大可下单数量
                        lot_size_min_qty=min_qty,  # 最小可下单数量
                        lot_size_step_size=step_size,  #   数量增减步长（必须是 stepSize 的整数倍）
                    )
            #
            return None
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: exception={ str(e) }")
        #
        return None

    #
    #   查询账户可用于下单的余额
    #   https://developers.binance.com/docs/binance-spot-api-docs/rest-api/account-endpoints
    #
    def get_balance(self, asset: str = "USDT") -> Optional[float]:
        """
        现货账户 Spot
            /api/v3/account
        U本位合约 UMFutures
            https://fapi.binance.com
            /fapi/v2/balance
        币本位合约 CMFutures
            /dapi/v1/balance
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_non_empty_str(asset):
            raise ValueError(f"{ method_name } :: invalid asset={ asset }")
        #
        try:
            params = {}
            response = self.send_signed_request(
                "GET",
                "/fapi/v3/balance",
                params,
            )
            """
            [
                {'accountAlias': 'SgAuTiXqoCAuFzsR', 'asset': 'USDT', 'balance': '2357.28908540', 'crossWalletBalance': '2357.28908540', 'crossUnPnl': '19.29086569', 'availableBalance': '1609.65088916', 'maxWithdrawAmount': '1609.65088916', 'marginAvailable': True, 'updateTime': 1759895244544}, 
                {'accountAlias': 'SgAuTiXqoCAuFzsR', 'asset': 'USDC', 'balance': '-0.00057938', 'crossWalletBalance': '-0.00057938', 'crossUnPnl': '0.00000000', 'availableBalance': '1610.73343045', 'maxWithdrawAmount': '0.00000000', 'marginAvailable': True, 'updateTime': 1736796706381}
            ]"""
            if isinstance(response, list):
                usdt_info = next((b for b in response if b["asset"] == asset), None)
                if usdt_info:
                    return float(usdt_info["availableBalance"])
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: exception={ str(e) }")
        #
        return None

    #
    #   最新行情价格等信息
    #
    def get_price(self, symbol: str = "BTCUSDT") -> Optional[float]:
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_non_empty_str(symbol):
            raise ValueError(f"{ method_name } :: invalid symbol={ symbol }")

        try:
            """
            {'symbol': 'BTCUSDT', 'price': '123882.30', 'time': 1759742326944}
            """
            price_object = self.client.ticker_price(symbol="BTCUSDT")
            return float(price_object["price"])
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: exception={ str(e) }")
        #
        return None

    #
    #   计算币安合约可开仓量和保证金
    #
    def calculate_position_sizing(
        self,
        asset: str,  # "USDT",
        symbol: str,  # "BTCUSDT",
        leverage: int,  #   1
        order_type: EnumOrderType,  # EnumOrderType.LIMIT,
        price: float,  #   指定价格
        stop_loss_price: float,
        risk_tolerance: float = 0.01,
    ) -> Optional[PositionSizingResult]:
        """
        Params:
            stop_loss_price - 止损价格 (USDT/BTC)
            risk_tolerance  - 风险比例 (如1%传0.01)
            leverage        - 杠杆倍数
            asset           - 用于交易的资产
            symbol          - 交易对
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_non_empty_str(asset):
            raise ValueError(f"{ method_name } :: invalid asset={ asset }")
        if not DNextsTypeUtil.is_non_empty_str(symbol):
            raise ValueError(f"{ method_name } :: invalid symbol={ symbol }")
        if not DNextsTypeUtil.is_int(leverage) or leverage < 1:
            raise ValueError(f"{ method_name } :: invalid leverage={ leverage }")

        if not DNextsTypeUtil.is_number(price) or price < 0:
            raise ValueError(f"{ method_name } :: invalid price={ price }")
        if not DNextsTypeUtil.is_number(stop_loss_price) or stop_loss_price <= 0:
            raise ValueError(f"{ method_name } :: invalid stop_loss_price={ stop_loss_price }")
        if not DNextsTypeUtil.is_number(risk_tolerance) or risk_tolerance <= 0 or risk_tolerance > 1:
            raise ValueError(f"{ method_name } :: invalid risk_tolerance={ risk_tolerance }")

        # 	账户总资金（USDT）
        account_balance = self.get_balance(asset=asset)
        if account_balance is None:
            raise ValueError(f"{ method_name } :: failed to get account_balance")

        #   symble 当前价格
        if EnumOrderType.MARKET == order_type:
            #   0 表示用市场当前价计算
            price = self.get_price(symbol=symbol)
        if not DNextsTypeUtil.is_number(price) or price <= 0:
            raise ValueError(f"{ method_name } :: failed to get ticker price")

        try:
            # 可承受亏损
            risk_amount = account_balance * risk_tolerance

            # 止损点差
            price_diff = abs(price - stop_loss_price)

            # 最大可开仓量（BTC）
            max_quantity = risk_amount / price_diff

            # 仓位价值
            position_value = max_quantity * price

            # 保证金
            required_margin = position_value / leverage

            #
            return PositionSizingResult(
                max_quantity=round(max_quantity, 6),  #   最大可开仓量（BTC）
                required_margin=round(required_margin, 2),  # 保证金 / 最大可开仓量（USDT）
                risk_amount=round(risk_amount, 2),  # 可承受亏损
                price_diff=price_diff,  # 止损点差 (USDT)
                position_value=round(position_value, 2),  # 仓位价值
            )
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: exception={ str(e) }")
        #
        return None

    #
    #   策略单（strategy order），用于一次性挂出带止盈止损的组合订单（即 OCO 或 “双保险” 订单）
    #
    def place_otoco_order(
        self,
        symbol: str,  #   "BTCUSDT"
        order_side: EnumOrderSide,
        order_type: EnumOrderType,  # EnumOrderType.LIMIT,
        price: float,  #   指定价格，0 表示以市场价格计算
        quantity: float,  # quantity of symbol
        take_profit_price: float,  #   止盈价格
        stop_loss_price: float,  #   止损价格
        test_only: bool = False,
    ) -> Optional[Dict[str, Any]]:
        #
        #   New Order list - OTOCO (TRADE)
        #   https://developers.binance.com/docs/binance-spot-api-docs/rest-api/trading-endpoints
        #
        """

        Returns:
        {
            "main" : {
                "err" : None or str,        #   None 并且 order_id 为大于零的 int 值算成功
                "order_id" : None or int,
            },
            take_profit : {
                "err" : None or str,
                "order_id" : None or int,
            },
            stop_loss : {
                "err" : None or str,
                "order_id" : None or int,
            },
        }
        """

        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_non_empty_str(symbol):
            raise ValueError(f"{ method_name } :: invalid symbol={ symbol }")
        if not is_valid_enum_order_side(order_side):
            raise ValueError(f"{ method_name } :: invalid order_side={ order_side }")
        if not is_valid_enum_order_type(order_type):
            raise ValueError(f"{ method_name } :: invalid order_type={ order_type }")
        if not DNextsTypeUtil.is_number(price) or price < 0:
            raise ValueError(f"{ method_name } :: invalid price={ price }")
        if not DNextsTypeUtil.is_number(quantity) or quantity <= 0:
            raise ValueError(f"{ method_name } :: invalid quantity={ quantity }")
        if not DNextsTypeUtil.is_number(take_profit_price) or take_profit_price <= 0:
            raise ValueError(f"{ method_name } :: invalid take_profit_price={ take_profit_price }")
        if not DNextsTypeUtil.is_number(stop_loss_price) or stop_loss_price <= 0:
            raise ValueError(f"{ method_name } :: invalid stop_loss_price={ stop_loss_price }")

        if EnumOrderType.MARKET == order_type:
            #   0 表示用市场当前价计算
            price = self.get_price(symbol=symbol)
        if not DNextsTypeUtil.is_number(price) or price <= 0:
            raise ValueError(f"{ method_name } :: failed to get ticker price")

        #
        order_side = to_enum_order_side(order_side)
        order_type = to_enum_order_type(order_type)
        if EnumOrderSide.BUY == order_side:
            # pending_above_type = EnumOrderType.TAKE_PROFIT_LIMIT
            # pending_below_type = EnumOrderType.STOP_LOSS_LIMIT
            pending_above_price = take_profit_price  #   止盈
            pending_below_price = stop_loss_price  #   止损
        elif EnumOrderSide.SELL == order_side:
            # pending_above_type = EnumOrderType.STOP_LOSS_LIMIT
            # pending_below_type = EnumOrderType.TAKE_PROFIT_LIMIT
            pending_above_price = stop_loss_price  #   止损
            pending_below_price = take_profit_price  #   止盈
        else:
            raise ValueError(f"{ method_name } :: invalid order_side={ order_side }")

        if pending_above_price <= price:
            raise ValueError(f"{ method_name } :: invalid pending_above_price={ pending_above_price }, price={ price }")
        if pending_below_price >= price:
            raise ValueError(f"{ method_name } :: invalid pending_below_price={ pending_below_price }, price={ price }")

        symbol_info = self.query_symbol_info(symbol=symbol)
        if not symbol_info:
            raise ValueError(f"{ method_name } :: failed to query precision_info")
        if quantity <= symbol_info.lot_size_min_qty:
            raise ValueError(
                f"{ method_name } :: quantity < lot_size_min_qty, quantity={ quantity },lot_size_min_qty={ symbol_info.lot_size_min_qty }"
            )

        # 修正精度
        price = round(price, symbol_info.price_precision)
        quantity = round(quantity, symbol_info.quantity_precision)
        take_profit_price = round(take_profit_price, symbol_info.price_precision)
        stop_loss_price = round(stop_loss_price, symbol_info.price_precision)

        #
        #   取消所有止盈止损挂单
        #
        self.cancel_orders(symbol=symbol, order_type=EnumOrderType.TAKE_PROFIT_MARKET)
        self.cancel_orders(symbol=symbol, order_type=EnumOrderType.STOP_MARKET)
        open_orders = self.get_open_orders(symbol=symbol)
        if isinstance(open_orders, list) and len(open_orders) > 0:
            raise ValueError(f"{ method_name } :: failed to cancel_all_orders")

        #
        order_type = to_enum_order_type(order_type)
        order_map = {}
        order_map["main"] = {
            #   主单
            "symbol": symbol,
            "side": order_side.value,
            "type": order_type.value,
            "quantity": str(quantity),
            "positionSide": "LONG" if order_side.is_buy() else "SHORT",  # 必填，双向模式
        }
        if order_type in [EnumOrderType.LIMIT, EnumOrderType.LIMIT_MAKER]:
            order_map["main"]["price"] = str(price)
        if order_type in [
            EnumOrderType.LIMIT,
            EnumOrderType.LIMIT_MAKER,
            EnumOrderType.STOP_LOSS_LIMIT,
            EnumOrderType.TAKE_PROFIT_LIMIT,
        ]:
            order_map["main"]["timeInForce"] = EnumTimeInForce.GTC.value
        #
        order_map["take_profit"] = {
            #   止盈单
            "symbol": symbol,
            "side": order_side.opposite().value,
            "type": EnumOrderType.TAKE_PROFIT_MARKET.value,
            "stopPrice": str(take_profit_price),
            "closePosition": True,
            "positionSide": "LONG" if order_side.is_buy() else "SHORT",  # 止盈 / 止损的 positionSide 必须 与主单一致
        }
        order_map["stop_loss"] = {
            #   止损单
            "symbol": symbol,
            "side": order_side.opposite().value,
            "type": EnumOrderType.STOP_MARKET.value,
            "stopPrice": str(stop_loss_price),
            "closePosition": True,
            "positionSide": "LONG" if order_side.is_buy() else "SHORT",  # 止盈 / 止损的 positionSide 必须 与主单一致
        }

        if test_only:
            return order_map

        for order_name, order_value in order_map.items():
            #   创建订单
            err, order_id = self._create_order(payload=order_value)
            order_map[order_name]["err"] = err
            order_map[order_name]["order_id"] = order_id

        #   失败的订单数量
        failed_count = sum(1 for order in order_map.values() if order.get("order_id") is None)
        #   成功的订单号
        created_order_ids = [order["order_id"] for order in order_map.values() if order.get("order_id") is not None]
        if failed_count > 0:
            #   有一个订单创建失败，撤销所有已创建的订单
            self.cancel_orders(symbol=symbol, order_ids=created_order_ids)
        #
        order_map["success"] = all(
            v["err"] is None and DNextsTypeUtil.is_int(v["order_id"]) and v["order_id"] > 0 for v in order_map.values()
        )
        return order_map

    #
    #   基于风险管理的策略下单
    #
    def place_otoco_order_by_risk_tolerance(
        self,
        asset: str,  # "USDT",
        symbol: str,  # "BTCUSDT",
        leverage: int,  #   1
        order_side: EnumOrderSide,
        order_type: EnumOrderType,  # EnumOrderType.LIMIT,
        price: float,
        take_profit_price: float,  #   止盈价格
        stop_loss_price: float,
        risk_tolerance: float = 0.01,
        test_only: bool = False,
    ) -> Optional[Dict[str, Any]]:
        position_result: PositionSizingResult = self.calculate_position_sizing(
            asset=asset,
            symbol=symbol,
            leverage=leverage,
            order_type=order_type,
            price=price,
            stop_loss_price=stop_loss_price,
            risk_tolerance=risk_tolerance,
        )
        if position_result:
            return self.place_otoco_order(
                symbol=symbol,
                order_side=order_side,
                order_type=order_type,
                price=price,
                quantity=position_result.max_quantity,
                take_profit_price=take_profit_price,
                stop_loss_price=stop_loss_price,
                test_only=test_only,
            )

        return None

    #
    #   取消所有未执行的订单
    #
    def cancel_orders(
        self,
        symbol: str,
        order_type: Optional[EnumOrderType] = None,
        order_ids: List[int] = None,
    ) -> Optional[bool]:
        """
        Params:
            symbol    -
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_non_empty_str(symbol):
            raise ValueError(f"{ method_name } :: invalid symbol={ symbol }")

        order_type = to_enum_order_type(order_type)

        #   1，获得所有 open orders
        open_orders = self.get_open_orders(symbol=symbol, order_type=order_type)
        if 0 == len(open_orders):
            return True

        #   2，过滤 order_type
        if is_valid_enum_order_type(order_type):
            open_orders = [item for item in open_orders if item and "type" in item and item["type"] == order_type.value]

        #   3，过滤 order_ids
        if isinstance(order_ids, list):
            open_orders = [item for item in open_orders if item and "orderId" in item and item["orderId"] in order_ids]
        #
        if 0 == len(open_orders):
            return True

        #
        order_ids = [int(item["orderId"]) for item in open_orders if item and "orderId" in item]
        if 0 == len(order_ids):
            return True

        try:
            #   批量取消订单
            params = {
                "symbol": symbol,
                "orderIdList": json.dumps(order_ids),
            }
            response = self.send_signed_request(
                "DELETE",
                "/fapi/v1/batchOrders",
                params,
            )
            canceled = False
            if isinstance(response, list):
                if len(response) > 0:
                    canceled = all(
                        "orderId" in item and DNextsTypeUtil.is_int(item["orderId"]) and item["orderId"] > 0 for item in response
                    )
                else:
                    canceled = True
            #
            return canceled
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: exception={ str(e) }")
        #
        return None

        #         #   取消指定的订单
        #         #
        #         #   取消成功后返回：
        #         #   [
        #         #       {'orderId': 787567540553, 'symbol': 'BTCUSDT', 'status': 'CANCELED', 'clientOrderId': 'G5wuvPSn5IKDVjik1BX15W', 'price': '0.00', 'avgPrice': '0.00', 'origQty': '0.000', 'executedQty': '0.000', 'cumQty': '0.000', 'cumQuote': '0.00000', 'timeInForce': 'GTC', 'type': 'TAKE_PROFIT_MARKET', 'reduceOnly': True, 'closePosition': True, 'side': 'SELL', 'positionSide': 'LONG', 'stopPrice': '150000.00', 'workingType': 'CONTRACT_PRICE', 'priceProtect': False, ...}
        #         #   ]
        #         response = self.cancel_order(symbol=symbol, order_ids=order_ids)
        #         if isinstance(response, list):
        #             canceled = all(
        #                 "orderId" in item and DNextsTypeUtil.is_int(item["orderId"]) and item["orderId"] > 0 for item in response
        #             )
        # else:
        #     params = {
        #         "symbol": symbol,
        #     }
        #     response = self.send_signed_request(
        #         "DELETE",
        #         "/fapi/v1/allOpenOrders",
        #         params,
        #     )
        #     #   有或者没有订单被取消，都返回：
        #     #   {'code': 200, 'msg': 'The operation of cancel all open order is done.'}
        #     canceled = response and "code" in response and 200 == response["code"]
        # #
        # return canceled

    #
    #   撤销订单
    #
    def cancel_order(self, symbol: str, order_id: int) -> Optional[bool]:
        """
        https://developers.binance.com/docs/zh-CN/derivatives/usds-margined-futures/trade/rest-api/Cancel-Order

        Params:
            order_id    - listClientOrderId
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_non_empty_str(symbol):
            raise ValueError(f"{ method_name } :: invalid symbol={ symbol }")
        if not DNextsTypeUtil.is_int(order_id) or order_id <= 0:
            raise ValueError(f"{ method_name } :: invalid order_id={ order_id }")

        try:
            params = {
                "symbol": symbol,
                "orderId": order_id,
            }
            response = self.send_signed_request(
                "DELETE",
                "/fapi/v1/order",
                params,
            )
            return "orderId" in response and DNextsTypeUtil.is_int(response["orderId"]) and response["orderId"] > 0
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: exception={ str(e) }")
        #
        return None

    #
    #   查询仅当前挂单，不包含已取消、已成交
    #
    def get_open_orders(
        self,
        symbol: Optional[str] = None,
        order_type: Optional[EnumOrderType] = None,
    ) -> Optional[List[Any]]:
        """
        查看当前全部挂单
        https://developers.binance.com/docs/zh-CN/derivatives/usds-margined-futures/trade/rest-api/Current-All-Open-Orders

        现货
            https://api.binance.com
            /api/v3/openOrderList
        U本位合约
            https://fapi.binance.com
            /fapi/v1/openOrders

        Returns:
            [
                {
                    'orderId': 786868950763,
                    'symbol': 'BTCUSDT',
                    'status': 'NEW',
                    'clientOrderId': 'electron_cBfGGzdMILgCylIkEKwI',
                    'price': '0',
                    'avgPrice': '0',
                    'origQty': '0',
                    'executedQty': '0',
                    'cumQuote': '0.00000',
                    'timeInForce': 'GTE_GTC',
                    'type': 'STOP_MARKET',
                    'reduceOnly': True,
                    'closePosition': True,
                    'side': 'SELL',
                    'positionSide': 'LONG',
                    'stopPrice': '120500',
                    'workingType': 'MARK_PRICE',
                    'priceProtect': True,
                    'origType': 'STOP_MARKET',
                    'priceMatch': 'NONE',
                    'selfTradePreventionMode': 'NONE',
                    'goodTillDate': 0,
                    'time': 1759895310474,
                    'updateTime': 1759895310474
                },
                ...
            ]
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        try:
            response = self.send_signed_request(
                "GET",
                "/fapi/v1/openOrders",
                {},
            )
            if not isinstance(response, list):
                return None

            if DNextsTypeUtil.is_non_empty_str(symbol):
                response = [item for item in response if item["symbol"] == symbol]
            if is_valid_enum_order_type(order_type):
                order_type = to_enum_order_type(order_type)
                response = [item for item in response if order_type.value == item["type"]]
            #
            return response
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: exception={ str(e) }")
        #
        return None

    def get_all_orders(
        self,
        symbol: Optional[str],
        order_id: Optional[int] = None,
        exclude_order_id: Optional[int] = None,
    ) -> Optional[List[Any]]:
        """
        查询所有订单(包括历史订单) (USER_DATA)
        https://developers.binance.com/docs/zh-CN/derivatives/usds-margined-futures/trade/rest-api/All-Orders

        Params:
            order_id
                只返回此orderID及之后的订单，缺省返回最近的订单
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        try:
            params = {}
            if DNextsTypeUtil.is_int(order_id):
                params = {
                    "orderId": order_id,
                }
            response = self.send_signed_request(
                "GET",
                "/fapi/v1/allOrders",
                params,
            )
            if not isinstance(response, list):
                return None
            if DNextsTypeUtil.is_non_empty_str(symbol):
                response = [item for item in response if item["symbol"] == symbol]
            if DNextsTypeUtil.is_int(exclude_order_id):
                response = [item for item in response if item["orderId"] != exclude_order_id]
            #
            return response
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: exception={ str(e) }")
        #
        return None

    #
    #   查询订单信息
    #
    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """
        https://developers.binance.com/docs/zh-CN/derivatives/usds-margined-futures/trade/rest-api/Query-Order

        U本位合约
            https://fapi.binance.com
            /fapi/v1/order

        Response:
        {
            'orderId': 790573766547,
            'symbol': 'BTCUSDT',
            'status': 'FILLED',
            'clientOrderId': 'electron_VPJo8l5fNT093WS1bFWn',
            'price': '0.00',
            'avgPrice': '114215.90000',
            'origQty': '0.068',
            'executedQty': '0.068',
            'cumQuote': '7766.68120',
            'timeInForce': 'GTC',
            'type': 'MARKET',
            'reduceOnly': True,
            'closePosition': True,
            'side': 'SELL',
            'positionSide': 'LONG',
            'stopPrice': '114200.00',
            'workingType': 'MARK_PRICE',
            'priceProtect': True,
            'origType': 'STOP_MARKET',
            'priceMatch': 'NONE',
            'selfTradePreventionMode': 'NONE',
            'goodTillDate': 0,
            'time': 1760318683220,
            'updateTime': 1760353544033
        }

        订单状态 (status):
            NEW 新建订单
            PARTIALLY_FILLED 部分成交
            FILLED 全部成交
            CANCELED 已撤销
            REJECTED 订单被拒绝
            EXPIRED 订单过期(根据timeInForce参数规则)
            EXPIRED_IN_MATCH 订单被STP过期
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_non_empty_str(symbol):
            raise ValueError(f"{ method_name } :: invalid symbol={ symbol }")
        if not DNextsTypeUtil.is_int(order_id):
            raise ValueError(f"{ method_name } :: invalid order_id={ order_id }")

        try:
            params = {
                "symbol": symbol,
                "orderId": int(order_id),
            }
            response = self.send_signed_request(
                "GET",
                "/fapi/v1/order",
                params,
            )
            return response
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: exception={ str(e) }")
        #
        return None

    #
    #   查询持仓（合约市场）
    #
    def get_positions(
        self,
        symbol: Optional[str] = None,
        position_side: Optional[EnumPositionSide] = None,
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Params:
            symbol  - BTCUSDT
        U本位合约
            https://fapi.binance.com
            /fapi/v2/positionRisk
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        try:
            params = {}
            positions = self.send_signed_request(
                "GET",
                "/fapi/v3/positionRisk",
                params,
            )
            if not isinstance(positions, list) or 0 == len(positions):
                return None

            """
            [
                {
                    'symbol': 'BTCUSDT', 
                    'positionAmt': '0.062',     #   ⭐️
                    'entryPrice': '122005.2935484',
                    'breakEvenPrice': '122066.2961952',
                    'markPrice': '121988.80000000',
                    'unRealizedProfit': '-1.02260000',
                    'liquidationPrice': '83974.95700666',
                    'leverage': '10',
                    'maxNotionalValue': '230000000', 
                    'marginType': 'cross',
                    'isolatedMargin': '0.00000000',
                    'isAutoAddMargin': 'false',
                    'positionSide': 'LONG', #   ⭐️
                    'notional': '7563.30560000',
                    'isolatedWallet': '0',
                    'updateTime': 1759977154583,
                    'isolated': False,
                    'adlQuantile': 1
                }, 
                {
                    'symbol': 'BTCUSDT', 
                    'positionAmt': '0.000', #   ⭐️
                    'entryPrice': '0.0',
                    'breakEvenPrice': '0.0',
                    'markPrice': '121988.80000000',
                    'unRealizedProfit': '0.00000000',
                    'liquidationPrice': '0',
                    'leverage': '10',
                    'maxNotionalValue': '230000000',
                    'marginType': 'cross',
                    'isolatedMargin': '0.00000000',
                    'isAutoAddMargin': 'false',
                    'positionSide': 'SHORT',    #   ⭐️
                    'notional': '0',
                    'isolatedWallet': '0',
                    'updateTime': 1759893062644,
                    'isolated': False,
                    'adlQuantile': 0
                }
            ]
            """
            #   positionAmt > 0 持有多头
            #   positionAmt < 0 持有空头
            positions = [item for item in positions if item and "positionAmt" in item and abs(float(item["positionAmt"])) > 0]
            if DNextsTypeUtil.is_non_empty_str(symbol):
                positions = [item for item in positions if item and "symbol" in item and symbol == item["symbol"]]
            if is_valid_enum_position_side(position_side):
                #   根据用户指定的方向过滤
                position_side = to_enum_enum_position_side(position_side)
                positions = [
                    item
                    for item in positions
                    if item and "positionSide" in item and position_side.value == item["positionSide"]
                ]
            if 0 == len(positions):
                return None

            return positions
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: exception={ str(e) }")
        #
        return None

    #
    #   关闭持仓（合约市场）
    #
    def close_positions(
        self,
        symbol: Optional[str] = None,
        position_side: Optional[EnumPositionSide] = None,
        close_ratio: float = 1.0,
    ) -> Optional[List[Dict[str, Any]]]:
        """
        批量下单(TRADE)
        https://developers.binance.com/docs/zh-CN/derivatives/usds-margined-futures/trade/rest-api/Place-Multiple-Orders

        API:
        POST /fapi/v1/batchOrders

        Returns:
            []      - 表示当前没有仓位
            [...]   - 返回关闭了一个或者多个仓位的订单列表
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        try:
            if not isinstance(close_ratio, float) or close_ratio > 1.0 or close_ratio <= 0:
                raise ValueError(f"{ method_name } :: invalid close_ratio={ close_ratio }")

            #
            positions = self.get_positions(symbol=symbol, position_side=position_side)
            if not isinstance(positions, list) or 0 == len(positions):
                #
                return []

            #   关闭所有 open 的 orders
            self.cancel_orders(symbol=symbol, order_type=EnumOrderType.TAKE_PROFIT_MARKET)
            self.cancel_orders(symbol=symbol, order_type=EnumOrderType.STOP_MARKET)

            #
            close_position_orders = []
            for position in positions:
                if position and "symbol" in position and "positionAmt" in position:
                    position_amt = float(position["positionAmt"])
                    position_amt_abs = abs(position_amt) * close_ratio
                    if position_amt > 0:
                        # 如果 positionAmt > 0（你是多头），要卖出（side=SELL）相应数量以平仓。
                        close_position_orders.append(
                            {
                                "symbol": position["symbol"],
                                "positionAmt": position_amt_abs,
                                "side": "SELL",
                                "positionSide": "LONG",  # Hedge 模式下必填
                            }
                        )
                    elif position_amt < 0:
                        # 如果 positionAmt < 0（你是空头），要买入（side=BUY）相应数量以平仓。
                        close_position_orders.append(
                            {
                                "symbol": position["symbol"],
                                "positionAmt": position_amt_abs,
                                "side": "BUY",
                                "positionSide": "SHORT",  # Hedge 模式下必填
                            }
                        )
            """
            batch = [
                {
                    "symbol": "BTCUSDT",
                    "side": "SELL",
                    "type": "MARKET",
                    "quantity": "0.001",
                    "reduceOnly": True,  # 注意布尔类型
                },
                {
                    "symbol": "ETHUSDT",
                    "side": "BUY",
                    "type": "MARKET",
                    "quantity": "0.01",
                    "reduceOnly": True,
                },
            ]
            """
            batch_orders = []
            for order in close_position_orders:
                batch_orders.append(
                    {
                        "symbol": order["symbol"],
                        "side": order["side"],
                        "positionSide": order["positionSide"],
                        "type": "MARKET",
                        "quantity": str(order["positionAmt"]),
                        # "reduceOnly": "true",  # 注意布尔类型
                    }
                )

            params = {
                "batchOrders": json.dumps(batch_orders),
            }
            response = self.send_signed_request(
                "POST",
                "/fapi/v1/batchOrders",
                params,
            )
            """
            [
                {
                    'orderId': 836127885655, 
                    'symbol': 'BTCUSDT', 
                    'status': 'NEW', 
                    'clientOrderId': 'ZtaoePGsBUAHgPbh6DUa72', 
                    'price': '0.00', 
                    'avgPrice': '0.00', 
                    'origQty': '0.002', 
                    'executedQty': '0.000', 
                    'cumQty': '0.000', 
                    'cumQuote': '0.00000', 
                    'timeInForce': 'GTC', 
                    'type': 'MARKET', 
                    'reduceOnly': True, 
                    'closePosition': False, 
                    'side': 'BUY', 
                    'positionSide': 'SHORT', 
                    'stopPrice': '0.00', 
                    'workingType': 'CONTRACT_PRICE', 
                    'priceProtect': False, ...
                }
            ]
            """
            if not isinstance(response, list) or 0 == len(response):
                return None

            return response
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: exception={ str(e) }")
        #
        return None

    #
    #   设置仓位止损
    #
    def set_position_stop_loss(
        self,
        symbol: str,
        position_side: EnumPositionSide,
        stop_price: float,
        order_id: Optional[int] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        为指定订单或持仓设置止损。
        返回 True 表示设置成功。
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_non_empty_str(symbol):
            raise ValueError(f"{ method_name } :: invalid symbol={ symbol }")
        if not is_valid_enum_position_side(position_side):
            raise ValueError(f"{ method_name } :: invalid position_side={ position_side }")
        if not DNextsTypeUtil.is_number(stop_price) or stop_price <= 0:
            raise ValueError(f"{ method_name } :: invalid stop_price={ stop_price }")

        current_price = self.get_price(symbol=symbol)
        if not DNextsTypeUtil.is_number(current_price) or current_price <= 0:
            raise ValueError(f"{ method_name } :: failed to get current_price={ current_price }")

        positions = self.get_positions(symbol=symbol, position_side=position_side)
        if not isinstance(positions, list) or 0 == len(positions):
            raise ValueError(f"{ method_name } :: not positions to set stop_loss")

        #   取消之前的止损挂单
        order_ids = []
        if DNextsTypeUtil.is_int(order_id) and order_id > 0:
            order_ids = [int(order_id)]
        else:
            stop_market_open_orders = self.get_open_orders(symbol=symbol, order_type=EnumOrderType.STOP_MARKET)
            if isinstance(stop_market_open_orders, list):
                order_ids = [int(item["orderId"]) for item in stop_market_open_orders if item and "orderId" in item]
        #
        if len(order_ids) > 0:
            #   取消现有的订单
            self.cancel_orders(symbol=symbol, order_ids=order_ids)

        #   再次确认没有止损订单
        stop_market_open_orders = self.get_open_orders(symbol=symbol, order_type=EnumOrderType.STOP_MARKET)
        if isinstance(stop_market_open_orders, list) and len(stop_market_open_orders) > 0:
            raise RuntimeError(f"{ method_name } :: unable to cancel existing STOP_MARKET orders")

        #
        position_side = to_enum_enum_position_side(position_side)
        if position_side.is_long():
            #   多头持仓，平多止损
            order_side = EnumOrderSide.SELL
            if stop_price >= current_price:
                raise ValueError(
                    f"{ method_name } :: stop_price={ stop_price } must be lower then current_price={ current_price }"
                )
        elif position_side.is_short():
            #   空头持仓，平空止损
            order_side = EnumOrderSide.BUY
            if stop_price <= current_price:
                raise ValueError(
                    f"{ method_name } :: stop_price={stop_price} must be higher than current_price={current_price}"
                )
        else:
            raise RuntimeError(f"{ method_name } :: unsupported position_side={ position_side }")

        try:
            params = {
                "symbol": symbol,
                "positionSide": position_side.value,  #   持仓方向：多头LONG/空头SHORT
                "side": order_side.value,  #   订单方向：买单/卖单
                "type": EnumOrderType.STOP_MARKET.value,
                "closePosition": True,  #   仓位止损
                "stopPrice": stop_price,
            }
            response = self.send_signed_request(
                "POST",
                "/fapi/v1/order",
                params,
            )
            """
            {
                'orderId': 787620218114, 
                'symbol': 'BTCUSDT', 
                'status': 'NEW',
                'clientOrderId': '84ttDnHJ87ikaFlMrBMdAO',
                'price': '0.00',
                'avgPrice': '0.00',
                'origQty': '0.000',
                'executedQty': '0.000',
                'cumQty': '0.000',
                'cumQuote': '0.00000',
                'timeInForce': 'GTC',
                'type': 'STOP_MARKET', 
                'reduceOnly': True,
                'closePosition': True,
                'side': 'SELL',
                'positionSide': 'LONG',
                'stopPrice': '71985.20',
                'workingType': 'CONTRACT_PRICE', 
                'priceProtect': False,
                'origType': 'STOP_MARKET',
                'priceMatch': 'NONE',
                'selfTradePreventionMode': 'EXPIRE_MAKER',
                'goodTillDate': 0,
                'updateTime': 1759984784898
            }
            """
            return response
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: exception={ str(e) }")
        #
        return None

    #
    #   设置仓位止盈
    #
    def set_position_take_profit(
        self,
        symbol: str,
        position_side: EnumPositionSide,
        take_price: float,
        order_id: Optional[int] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        为指定订单或持仓设置止盈。
        返回 True 表示设置成功。
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_non_empty_str(symbol):
            raise ValueError(f"{ method_name } :: invalid symbol={ symbol }")
        if not is_valid_enum_position_side(position_side):
            raise ValueError(f"{ method_name } :: invalid position_side={ position_side }")
        if not DNextsTypeUtil.is_number(take_price) or take_price <= 0:
            raise ValueError(f"{ method_name } :: invalid take_price={ take_price }")

        current_price = self.get_price(symbol=symbol)
        if not DNextsTypeUtil.is_number(current_price) or current_price <= 0:
            raise ValueError(f"{ method_name } :: failed to get current_price={ current_price }")

        positions = self.get_positions(symbol=symbol, position_side=position_side)
        if not isinstance(positions, list) or 0 == len(positions):
            raise ValueError(f"{ method_name } :: not positions to set stop_loss")

        order_ids = []
        if DNextsTypeUtil.is_int(order_id) and order_id > 0:
            order_ids = [int(order_id)]
        else:
            take_profit_market_open_orders = self.get_open_orders(symbol=symbol, order_type=EnumOrderType.TAKE_PROFIT_MARKET)
            if isinstance(take_profit_market_open_orders, list):
                order_ids = [int(item["orderId"]) for item in take_profit_market_open_orders if item and "orderId" in item]
        #
        if len(order_ids) > 0:
            #   取消现有的订单
            self.cancel_orders(symbol=symbol, order_ids=order_ids)

        #   再次确认没有止盈订单
        take_profit_market_open_orders = self.get_open_orders(symbol=symbol, order_type=EnumOrderType.TAKE_PROFIT_MARKET)
        if isinstance(take_profit_market_open_orders, list) and len(take_profit_market_open_orders) > 0:
            raise RuntimeError(f"{ method_name } :: unable to cancel existing TAKE_PROFIT_MARKET orders")

        position_side = to_enum_enum_position_side(position_side)
        if position_side.is_long():
            #   多头持仓
            order_side = EnumOrderSide.SELL
            if take_price <= current_price:
                raise ValueError(
                    f"{ method_name } :: take_price={ take_price } must be higher then current_price={ current_price }"
                )
        elif position_side.is_short():
            #   空头持仓
            order_side = EnumOrderSide.BUY
            if take_price >= current_price:
                raise ValueError(
                    f"{ method_name } :: take_price={ take_price } must be lower then current_price={ current_price }"
                )
        else:
            raise RuntimeError(f"{ method_name } :: unsupported position_side={ position_side }")

        try:
            params = {
                "symbol": symbol,
                "positionSide": position_side.value,  #   持仓方向：多头/空头
                "side": order_side.value,  #   订单方向：买单/卖单
                "type": EnumOrderType.TAKE_PROFIT_MARKET.value,
                "closePosition": True,  #   仓位止盈
                "stopPrice": take_price,
            }
            response = self.send_signed_request(
                "POST",
                "/fapi/v1/order",
                params,
            )
            """
            {
                'orderId': 787621135577,
                'symbol': 'BTCUSDT',
                'status': 'NEW',
                'clientOrderId': 'c3yo9qkNFPqU3dHQSU55T4', 
                'price': '0.00',
                'avgPrice': '0.00',
                'origQty': '0.000',
                'executedQty': '0.000',
                'cumQty': '0.000',
                'cumQuote': '0.00000',
                'timeInForce': 'GTC',
                'type': 'TAKE_PROFIT_MARKET',
                'reduceOnly': True,
                'closePosition': True,
                'side': 'SELL',
                'positionSide': 'LONG',
                'stopPrice': '172025.20',
                'workingType': 'CONTRACT_PRICE',
                'priceProtect': False,
                'origType': 'TAKE_PROFIT_MARKET', 
                'priceMatch': 'NONE',
                'selfTradePreventionMode': 'EXPIRE_MAKER',
                'goodTillDate': 0,
                'updateTime': 1759984941916
            }
            """
            return response
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: exception={ str(e) }")
        #
        return None

    #
    #   校正服务器与本地时间后，发送带有签名的请求
    #
    def send_signed_request(self, http_method, url_path, payload=None, special=False):
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if payload is None:
            payload = {}

        synced_timestamp = self.get_synced_timestamp()
        if not DNextsTypeUtil.is_int(synced_timestamp):
            raise ValueError(f"{ method_name } :: failed to get synced_timestamp")

        payload["timestamp"] = synced_timestamp
        query_string = self.client._prepare_params(payload, special)
        payload["signature"] = self.client._get_sign(query_string)
        return self.client.send_request(http_method, url_path, payload, special)

    def get_synced_timestamp(self) -> Optional[int]:
        server_time = self.get_server_timestamp()
        if not DNextsTypeUtil.is_int(server_time):
            return None
        #
        local_time = int(time.time() * 1000)
        offset = server_time - local_time
        return int(time.time() * 1000) + offset

    def _create_order(
        self,
        payload: Any,
    ) -> Tuple[Optional[str], Optional[int]]:
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        try:
            order_id = None
            response = self.send_signed_request(
                "POST",
                "/fapi/v1/order",
                payload,
            )
            if response and "orderId" in response:
                order_id = int(response["orderId"])
            #   787563326277
            return None, order_id
        except Exception as e:
            DNextsLogUtil.error(f"{ method_name } :: exception={ str(e) }")
            return str(e), None
