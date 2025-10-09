from dataclasses import dataclass


@dataclass
class PrecisionInfo:

    price_precision: int
    quantity_precision: int


def is_valid_precision_info(obj) -> bool:
    if not isinstance(obj, PrecisionInfo):
        return False
    if not isinstance(obj.price_precision, (int)):
        return False
    if not isinstance(obj.quantity_precision, (int)):
        return False

    return True
