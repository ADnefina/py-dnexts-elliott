import random
from tests.fixtures.generators.mono_wave_generator import MonoWaveGenerator
from models.elliott_wave import ElliottWave
from enums.enum_market_trend import EnumMarketTrend, is_valid_enum_market_trend
from dnextsutils import EnumTimeframe, is_valid_enum_timeframe
from enums.enum_wave_category import EnumWaveCategory, is_valid_enum_wave_category
from enums.enum_wave_result import EnumWaveResult, is_valid_enum_wave_result
from enums.enum_wave_type import EnumWaveType, is_valid_enum_wave_type
from options.wave_option_generator2 import WaveOptionGenerator2
from options.wave_option_generator3 import WaveOptionGenerator3
from options.wave_option_generator5 import WaveOptionGenerator5


def test_serialize_elliott_waves_dict():
    # 随机取一个 option
    wave_option_gen_2 = WaveOptionGenerator2(up_to=15)
    assert wave_option_gen_2.number > 0
    wave_option_2 = wave_option_gen_2.sorted_options[random.randint(0, wave_option_gen_2.number - 1)]

    wave_option_gen_3 = WaveOptionGenerator3(up_to=15)
    assert wave_option_gen_3.number > 0
    wave_option_3 = wave_option_gen_3.sorted_options[random.randint(0, wave_option_gen_3.number - 1)]

    wave_option_gen_5 = WaveOptionGenerator5(up_to=15)
    assert wave_option_gen_5.number > 0
    wave_option_5 = wave_option_gen_5.sorted_options[random.randint(0, wave_option_gen_5.number - 1)]

    wave_options = [wave_option_2, wave_option_3, wave_option_5]
    for wave_option in wave_options:
        #   随机生成几个 MonoWave
        random_mono_waves = MonoWaveGenerator.generate_valid_mono_waves(count=3, num_candles=46)

        #   生成 ElliottWave
        elliott_wave_org = ElliottWave(
            market_trend=EnumMarketTrend.UPTREND,
            wave_category=EnumWaveCategory.MOTIVE,
            wave_type=EnumWaveType.IMPULSE,
            wave_result=EnumWaveResult.FULL_SUCCESSFUL,
            wave_option=wave_option,
            timeframe=EnumTimeframe.one_week,
            wave_timestamp_start=1636329600000,
            wave_timestamp_end=1737619200000,
            subwaves=random_mono_waves,
        )

        #
        #   dict 序列化
        #
        json = elliott_wave_org.to_dict()
        assert isinstance(json, dict)

        #   反序列化
        elliott_wave_unserialized = ElliottWave.from_dict(json)
        assert elliott_wave_unserialized

        #
        __check(elliott_wave_org, elliott_wave_unserialized)

        #
        #   JSON 字符串 序列化
        #
        json = elliott_wave_org.to_json()
        assert isinstance(json, str)

        #   反序列化
        elliott_wave_unserialized = ElliottWave.from_json(json)
        assert elliott_wave_unserialized

        #
        __check(elliott_wave_org, elliott_wave_unserialized)


def __check(elliott_wave_org: ElliottWave, elliott_wave_unserialized: ElliottWave):
    #   验证所有字段
    assert is_valid_enum_market_trend(elliott_wave_org.market_trend)
    assert is_valid_enum_market_trend(elliott_wave_unserialized.market_trend)
    assert elliott_wave_org.market_trend == elliott_wave_unserialized.market_trend

    assert is_valid_enum_wave_category(elliott_wave_org.wave_category)
    assert is_valid_enum_wave_category(elliott_wave_unserialized.wave_category)
    assert elliott_wave_org.wave_category == elliott_wave_unserialized.wave_category

    assert is_valid_enum_wave_type(elliott_wave_org.wave_type)
    assert is_valid_enum_wave_type(elliott_wave_unserialized.wave_type)
    assert elliott_wave_org.wave_type == elliott_wave_unserialized.wave_type

    assert is_valid_enum_wave_result(elliott_wave_org.wave_result)
    assert is_valid_enum_wave_result(elliott_wave_unserialized.wave_result)
    assert elliott_wave_org.wave_result == elliott_wave_unserialized.wave_result

    assert elliott_wave_org.wave_option
    assert elliott_wave_org.wave_option == elliott_wave_unserialized.wave_option

    assert is_valid_enum_timeframe(elliott_wave_org.timeframe)
    assert is_valid_enum_timeframe(elliott_wave_unserialized.timeframe)
    assert elliott_wave_org.timeframe == elliott_wave_unserialized.timeframe

    assert isinstance(elliott_wave_org.wave_timestamp_start, int)
    assert isinstance(elliott_wave_unserialized.wave_timestamp_start, int)
    assert elliott_wave_org.wave_timestamp_start > 0
    assert elliott_wave_unserialized.wave_timestamp_start > 0
    assert elliott_wave_org.wave_timestamp_start == elliott_wave_unserialized.wave_timestamp_start

    assert isinstance(elliott_wave_org.wave_timestamp_end, int)
    assert isinstance(elliott_wave_unserialized.wave_timestamp_end, int)
    assert elliott_wave_org.wave_timestamp_end > 0
    assert elliott_wave_unserialized.wave_timestamp_end > 0
    assert elliott_wave_org.wave_timestamp_end == elliott_wave_unserialized.wave_timestamp_end

    assert isinstance(elliott_wave_org.subwave_count, int)
    assert isinstance(elliott_wave_unserialized.subwave_count, int)
    assert elliott_wave_org.subwave_count > 0
    assert elliott_wave_unserialized.subwave_count > 0
    assert elliott_wave_org.subwave_count == elliott_wave_unserialized.subwave_count

    assert isinstance(elliott_wave_org.subwaves, list)
    assert isinstance(elliott_wave_unserialized.subwaves, list)
    assert elliott_wave_org.subwave_count == len(elliott_wave_org.subwaves)
    assert elliott_wave_unserialized.subwave_count == len(elliott_wave_unserialized.subwaves)

    for index, wave in enumerate(elliott_wave_unserialized.subwaves):
        mono_wave_org = elliott_wave_org.subwaves[index]
        mono_wave_unserialized = elliott_wave_unserialized.subwaves[index]
        hash_mono_wave_org = hash(mono_wave_org)
        hash_mono_wave_unserialized = hash(mono_wave_unserialized)
        assert hash_mono_wave_org == hash_mono_wave_unserialized
        assert wave.label is not None
        assert mono_wave_org.label is not None
        assert mono_wave_unserialized.label is not None
        assert mono_wave_org.label == mono_wave_unserialized.label
