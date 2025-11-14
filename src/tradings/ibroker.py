from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional

from enums.tradings.enum_order_side import EnumOrderSide
from enums.tradings.enum_order_type import EnumOrderType
from enums.tradings.enum_position_side import EnumPositionSide
from models.tradings.position_sizing_result import PositionSizingResult


class IBroker(ABC):
    """
    抽象交易所接口，用于定义统一的交易操作。
    各交易所实现类（BinanceTrader、OKXTrader等）需实现这些方法。
    """

    @abstractmethod
    def get_server_timestamp(self) -> Optional[int]:
        """
        返回交易所服务器时间，13位 int 值，毫秒（milliseconds）
        """

    @abstractmethod
    def get_exchange_name(self) -> Optional[str]:
        """返回交易所名称（如 binance、okx）"""

    @abstractmethod
    def query_exchange_info(self) -> Any:
        """获取交易所信息"""

    @abstractmethod
    def get_balance(self, asset: str = "USDT") -> Optional[float]:
        """查询账户可用于下单的余额"""

    @abstractmethod
    def get_price(self, symbol: str = "BTCUSDT") -> Dict[str, Any]:
        """最新行情价格等信息"""

    @abstractmethod
    def calculate_position_sizing(
        self,
        asset: str,  # "USDT",
        symbol: str,  # "BTCUSDT",
        leverage: int,  #   1
        stop_loss_price: float,
        risk_tolerance: float = 0.01,
    ) -> PositionSizingResult:
        """计算币安合约可开仓量和保证金"""

    @abstractmethod
    def place_otoco_order(
        self,
        symbol: str,  #   "BTCUSDT"
        order_side: EnumOrderSide,
        order_type: EnumOrderType,  # EnumOrderType.LIMIT,
        price: float,
        quantity: float,  # quantity of symbol
        take_profit_price: float,  #   止盈价格
        stop_loss_price: float,  #   止损价格
        test_only: bool = False,
    ):
        """创建 otoco 订单"""

    @abstractmethod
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
    ):
        """基于风险管理的策略下单"""

    @abstractmethod
    def cancel_orders(self, symbol: str) -> bool:
        """取消所有未执行的订单"""

    @abstractmethod
    def cancel_order(self, symbol: str, order_id: int) -> bool:
        """撤销订单"""

    @abstractmethod
    def get_open_orders(
        self,
        symbol: Optional[str] = None,
        order_type: Optional[EnumOrderType] = None,
    ) -> List[Any]:
        """查询仅当前挂单，不包含已取消、已成交"""

    @abstractmethod
    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """查询订单信息"""

    @abstractmethod
    def get_positions(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """查询持仓（合约市场）"""

    @abstractmethod
    def set_position_stop_loss(
        self,
        symbol: str,
        position_side: EnumPositionSide,
        stop_price: float,
        order_id: Optional[int] = None,
    ) -> Optional[Dict[str, Any]]:
        """设置仓位止损"""

    @abstractmethod
    def set_position_take_profit(
        self,
        symbol: str,
        position_side: EnumPositionSide,
        take_price: float,
        order_id: Optional[int] = None,
    ) -> Optional[Dict[str, Any]]:
        """设置仓位止盈"""
