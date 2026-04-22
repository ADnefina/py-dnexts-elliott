from __future__ import annotations
from abc import ABC, abstractmethod
from typing import List

from dnextsutils.utils import DNextsTypeUtil


#
#   base class for implementing wave rules
#
class WaveRule(ABC):

    def __init__(
        self,
        name: str,
    ):
        assert DNextsTypeUtil.is_non_empty_str(name)

        self.name: str = name
        self.conditions = self.set_conditions()

    #
    #   定义继承类必须实现的方法
    #
    @abstractmethod
    def set_conditions(self) -> dict:
        pass

    def get_rule_keys(self) -> List[str]:
        """
        返回该规则的所有 keys，例如：[ "w12_a", "w12_b", ... ]
        """
        return self.conditions.keys()

    def __repr__(self):
        """
        __repr__ 是 Python 中的一个特殊方法，用于定义一个对象的“官方字符串表示”。

        作用：
        当你在调试、打印或查看对象时，Python 会调用这个方法来显示对象的内容。

        例如：
            class Person:
                def __init__(self, name):
                    self.name = name
                def __repr__(self):
                    return f"Person(name='{self.name}')"

            p = Person("Alice")
            print(p)

            输出：
            Person(name='Alice')

            如果没有 __repr__，你会看到像这样默认的输出：
            <__main__.Person object at 0x7f9d9d91d9a0>
        """
        return str(self.conditions)
