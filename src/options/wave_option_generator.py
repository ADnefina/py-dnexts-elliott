from abc import ABC, abstractmethod
from typing import List, Set, ClassVar

from options.wave_option import WaveOption


class WaveOptionGenerator(ABC):

    #   全局缓存
    _sorted_options_cache: ClassVar[dict[tuple[type, int], tuple[WaveOption, ...]]] = {}

    def __init__(self, up_to: int):
        if not isinstance(up_to, int) or up_to < 0:
            raise ValueError(f"{self.__class__.__name__} :: invalid up_to={up_to}")

        self.__up_to = up_to

        cache_key = (self.__class__, self.__up_to)
        sorted_options = self._sorted_options_cache.get(cache_key)
        if sorted_options is None:
            sorted_options = tuple(sorted(self.populate()))
            self._sorted_options_cache[cache_key] = sorted_options

        #
        self._sorted_options = sorted_options

    @property
    def up_to(self) -> int:
        return self.__up_to

    #
    #   获取 options 的总的数量
    #
    @property
    def number(self) -> int:
        return len(self._sorted_options)

    @abstractmethod
    def populate(self) -> Set[WaveOption]:
        pass

    #
    #   Will sort from small to large values [0,0,0,0,0] -> [n, n, n, n, n]
    #   获取排序后的 options
    #
    @property
    def sorted_options(self) -> List[WaveOption]:
        # #   因为 WaveOption.__repr__，所以在调试和打印时看到的是 "[i, j, k, l, m]"

        # #   将 self.option_set set 强制转换成 List[WaveOption]
        # all_wave_options = list(self.option_set)

        # #   调用 WaveOption 类里定义的 __lt__ 方法（小于比较），从而给对象排序
        # #   返回排序后的 List[WaveOption]，其中的每个元素还是 WaveOption
        # return sorted(all_wave_options)
        #
        return list(self._sorted_options)
