from dataclasses import dataclass, fields
from typing import Tuple

import numpy as np


@dataclass
class ElliottChannelPoints:

    #   upper point 1,2
    upper_p1: Tuple[float, float]
    upper_p2: Tuple[float, float]

    #   lower point 1,2
    lower_p1: Tuple[float, float]
    lower_p2: Tuple[float, float]


def is_valid_elliott_channel_point(val) -> bool:
    return (
        isinstance(val, tuple)
        and len(val) == 2
        and all((isinstance(x, (int, float, complex, np.number)) and not isinstance(x, bool)) for x in val)
    )


def is_valid_elliott_channel_points(val) -> bool:
    if not isinstance(val, ElliottChannelPoints):
        return False

    # 遍历 dataclass 的每个字段
    for field in fields(ElliottChannelPoints):
        attr_value = getattr(val, field.name)
        if not is_valid_elliott_channel_point(attr_value):
            return False

    return True
