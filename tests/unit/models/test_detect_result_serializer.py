import random
from typing import Set
import numpy as np
from tests.fixtures.generators.mono_wave_generator import MonoWaveGenerator
from models.detect_result import DetectResult
from models.elliott_wave import ElliottWave
from waves.mono_wave import MonoWave
from dnextsutils.enums import DNextsEnumMarketTrend, is_valid_dnexts_enum_market_trend
from dnextsutils.enums import DNextsEnumTimeframe, is_valid_dnexts_enum_timeframe
from dnextsutils.enums import DNextsEnumWaveCategory, is_valid_dnexts_enum_wave_category
from dnextsutils.enums import DNextsEnumWaveResult, is_valid_dnexts_enum_wave_result
from dnextsutils.enums import DNextsEnumWaveType, is_valid_dnexts_enum_wave_type
from options.wave_option_generator2 import WaveOptionGenerator2
from options.wave_option_generator5 import WaveOptionGenerator5


def _build_elliott_wave_with_shared_subwave_arrays():
    wave_option = WaveOptionGenerator5(up_to=15).sorted_options[0]
    subwaves = MonoWaveGenerator.generate_valid_mono_waves(count=5, num_candles=46)
    first_wave = subwaves[0]
    for wave in subwaves[1:]:
        for field in MonoWave.NP_ARRAY_FIELDS:
            setattr(wave, field, getattr(first_wave, field))

    return ElliottWave(
        market_trend=DNextsEnumMarketTrend.UPTREND,
        wave_category=DNextsEnumWaveCategory.MOTIVE,
        wave_type=DNextsEnumWaveType.IMPULSE,
        wave_result=DNextsEnumWaveResult.FULL_SUCCESSFUL,
        wave_option=wave_option,
        timeframe=DNextsEnumTimeframe.one_week,
        wave_timestamp_start=1636329600000,
        wave_timestamp_end=1737619200000,
        subwaves=subwaves,
    )


def test_serialize_detect_result_dict():

    # 随机取一个 option
    wave_option_gen_2 = WaveOptionGenerator2(up_to=15)
    assert wave_option_gen_2.number > 0
    wave_option_2 = wave_option_gen_2.sorted_options[random.randint(0, wave_option_gen_2.number - 1)]

    # wave_option_gen_3 = WaveOptionGenerator3(up_to=15)
    # assert wave_option_gen_3.number > 0
    # wave_option_3 = wave_option_gen_3.sorted_options[random.randint(0, wave_option_gen_3.number - 1)]

    # wave_option_gen_5 = WaveOptionGenerator5(up_to=15)
    # assert wave_option_gen_5.number > 0
    # wave_option_5 = wave_option_gen_5.sorted_options[random.randint(0, wave_option_gen_5.number - 1)]

    verified_wave_set: Set[ElliottWave] = set()
    wave_options = [
        wave_option_2,
        # wave_option_3,
        # wave_option_5,
    ]
    for wave_option in wave_options:
        #   随机生成几个 MonoWave
        random_mono_waves = MonoWaveGenerator.generate_valid_mono_waves(count=3, num_candles=46)

        #   生成 ElliottWave
        elliott_wave = ElliottWave(
            market_trend=DNextsEnumMarketTrend.UPTREND,
            wave_category=DNextsEnumWaveCategory.MOTIVE,
            wave_type=DNextsEnumWaveType.IMPULSE,
            wave_result=DNextsEnumWaveResult.FULL_SUCCESSFUL,
            wave_option=wave_option,
            timeframe=DNextsEnumTimeframe.one_week,
            wave_timestamp_start=1636329600000,
            wave_timestamp_end=1737619200000,
            subwaves=random_mono_waves,
        )
        verified_wave_set.add(elliott_wave)

    detect_result: DetectResult = DetectResult(
        err=None,
        elliott_wave_set=verified_wave_set,
    )

    #
    #   dict 序列化
    #
    json = detect_result.to_dict()
    assert isinstance(json, dict)

    #   反序列化
    detect_result_unserialized = DetectResult.from_dict(json)
    assert detect_result_unserialized
    assert detect_result.err == detect_result_unserialized.err

    #
    elliott_waves_org = list(detect_result.elliott_wave_set)
    elliott_waves_usl = list(detect_result_unserialized.elliott_wave_set)
    for index, elliott_wave in enumerate(elliott_waves_org):
        __check(elliott_wave, elliott_waves_usl[index])

    #
    #   JSON 字符串 序列化
    #
    json = detect_result.to_json()
    assert isinstance(json, str)

    #   反序列化
    detect_result_unserialized = DetectResult.from_json(json)
    assert detect_result_unserialized
    assert detect_result.err == detect_result_unserialized.err

    #
    elliott_waves_org = list(detect_result.elliott_wave_set)
    elliott_waves_usl = list(detect_result_unserialized.elliott_wave_set)
    for index, elliott_wave in enumerate(elliott_waves_org):
        __check(elliott_wave, elliott_waves_usl[index])


