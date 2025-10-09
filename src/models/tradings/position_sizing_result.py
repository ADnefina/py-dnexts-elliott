from dataclasses import dataclass


@dataclass
class PositionSizingResult:
    """
    仓位尺寸计算结果
    根据风险控制规则计算出的合约仓位结果
    """

    # 最大可开仓量的 symbol
    max_quantity: float

    # 保证金/开仓金额 (USDT)
    required_margin: float

    # 可承受亏损 (USDT)
    risk_amount: float

    # 止损点差 (USDT)
    price_diff: float

    # 仓位总价值 (USDT)
    position_value: float


def is_valid_position_sizing_result(obj) -> bool:
    if not isinstance(obj, PositionSizingResult):
        return False
    if not isinstance(obj.max_quantity, (int, float)) or obj.max_quantity <= 0:
        return False
    if not isinstance(obj.required_margin, (int, float)) or obj.required_margin <= 0:
        return False
    if not isinstance(obj.risk_amount, (int, float)) or obj.risk_amount < 0:
        return False
    if not isinstance(obj.price_diff, (int, float)) or obj.price_diff < 0:
        return False
    if not isinstance(obj.position_value, (int, float)) or obj.position_value <= 0:
        return False

    return True
