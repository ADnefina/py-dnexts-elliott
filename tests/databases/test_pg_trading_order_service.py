from enums.tradings.enum_order_side import EnumOrderSide
from services.data.pg_trading_order_service import PgTradingOrderService

pg_trading_order_service = PgTradingOrderService()


def test_save_order():
    pg_trading_order_service.clear_all()

    trading_id = 12345
    subwave_no = 1
    order_id = 1
    for order_role in ["main", "take_profit", "stop_loss"]:
        order_id = order_id + 1
        pg_trading_order_service.save_order(
            trading_id=trading_id,
            subwave_no=subwave_no,
            order_side=EnumOrderSide.BUY,
            order_role=order_role,
            order_id=str(order_id),
            order_info=None,
        )

    all_orders = pg_trading_order_service.get_all_by_trading_id(trading_id=trading_id)
    assert isinstance(all_orders, list)
    assert len(all_orders) >= 3

    order = pg_trading_order_service.get_by_order_role(
        trading_id=trading_id,
        subwave_no=subwave_no,
        order_role="main",
    )
    assert order
    assert order.trading_id == trading_id
    assert order.subwave_no == subwave_no
    assert order.order_role == "main"


if __name__ == "__main__":
    test_save_order()
