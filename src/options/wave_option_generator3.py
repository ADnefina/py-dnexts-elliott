from typing import Set
from .wave_option import WaveOption
from .wave_option_generator import WaveOptionGenerator


#
#   生成三段结构 [i, j, k]，通常对应于 修正波 ABC。
#   自动处理波动为零的情况（例如 i 为 0，则 j、k 也设为 0）。
#
#   WaveOption for corrective (ABC) like movements
#
class WaveOptionGenerator3(WaveOptionGenerator):

    def populate(self) -> Set[WaveOption]:
        wave_option_set = set()

        for i in range(0, self.up_to):
            if i == 0:
                wave_option_set.add(WaveOption(i, 0, 0, None, None))
                continue

            for j in range(0, self.up_to):
                if j == 0:
                    wave_option_set.add(WaveOption(i, j, 0, None, None))
                    continue

                for k in range(0, self.up_to):
                    wave_option = WaveOption(i, j, k, None, None)
                    wave_option_set.add(wave_option)
        #
        return wave_option_set
