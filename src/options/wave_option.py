import json
from typing import List

from dnextsutils.utils import DNextsSysUtil


#
#   波浪选项（WaveOptions）是一个整数列表，用于表示在寻找单调波浪（MonoWave）时应跳过的中间极小值 / 极大值的数量。
#   例如，[1, 0, 0, 0, 0] 表示在寻找第一个向上单调波浪（MonoWaveUp）时，将跳过首次找到的极大值。
#
#   WaveOption are a list of integers denoting the number of intermediate min / maxima should be skipped while
#   finding a MonoWave.
#
#   E.g. [1,0,0,0,0] will skip the first found maxima for the first MonoWaveUp.
#
class WaveOption:

    #   明确声明要序列化的字段
    JSON_FIELDS = ["i", "j", "k", "l", "m"]

    #
    #   构造函数
    #
    def __init__(self, i: int, j: int = None, k: int = None, l: int = None, m: int = None):
        self.i = i
        self.j = j
        self.k = k
        self.l = l
        self.m = m

    def __repr__(self):
        return f"[{self.i}, {self.j}, {self.k}, {self.l}, {self.m}]"

    @property
    def values(self) -> List[int]:
        if self.m is not None:
            return [self.i, self.j, self.k, self.l, self.m]
        elif self.l is not None:
            return [self.i, self.j, self.k, self.l]
        elif self.k is not None:
            return [self.i, self.j, self.k]
        elif self.j is not None:
            return [self.i, self.j]
        elif self.i is not None:
            return [self.i]
        else:
            return []

    @property
    def string_values(self) -> str:
        arr = self.values
        if len(arr) > 1:
            return ",".join(map(str, arr))
        elif 1 == len(arr):
            return arr[0]
        else:
            return ""

    @staticmethod
    def is_valid_values(arr: List[int], expected_len: int = 5) -> bool:
        """
        检查数组是否符合要求：
        - 数组长度必须等于 expected_len
        - expected_len 只能是 3 或 5
        - 数组所有元素必须是 int 类型
        """
        if expected_len not in (3, 5):
            raise ValueError("WaveOption.is_valid_values :: expected_len 只能是 3 或 5")

        if not isinstance(arr, (list, tuple)):
            return False

        if len(arr) != expected_len:
            return False

        if not all(isinstance(x, int) for x in arr):
            return False

        return True

    def __hash__(self):
        #   获取 WaveOption 的整数列表
        values = self.values

        #   去掉 None 元素以及后面的所有元素
        if None in values:
            index = values.index(None)
            values = values[:index]

        #   转换为 tuple，并确保元素都是 int
        values_tuple = tuple(int(v) for v in values)

        return hash(values_tuple)

    def __eq__(self, other):
        if not isinstance(other, WaveOption):
            return NotImplemented
        return self.values == other.values

    #
    #   implementation of a ranking of WaveOption. [1,0,0,0,0] should be larger than [0,0,0,0,0] and [1,2,0,0,0] should
    #   be larger than [1,1,0,0,0] etc.
    #
    #   As the sets in the Generators are not sorted, the implementation helps to sort the WaveOption and go from
    #   smallest / shortest waves, e.g. [0,0,0,0,0] to larger ones
    #
    def __lt__(self, other):
        if not isinstance(other, WaveOption):
            return NotImplemented
        return self.values < other.values

        # # WaveOption has [i, j, k, l, m]

        # if self.i < other.i:
        #     return True

        # elif self.i == other.i:

        #     if self.j < other.j:
        #         return True

        #     elif self.j == other.j:

        #         if self.k == other.k:
        #             if self.l < other.l:
        #                 return True
        #             elif self.l == other.l:
        #                 if self.m < other.m:
        #                     return True
        #                 else:
        #                     return False
        #             else:
        #                 return False

        #         elif self.k < other.k:
        #             return True
        #         else:
        #             return False
        #     else:
        #         return False

        # else:
        #     return False

    #
    #   序列化为 dict
    #
    def to_dict(self):
        return {f: getattr(self, f) for f in self.JSON_FIELDS}

    #
    #   反序列化为 WaveOption 实例
    #
    @classmethod
    def from_dict(cls, d):
        if isinstance(d, WaveOption):
            return d
        return cls(**{f: d.get(f) for f in cls.JSON_FIELDS})

    #
    #   从属性 .values 的返回值重构类
    #
    @classmethod
    def from_values(cls, d):
        """
        使用 values() 返回的整数列表创建 WaveOption 实例。
        支持长度从 1 到 5。
        """
        if isinstance(d, WaveOption):
            return d

        if not isinstance(d, list):
            raise TypeError(f"{ cls.__name__ }.{ DNextsSysUtil.current_method_name() } :: expected a list, got {type(d).__name__}")

        if not all(isinstance(x, int) for x in d):
            raise ValueError(f"{ cls.__name__ }.{ DNextsSysUtil.current_method_name() } :: all elements in the list must be integers")

        if not 1 <= len(d) <= 5:
            raise ValueError(f"{ cls.__name__ }.{ DNextsSysUtil.current_method_name() } :: list length must be between 1 and 5")

        #   补全长度为 5，使用 None 填充
        full_values = d + [None] * (5 - len(d))
        return cls(*full_values)

    #
    #   序列化成 JSON 字符串
    #
    def to_json(self):
        try:
            return json.dumps(self.to_dict())
        except Exception as e:
            print(f"WaveOption.to_json error: {e}")
            return None

    #
    #   从 JSON 字符串反序列化为类实例
    #
    @classmethod
    def from_json(cls, json_str):
        try:
            data = json.loads(json_str)
            return cls.from_dict(data)
        except Exception as e:
            print(f"WaveOption.from_json error: {e}")
            return None