def test_storage_json_round_trips_detect_result_with_compact_elliott_waves():
    elliott_wave = _build_elliott_wave_with_shared_subwave_arrays()
    detect_result = DetectResult(err=None, elliott_wave_set={elliott_wave})

    storage_json = detect_result.to_storage_json()

    assert isinstance(storage_json, str)
    assert ElliottWave.STORAGE_SUBWAVES_ARRAYS_FIELD in storage_json

    detect_result_unserialized = DetectResult.from_storage_json(storage_json)

    assert detect_result_unserialized
    assert detect_result.err == detect_result_unserialized.err
    elliott_wave_unserialized = next(iter(detect_result_unserialized.elliott_wave_set))
    __check(elliott_wave, elliott_wave_unserialized)
    for index, mono_wave_org in enumerate(elliott_wave.subwaves):
        mono_wave_unserialized = elliott_wave_unserialized.subwaves[index]
        for field in MonoWave.NP_ARRAY_FIELDS:
            assert np.array_equal(getattr(mono_wave_org, field), getattr(mono_wave_unserialized, field))


def test_from_storage_dict_reads_legacy_detect_result_dict():
    elliott_wave = _build_elliott_wave_with_shared_subwave_arrays()
    detect_result = DetectResult(err=None, elliott_wave_set={elliott_wave})
    legacy_dict = detect_result.to_dict()

    detect_result_unserialized = DetectResult.from_storage_dict(legacy_dict)

    assert detect_result_unserialized
    assert detect_result.err == detect_result_unserialized.err
    elliott_wave_unserialized = next(iter(detect_result_unserialized.elliott_wave_set))
    __check(elliott_wave, elliott_wave_unserialized)


def __check(elliott_wave_org: ElliottWave, elliott_wave_unserialized: ElliottWave):
    #   验证所有字段
    assert is_valid_dnexts_enum_market_trend(elliott_wave_org.market_trend)
    assert is_valid_dnexts_enum_market_trend(elliott_wave_unserialized.market_trend)
    assert elliott_wave_org.market_trend == elliott_wave_unserialized.market_trend

    assert is_valid_dnexts_enum_wave_category(elliott_wave_org.wave_category)
    assert is_valid_dnexts_enum_wave_category(elliott_wave_unserialized.wave_category)
    assert elliott_wave_org.wave_category == elliott_wave_unserialized.wave_category

    assert is_valid_dnexts_enum_wave_type(elliott_wave_org.wave_type)
    assert is_valid_dnexts_enum_wave_type(elliott_wave_unserialized.wave_type)
    assert elliott_wave_org.wave_type == elliott_wave_unserialized.wave_type

    assert is_valid_dnexts_enum_wave_result(elliott_wave_org.wave_result)
    assert is_valid_dnexts_enum_wave_result(elliott_wave_unserialized.wave_result)
    assert elliott_wave_org.wave_result == elliott_wave_unserialized.wave_result

    assert elliott_wave_org.wave_option
    assert elliott_wave_org.wave_option == elliott_wave_unserialized.wave_option

    assert is_valid_dnexts_enum_timeframe(elliott_wave_org.timeframe)
    assert is_valid_dnexts_enum_timeframe(elliott_wave_unserialized.timeframe)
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

    for index, _ in enumerate(elliott_wave_unserialized.subwaves):
        mono_wave_org = elliott_wave_org.subwaves[index]
        mono_wave_unserialized = elliott_wave_unserialized.subwaves[index]
        hash_mono_wave_org = hash(mono_wave_org)
        hash_mono_wave_unserialized = hash(mono_wave_unserialized)
        assert hash_mono_wave_org == hash_mono_wave_unserialized
