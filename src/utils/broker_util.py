from utils.type_util import TypeUtil


class BrokerUtil:
    @staticmethod
    def is_valid_risk_tolerance(risk_tolerance: float):
        return TypeUtil.is_float(risk_tolerance) and risk_tolerance > 0.0 and risk_tolerance <= 1.0

    @staticmethod
    def is_valid_leverage(leverage: int):
        return TypeUtil.is_int(leverage) and leverage >= 1
