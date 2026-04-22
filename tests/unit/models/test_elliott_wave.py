from tests.fixtures.generators.mono_wave_generator import MonoWaveGenerator
from models.elliott_wave import ElliottWave
from enums.enum_market_trend import EnumMarketTrend
from dnextsutils import DNextsEnumTimeframe
from enums.enum_wave_category import EnumWaveCategory
from enums.enum_wave_result import EnumWaveResult
from enums.enum_wave_type import EnumWaveType
from options.wave_option_generator3 import WaveOptionGenerator3


def test_elliott_wave_duplicates():
    # 随机取一个 option
    wave_option_gen_3 = WaveOptionGenerator3(up_to=15)
    assert wave_option_gen_3.number > 0
    # wave_option_3 = wave_option_gen_3.sorted_options[random.randint(0, wave_option_gen_3.number - 1)]

    #   随机生成几个 MonoWave
    random_mono_waves = MonoWaveGenerator.generate_valid_mono_waves(count=3, num_candles=46)

    loop = 1
    ellitto_wave_set = set()
    for wave_option in wave_option_gen_3.sorted_options:
        #   生成 ElliottWave
        elliott_wave = ElliottWave(
            market_trend=EnumMarketTrend.UPTREND,
            wave_category=EnumWaveCategory.MOTIVE,
            wave_type=EnumWaveType.IMPULSE,
            wave_result=EnumWaveResult.FULL_SUCCESSFUL,
            wave_option=wave_option,
            timeframe=DNextsEnumTimeframe.one_week,
            wave_timestamp_start=1636329600000,
            wave_timestamp_end=1737619200000,
            subwaves=random_mono_waves,
        )
        if elliott_wave not in ellitto_wave_set:
            ellitto_wave_set.add(elliott_wave)

        # if loop > 3:
        #     break

        loop += 1

    #
    assert 1 == len(ellitto_wave_set)
