from enum import Enum
from typing import Optional, Union


#
#   定义 EnumWave 枚举值
#
class EnumSubwaveLabel(str, Enum):
    WAVE1 = "1"
    WAVE2 = "2"
    WAVE3 = "3"
    WAVE4 = "4"
    WAVE5 = "5"

    WAVEA = "A"
    WAVEB = "B"
    WAVEC = "C"
    WAVED = "D"
    WAVEE = "E"

    WAVEW = "W"
    WAVEX = "X"
    WAVEY = "Y"
    WAVEXX = "XX"
    WAVEZ = "Z"

    @property
    def wave_name(self) -> Optional[str]:
        if isinstance(self, EnumSubwaveLabel):
            return f"Wave{ self.value }"
        #
        return None

    @property
    def wave_number(self) -> int:
        # 数字型，直接转
        if self.value.isdigit():
            return int(self.value)

        mapping = {
            # A-E 的映射
            EnumSubwaveLabel.WAVEA: 1,
            EnumSubwaveLabel.WAVEB: 2,
            EnumSubwaveLabel.WAVEC: 3,
            EnumSubwaveLabel.WAVED: 4,
            EnumSubwaveLabel.WAVEE: 5,
            # W-Z 的映射
            EnumSubwaveLabel.WAVEW: 1,
            EnumSubwaveLabel.WAVEX: 2,
            EnumSubwaveLabel.WAVEY: 3,
            EnumSubwaveLabel.WAVEXX: 4,
            EnumSubwaveLabel.WAVEZ: 5,
        }
        if self in mapping:
            return mapping[self]

        #
        raise ValueError(f"EnumSubwaveLabel.wave_number :: unsupported value: {self.value}")


def is_valid_enum_subwave_label(value: Union[str, int]) -> bool:
    try:
        if isinstance(value, int):
            value = str(value)
        #
        EnumSubwaveLabel(value)
        return True
    except ValueError:
        return False


def to_enum_subwave_label(value: Union[str, int, EnumSubwaveLabel]) -> Optional[EnumSubwaveLabel]:
    try:
        if isinstance(value, EnumSubwaveLabel):
            return value
        if isinstance(value, int):
            value = str(value)
        return EnumSubwaveLabel(value)
    except Exception:
        # except Exception:
        #   只捕获 继承自 Exception 的异常
        #   常见的程序错误都会被捕获，例如：
        #   ValueError、KeyError、TypeError、AttributeError
        # 不会捕获系统退出类异常，例如：
        #   SystemExit、KeyboardInterrupt（Ctrl+C 中断）、GeneratorExit
        # 是推荐的写法，因为它不会吞掉程序的中断信号或系统退出请求。
        #
        # 如果只写 except:
        #     这样写有风险：
        # 用户想退出程序时也会被捕获，导致程序无法响应 Ctrl+C。
        # 系统退出异常也会被捕获，可能导致程序意外继续运行。
        # 一般 不推荐，除非你确实要“吞掉一切错误”，例如在顶层程序捕获未处理异常打印日志。
        #
        return None


#
#   根据子浪编号获取 label
#
def get_subwave_label(
    subwave_num: int,
    is_wxyxxz: Optional[bool] = None,
) -> EnumSubwaveLabel:
    """
    Params:
        subwave_num     - 子浪编号
        is_wxyxxz       - True 表示 WXY，WXYXXZ 浪；
                          False 表示 ABC，ABCDE 浪；
                          None 表示 1，2，3，4，5 浪；
    """
    method_name = "get_subwave_label"
    wave_label_map = {
        "abcde": [
            EnumSubwaveLabel.WAVEA,
            EnumSubwaveLabel.WAVEB,
            EnumSubwaveLabel.WAVEC,
            EnumSubwaveLabel.WAVED,
            EnumSubwaveLabel.WAVEE,
        ],
        "wxyxxz": [
            EnumSubwaveLabel.WAVEW,
            EnumSubwaveLabel.WAVEX,
            EnumSubwaveLabel.WAVEY,
            EnumSubwaveLabel.WAVEXX,
            EnumSubwaveLabel.WAVEZ,
        ],
    }
    # 校验 number
    if subwave_num not in [1, 2, 3, 4, 5]:
        raise ValueError(f"{ method_name } :: num must be one of 1, 2, 3, 4, 5")

    # 决定使用哪个 label 列表
    if is_wxyxxz is False:
        #   表示 ABC，ABCDE 浪
        labels = wave_label_map["abcde"]
        label = labels[subwave_num - 1]
    elif is_wxyxxz is True:
        #   True 表示 WXY，WXYXXZ 浪；
        labels = wave_label_map["wxyxxz"]
        label = labels[subwave_num - 1]
    else:
        #   None 表示 1，2，3，4，5 浪；
        label = str(subwave_num)

    #
    return EnumSubwaveLabel(label)
