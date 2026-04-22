from typing import List

from entities.commons.json_encoded_object import JSONEncodedObject
from dnextsutils.enums import DNextsEnumCheckType
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveCategory
from dnextsutils.enums import DNextsEnumWaveResult
from dnextsutils.enums import DNextsEnumWaveType
from dnextsutils.enums import DNextsEnumTimeframe
from models.detect_result import DetectResult
from models.elliott_wave import ElliottWave
from options.wave_option_generator5 import WaveOptionGenerator5
from tests.fixtures.generators.mono_wave_generator import MonoWaveGenerator
from waves.mono_wave import MonoWave


def test_json_encoded_object_round_trips_enum_check_type_list():
    codec = JSONEncodedObject(List[DNextsEnumCheckType])

    stored = codec.process_bind_param([DNextsEnumCheckType.rules, DNextsEnumCheckType.geometries], dialect=None)
    restored = codec.process_result_value(stored, dialect=None)

    assert stored == '["rules", "geometries"]'
    assert restored == [DNextsEnumCheckType.rules, DNextsEnumCheckType.geometries]


def test_json_encoded_object_round_trips_empty_enum_check_type_list():
    codec = JSONEncodedObject(List[DNextsEnumCheckType])

    stored = codec.process_bind_param([], dialect=None)
    restored = codec.process_result_value(stored, dialect=None)

    assert stored == "[]"
    assert restored == []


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


def test_json_encoded_object_decodes_storage_elliott_wave():
    elliott_wave = _build_elliott_wave_with_shared_subwave_arrays()
    codec = JSONEncodedObject(ElliottWave, decoder=ElliottWave.from_storage_dict)

    stored = elliott_wave.to_storage_json()
    restored = codec.process_result_value(stored, dialect=None)

    assert restored == elliott_wave
    for index, mono_wave in enumerate(elliott_wave.subwaves):
        restored_mono_wave = restored.subwaves[index]
        for field in MonoWave.NP_ARRAY_FIELDS:
            assert getattr(restored_mono_wave, field).tolist() == getattr(mono_wave, field).tolist()


def test_json_encoded_object_decodes_legacy_elliott_wave():
    elliott_wave = _build_elliott_wave_with_shared_subwave_arrays()
    codec = JSONEncodedObject(ElliottWave, decoder=ElliottWave.from_storage_dict)

    stored = elliott_wave.to_json()
    restored = codec.process_result_value(stored, dialect=None)

    assert restored == elliott_wave


def test_json_encoded_object_decodes_storage_detect_result():
    elliott_wave = _build_elliott_wave_with_shared_subwave_arrays()
    detect_result = DetectResult(err=None, elliott_wave_set={elliott_wave})
    codec = JSONEncodedObject(DetectResult, decoder=DetectResult.from_storage_dict)

    stored = detect_result.to_storage_json()
    restored = codec.process_result_value(stored, dialect=None)

    assert restored == detect_result
