import random
import numpy as np
from tests.fixtures.generators.mono_wave_generator import MonoWaveGenerator
from models.elliott_wave import ElliottWave
from waves.mono_wave import MonoWave
from dnextsutils.enums import DNextsEnumMarketTrend, is_valid_dnexts_enum_market_trend
from dnextsutils.enums import DNextsEnumTimeframe, is_valid_dnexts_enum_timeframe
from dnextsutils.enums import DNextsEnumWaveCategory, is_valid_dnexts_enum_wave_category
from dnextsutils.enums import DNextsEnumWaveResult, is_valid_dnexts_enum_wave_result
from dnextsutils.enums import DNextsEnumWaveType, is_valid_dnexts_enum_wave_type
from options.wave_option_generator2 import WaveOptionGenerator2
from options.wave_option_generator3 import WaveOptionGenerator3
from options.wave_option_generator5 import WaveOptionGenerator5


def _build_elliott_wave(subwaves=None):
    wave_option = WaveOptionGenerator5(up_to=15).sorted_options[0]
    if subwaves is None:
        subwaves = MonoWaveGenerator.generate_valid_mono_waves(count=5, num_candles=46)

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


def _build_elliott_wave_with_shared_subwave_arrays():
    subwaves = MonoWaveGenerator.generate_valid_mono_waves(count=5, num_candles=46)
    first_wave = subwaves[0]
    for wave in subwaves[1:]:
        for field in MonoWave.NP_ARRAY_FIELDS:
            setattr(wave, field, getattr(first_wave, field))
    return _build_elliott_wave(subwaves=subwaves)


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


def test_storage_dict_compacts_shared_subwave_arrays():
    elliott_wave_org = _build_elliott_wave_with_shared_subwave_arrays()

    storage_dict = elliott_wave_org.to_storage_dict()

    assert storage_dict["storage_format"] == "elliott_wave_compact_subwaves_v1"
    assert ElliottWave.STORAGE_SUBWAVES_ARRAYS_FIELD in storage_dict
    for field in MonoWave.NP_ARRAY_FIELDS:
        assert field in storage_dict[ElliottWave.STORAGE_SUBWAVES_ARRAYS_FIELD]
    for subwave in storage_dict["subwaves"]:
        for field in MonoWave.NP_ARRAY_FIELDS:
            assert field not in subwave

    elliott_wave_unserialized = ElliottWave.from_storage_dict(storage_dict)

    __check(elliott_wave_org, elliott_wave_unserialized)
    for index, mono_wave_org in enumerate(elliott_wave_org.subwaves):
        mono_wave_unserialized = elliott_wave_unserialized.subwaves[index]
        for field in MonoWave.NP_ARRAY_FIELDS:
            assert np.array_equal(getattr(mono_wave_org, field), getattr(mono_wave_unserialized, field))
        assert mono_wave_org.gross_price_movement == mono_wave_unserialized.gross_price_movement
        assert mono_wave_org.gross_percentage_movement == mono_wave_unserialized.gross_percentage_movement


def test_storage_json_round_trips_compact_elliott_wave():
    elliott_wave_org = _build_elliott_wave_with_shared_subwave_arrays()

    storage_json = elliott_wave_org.to_storage_json()

    assert isinstance(storage_json, str)
    assert ElliottWave.STORAGE_SUBWAVES_ARRAYS_FIELD in storage_json

    elliott_wave_unserialized = ElliottWave.from_storage_json(storage_json)

    __check(elliott_wave_org, elliott_wave_unserialized)


def test_storage_dict_falls_back_when_subwave_arrays_are_not_shared():
    elliott_wave_org = _build_elliott_wave()

    storage_dict = elliott_wave_org.to_storage_dict()

    assert ElliottWave.STORAGE_SUBWAVES_ARRAYS_FIELD not in storage_dict
    assert "storage_format" not in storage_dict
    for subwave in storage_dict["subwaves"]:
        for field in MonoWave.NP_ARRAY_FIELDS:
            assert field in subwave

    elliott_wave_unserialized = ElliottWave.from_storage_dict(storage_dict)

    __check(elliott_wave_org, elliott_wave_unserialized)


def test_from_storage_dict_reads_legacy_elliott_wave_dict():
    elliott_wave_org = _build_elliott_wave()
    legacy_dict = elliott_wave_org.to_dict()

    elliott_wave_unserialized = ElliottWave.from_storage_dict(legacy_dict)

    __check(elliott_wave_org, elliott_wave_unserialized)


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
