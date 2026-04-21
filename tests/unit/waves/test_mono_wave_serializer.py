from tests.fixtures.generators.mono_wave_generator import MonoWaveGenerator
from waves.mono_wave import MonoWave
import numpy as np


def test_serialize_mono_waves_dict():
    # 测试生成 3 个随机 MonoWave
    random_mono_waves = MonoWaveGenerator.generate_valid_mono_waves(count=3, num_candles=15)
    for idx, wave_org in enumerate(random_mono_waves):
        #
        #   dict 序列化
        #
        json = wave_org.to_dict()
        assert isinstance(json, dict)

        wave_unserialized = MonoWave.from_dict(json)
        assert wave_unserialized

        #
        __check(wave_org, wave_unserialized)

        #
        #   JSON 字符串序列化
        #
        json = wave_org.to_json()
        assert isinstance(json, str)

        wave_unserialized = MonoWave.from_json(json)
        assert wave_unserialized

        #
        __check(wave_org, wave_unserialized)


def test_storage_dict_can_omit_and_restore_arrays():
    wave_org = MonoWaveGenerator.generate_valid_mono_waves(count=1, num_candles=15)[0]

    storage_dict = wave_org.to_storage_dict(include_arrays=False)

    for field in MonoWave.NP_ARRAY_FIELDS:
        assert field not in storage_dict

    shared_arrays = {field: getattr(wave_org, field).tolist() for field in MonoWave.NP_ARRAY_FIELDS}
    wave_unserialized = wave_org.__class__.from_storage_dict(storage_dict, shared_arrays=shared_arrays)

    __check(wave_org, wave_unserialized)


def test_storage_dict_keeps_arrays_when_requested():
    wave_org = MonoWaveGenerator.generate_valid_mono_waves(count=1, num_candles=15)[0]

    storage_dict = wave_org.to_storage_dict(include_arrays=True)

    for field in MonoWave.NP_ARRAY_FIELDS:
        assert field in storage_dict

    wave_unserialized = wave_org.__class__.from_storage_dict(storage_dict)

    __check(wave_org, wave_unserialized)


def __check(wave_org: MonoWave, wave_unserialized: MonoWave):
    assert np.array_equal(wave_org.opens_arr, wave_unserialized.opens_arr)
    assert np.array_equal(wave_org.highs_arr, wave_unserialized.highs_arr)
    assert np.array_equal(wave_org.lows_arr, wave_unserialized.lows_arr)
    assert np.array_equal(wave_org.closes_arr, wave_unserialized.closes_arr)
    assert np.array_equal(wave_org.timestamps_arr, wave_unserialized.timestamps_arr)

    assert wave_org.skip_n == wave_unserialized.skip_n
    assert wave_org.idx_start == wave_unserialized.idx_start
    assert wave_org.idx_end == wave_unserialized.idx_end
    assert wave_org.degree == wave_unserialized.degree

    assert wave_org.timestamp_start == wave_unserialized.timestamp_start
    assert wave_org.timestamp_end == wave_unserialized.timestamp_end

    assert wave_org.high == wave_unserialized.high
    assert wave_org.low == wave_unserialized.low
    assert wave_org.high_idx == wave_unserialized.high_idx
    assert wave_org.low_idx == wave_unserialized.low_idx
