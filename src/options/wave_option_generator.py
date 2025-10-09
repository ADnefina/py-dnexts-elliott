from abc import ABC, abstractmethod
from typing import List, Set

from options.wave_option import WaveOption


class WaveOptionGenerator(ABC):
    def __init__(self, up_to: int):
        self.__up_to = up_to
        self.option_set = self.populate()

    @property
    def up_to(self) -> int:
        return self.__up_to

    #
    #   获取 options 的总的数量
    #
    @property
    def number(self) -> int:
        return len(self.option_set)

    @abstractmethod
    def populate(self) -> Set[WaveOption]:
        pass

    #
    #   Will sort from small to large values [0,0,0,0,0] -> [n, n, n, n, n]
    #   获取排序后的 options
    #
    @property
    def sorted_options(self) -> List[WaveOption]:
        #   因为 WaveOption.__repr__，所以在调试和打印时看到的是 "[i, j, k, l, m]"

        #   将 self.option_set set 强制转换成 List[WaveOption]
        all_wave_options = list(self.option_set)

        #   调用 WaveOption 类里定义的 __lt__ 方法（小于比较），从而给对象排序
        #   返回排序后的 List[WaveOption]，其中的每个元素还是 WaveOption
        return sorted(all_wave_options)
