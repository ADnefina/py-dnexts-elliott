# db_queue.py
from typing import Optional

from sqlalchemy import select, text

from database import get_session
from entities.trading_orders import TradingOrders
from enums.tradings.enum_order_side import EnumOrderSide, is_valid_enum_order_side, to_enum_order_side

from dnextsutils.utils import DNextsSysUtil
from dnextsutils.utils import DNextsTypeUtil


class PgTradingOrderService:
    def __init__(self):
        pass

    #
    #   删除所有记录
    #
    def clear_all(self) -> int:
        """
        Returns:
            删除的行数
        """
        with get_session() as session:
            with session.begin():  # 自动事务管理
                res = session.execute(text("DELETE FROM trading_orders;"))
                return res.rowcount

    @staticmethod
    def is_valid_order_role(order_role: str) -> bool:
        return order_role in ["main", "take_profit", "stop_loss"]

    #
    #   save trading
    #
    def save_order(
        self,
        trading_id: int,
        subwave_no: int,
        order_side: EnumOrderSide,
        order_role: str,
        order_id: str,
        order_info: str = None,
    ) -> Optional[int]:
        """
        Params:
            payload  -
        Returns:
            id
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_int(trading_id) or trading_id <= 0:
            msg = f"{ method_name } :: invalid trading_id={ trading_id }"
            raise ValueError(msg)
        if not DNextsTypeUtil.is_int(subwave_no) or subwave_no <= 0:
            msg = f"{ method_name } :: invalid subwave_no={ subwave_no }"
            raise ValueError(msg)
        if not is_valid_enum_order_side(order_side):
            msg = f"{ method_name } :: invalid order_side={ order_side }"
            raise ValueError(msg)
        if not PgTradingOrderService.is_valid_order_role(order_role):
            msg = f"{ method_name } :: invalid order_role={ order_role }"
            raise ValueError(msg)
        if not isinstance(order_id, str):
            msg = f"{ method_name } :: invalid order_id={ order_id }"
            raise ValueError(msg)
        if order_info is not None:
            if not isinstance(order_info, str):
                msg = f"{ method_name } :: invalid order_info={ order_info }"
                raise ValueError(msg)

        #
        order_side = to_enum_order_side(order_side)
        with get_session() as session:
            with session.begin():  # 自动事务管理
                res = session.execute(
                    text(
                        """
                        INSERT INTO trading_orders 
                            ( trading_id, subwave_no, order_side, order_role, order_id, order_info )
                        VALUES 
                            ( :trading_id, :subwave_no, :order_side, :order_role, :order_id, :order_info )
                        ON CONFLICT 
                            ( trading_id, subwave_no, order_role )
                        DO UPDATE SET trading_id = EXCLUDED.trading_id  -- 💚 并不实际修改数据
                        RETURNING id                            -- 💚 无论是否有冲突，都会返回 id
                        """
                    ),
                    {
                        "trading_id": trading_id,
                        "subwave_no": subwave_no,
                        "order_side": order_side,
                        "order_role": order_role,
                        "order_id": order_id,
                        "order_info": order_info,
                    },
                )
                row = res.first()
                return row[0] if row else None

    #
    #   根据 id 获取完整记录
    #
    def get_by_id(self, id: int) -> Optional[TradingOrders]:
        """
        根据 id 查询完整记录

        Args:
            id: 记录 ID

        Returns:
            TradingStatus 或 None
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_int(id) or id <= 0:
            msg = f"{ method_name } :: invalid id={ id }"
            raise ValueError(msg)

        with get_session() as session:
            # 使用 ORM 查询
            stmt = select(TradingOrders).where(TradingOrders.id == id)
            row = session.execute(stmt).scalars().first()  # .scalars() 返回 ORM 映射对象
            if row:
                # row 会自动映射为 TradingStatus
                return row
        #
        return None

    def get_by_order_role(
        self,
        trading_id: int,
        subwave_no: int,
        order_role: str,
    ) -> Optional[TradingOrders]:
        """
        根据 id 查询完整记录

        Args:
            trading_id, subwave_no, order_role

        Returns:
            TradingStatus 或 None
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_int(trading_id) or trading_id <= 0:
            msg = f"{ method_name } :: invalid trading_id={ trading_id }"
            raise ValueError(msg)

        if not DNextsTypeUtil.is_int(subwave_no) or subwave_no <= 0:
            msg = f"{ method_name } :: invalid subwave_no={ subwave_no }"
            raise ValueError(msg)

        if not PgTradingOrderService.is_valid_order_role(order_role):
            msg = f"{ method_name } :: invalid order_role={ order_role }"
            raise ValueError(msg)

        with get_session() as session:
            stmt = (
                select(TradingOrders)
                .where(TradingOrders.trading_id == trading_id)
                .where(TradingOrders.subwave_no == subwave_no)
                .where(TradingOrders.order_role == order_role)
            )

            row = session.execute(stmt).scalars().first()
            return row if row else None

    #
    #   获取当前任务
    #
    def get_all_by_trading_id(
        self,
        trading_id: int,
    ) -> Optional[TradingOrders]:
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_int(trading_id) or trading_id <= 0:
            msg = f"{ method_name } :: invalid trading_id={ trading_id }"
            raise ValueError(msg)

        with get_session() as session:
            stmt = select(TradingOrders).where(TradingOrders.trading_id == trading_id).order_by(TradingOrders.id.desc())
            rows = session.execute(stmt).scalars().all()
            return rows if rows else []
