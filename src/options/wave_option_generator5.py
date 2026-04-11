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
            if ix == 0:
                wave_option_set.add(WaveOption(ix, 0, 0, 0, 0))
                continue

            for jx in range(0, self.up_to):
                if jx == 0:
                    wave_option_set.add(WaveOption(ix, jx, 0, 0, 0))
                    continue

                for kx in range(0, self.up_to):
                    if kx == 0:
                        wave_option_set.add(WaveOption(ix, jx, kx, 0, 0))
                        continue

                    for lx in range(0, self.up_to):
                        if lx == 0:
                            wave_option_set.add(WaveOption(ix, jx, kx, lx, 0))
                            continue

                        for mx in range(0, self.up_to):
                            wave_option = WaveOption(ix, jx, kx, lx, mx)
                            wave_option_set.add(wave_option)
        #
        return wave_option_set
