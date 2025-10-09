from typing import Set
from .wave_option import WaveOption
from .wave_option_generator import WaveOptionGenerator


#
#   用于生成简单的 2 段波动（通常用于12波结构）。
#   格式如 [i, j]。
#
#   WaveOption for 12 Waves
#
class WaveOptionGenerator2(WaveOptionGenerator):

    def populate(self) -> Set[WaveOption]:
        wave_option_set = set()

        for i in range(0, self.up_to):
            for j in range(0, self.up_to):
                if i == 0:
                    j = 0

                wave_option = WaveOption(i, j, None, None, None)
                wave_option_set.add(wave_option)

        return wave_option_set
