from typing import Set
from .wave_option import WaveOption
from .wave_option_generator import WaveOptionGenerator


#
#   生成完整的五段结构 [i, j, k, l, m]，用于 推动波（Impulse）12345。
#   严格处理前段为零时，后续全部设为零，保证波动结构合理。
#
#   WaveOptionGenerator for impulsive 12345 movements
#
class WaveOptionGenerator5(WaveOptionGenerator):

    def populate(self) -> Set[WaveOption]:
        wave_option_set = set()

        for ix in range(0, self.up_to):
            for jx in range(0, self.up_to):
                for kx in range(0, self.up_to):
                    for lx in range(0, self.up_to):
                        for mx in range(0, self.up_to):

                            if ix == 0:
                                jx = kx = lx = mx = 0
                            if jx == 0:
                                kx = lx = mx = 0
                            if kx == 0:
                                lx = mx = 0
                            if lx == 0:
                                mx = 0
                            wave_option = WaveOption(ix, jx, kx, lx, mx)
                            wave_option_set.add(wave_option)
        #
        return wave_option_set
