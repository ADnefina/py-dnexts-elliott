from dnextsutils.enums import (
    DNextsEnumMarketTrend,
    DNextsEnumSubwaveLabel,
    DNextsEnumTimeframe,
    DNextsEnumWaveResult,
    DNextsEnumWaveType,
    WAVE_RESULT_TRUNCATED_FIFTH_LABEL,
)
from dnextsutils.utils import DNextsDatetimeUtil
from models.job_payload import JobPayload
from structures.patterns.flat_structure import FlatStructure
from structures.patterns.sideways_double_structure import SidewaysDoubleStructure
from structures.patterns.zigzag_double_structure import ZigzagDoubleStructure
from structures.patterns.zigzag_structure import ZigzagStructure
from tests.fixtures.generators.trade_data_flat_generator import TradeDataFlatGenerator
from tests.fixtures.generators.trade_data_sideways_double_generator import TradeDataSidewaysDoubleGenerator
from tests.fixtures.generators.trade_data_zigzag_double_generator import TradeDataZigzagDoubleGenerator
from tests.fixtures.generators.trade_data_zigzag_generator import TradeDataZigzagGenerator
from tests.unit.structures.helpers import make_payload, make_wave


def payload_for(wave_type: DNextsEnumWaveType) -> JobPayload:
    payload = make_payload(wave_type=wave_type, timeframe=DNextsEnumTimeframe.one_week)
    payload.market_trend = DNextsEnumMarketTrend.DOWNTREND
    payload.timestamp_start = DNextsDatetimeUtil.iso_to_timestamp("2022-11-07 00:00:00")
    payload.timestamp_end = DNextsDatetimeUtil.iso_to_timestamp("2025-09-01 00:00:00")
    return payload


def child_wave_set(wave_type: DNextsEnumWaveType, truncated: bool):
    wave = make_wave(wave_type=wave_type)
    wave.wave_result = (
        DNextsEnumWaveResult.TRUNCATED_SUCCESSFUL if truncated else DNextsEnumWaveResult.FULL_SUCCESSFUL
    )
    wave.err = WAVE_RESULT_TRUNCATED_FIFTH_LABEL if truncated else None
    return {wave}


def first_wave(generator, job_payload: JobPayload):
    waves = generator(job_payload=job_payload)
    assert waves
    return waves[0]


def test_zigzag_structure_rejects_double_failure_on_real_generated_wave(monkeypatch):
    job_payload = payload_for(DNextsEnumWaveType.ZIGZAG)
    wave = first_wave(TradeDataZigzagGenerator.generate_valid_elliott_waves, job_payload)

    monkeypatch.setattr(
        "structures.patterns.impulse_structure.ImpulseStructure.detect_with_truncated",
        lambda self: (
            (None, child_wave_set(DNextsEnumWaveType.IMPULSE, truncated=True))
            if self.job_payload.child_label in {DNextsEnumSubwaveLabel.WAVEA, DNextsEnumSubwaveLabel.WAVEC}
            else ("unused", None)
        ),
    )
    monkeypatch.setattr(
        "structures.patterns.diagonal_leading_structure.DiagonalLeadingStructure.detect_with_truncated",
        lambda self: ("not leading", None),
    )
    monkeypatch.setattr(
        "structures.patterns.diagonal_ending_structure.DiagonalEndingStructure.detect_with_truncated",
        lambda self: ("not ending", None),
    )
    monkeypatch.setattr(
        "structures.patterns.zigzag_structure.StructureUtil.any_allowed_child_structure",
        lambda elliott_wave, job_payload, allowed_structures: (None, [DNextsEnumWaveType.FLAT]),
    )

    err, valid = ZigzagStructure(job_payload=job_payload).check_children(wave)

    assert valid is False
    assert "both Wave 5 of A and Wave 5 of C are failures" in err


def test_flat_structure_rejects_back_to_back_failures_on_real_generated_wave(monkeypatch):
    job_payload = payload_for(DNextsEnumWaveType.FLAT)
    wave = first_wave(TradeDataFlatGenerator.generate_downtrend_elliott_waves, job_payload)

    monkeypatch.setattr(
        "structures.patterns.zigzag_structure.ZigzagStructure.detect_with_truncated",
        lambda self: (
            (None, child_wave_set(DNextsEnumWaveType.ZIGZAG, truncated=True))
            if self.job_payload.child_label == DNextsEnumSubwaveLabel.WAVEA
            else ("not zigzag", None)
        ),
    )
    monkeypatch.setattr("structures.patterns.flat_structure.FlatStructure.detect_with_truncated", lambda self: ("not flat", None))
    monkeypatch.setattr("structures.patterns.zigzag_double_structure.ZigzagDoubleStructure.detect_with_truncated", lambda self: ("not zd", None))
    monkeypatch.setattr("structures.patterns.zigzag_triple_structure.ZigzagTripleStructure.detect_with_truncated", lambda self: ("not zt", None))
    monkeypatch.setattr("structures.patterns.sideways_double_structure.SidewaysDoubleStructure.detect_with_truncated", lambda self: ("not sd", None))
    monkeypatch.setattr("structures.patterns.sideways_triple_structure.SidewaysTripleStructure.detect_with_truncated", lambda self: ("not st", None))
    monkeypatch.setattr(
        "structures.patterns.impulse_structure.ImpulseStructure.detect_with_truncated",
        lambda self: (
            (None, child_wave_set(DNextsEnumWaveType.IMPULSE, truncated=True))
            if self.job_payload.child_label == DNextsEnumSubwaveLabel.WAVEC
            else ("not impulse", None)
        ),
    )
    monkeypatch.setattr(
        "structures.patterns.diagonal_ending_structure.DiagonalEndingStructure.detect_with_truncated",
        lambda self: ("not ending", None),
    )
    monkeypatch.setattr(
        "structures.patterns.flat_structure.StructureUtil.any_allowed_child_structure",
        lambda elliott_wave, job_payload, allowed_structures: (None, [DNextsEnumWaveType.FLAT]),
    )

    err, valid = FlatStructure(job_payload=job_payload).check_children(wave)

    assert valid is False
    assert "back to back failures are not allowed" in err


def test_zigzag_double_structure_rejects_truncated_wave_y_on_real_generated_wave(monkeypatch):
    job_payload = payload_for(DNextsEnumWaveType.ZIGZAG_DOUBLE)
    wave = first_wave(TradeDataZigzagDoubleGenerator.generate_valid_elliott_waves, job_payload)

    monkeypatch.setattr(
        "structures.patterns.zigzag_structure.ZigzagStructure.detect_with_truncated",
        lambda self: (
            (None, child_wave_set(DNextsEnumWaveType.ZIGZAG, truncated=(self.job_payload.child_label == DNextsEnumSubwaveLabel.WAVEY)))
            if self.job_payload.child_label in {DNextsEnumSubwaveLabel.WAVEW, DNextsEnumSubwaveLabel.WAVEY}
            else ("unused", None)
        ),
    )
    monkeypatch.setattr("structures.patterns.zigzag_double_structure.ZigzagDoubleStructure.detect_with_truncated", lambda self: ("not zd", None))
    monkeypatch.setattr("structures.patterns.zigzag_triple_structure.ZigzagTripleStructure.detect_with_truncated", lambda self: ("not zt", None))
    monkeypatch.setattr(
        "structures.patterns.zigzag_double_structure.StructureUtil.any_allowed_child_structure",
        lambda elliott_wave, job_payload, allowed_structures: (None, [DNextsEnumWaveType.FLAT]),
    )

    err, valid = ZigzagDoubleStructure(job_payload=job_payload).check_children(wave)

    assert valid is False
    assert "Wave C of Y cannot be a failure" in err


def test_sideways_double_structure_rejects_truncated_wave_w_on_real_generated_wave(monkeypatch):
    job_payload = payload_for(DNextsEnumWaveType.SIDEWAYS_DOUBLE)
    wave = first_wave(TradeDataSidewaysDoubleGenerator.generate_valid_elliott_waves, job_payload)

    monkeypatch.setattr(
        "structures.patterns.flat_structure.FlatStructure.detect_with_truncated",
        lambda self: (
            (None, child_wave_set(DNextsEnumWaveType.FLAT, truncated=(self.job_payload.child_label == DNextsEnumSubwaveLabel.WAVEW)))
            if self.job_payload.child_label in {DNextsEnumSubwaveLabel.WAVEW, DNextsEnumSubwaveLabel.WAVEY}
            else ("unused", None)
        ),
    )
    monkeypatch.setattr("structures.patterns.zigzag_structure.ZigzagStructure.detect_with_truncated", lambda self: ("not zigzag", None))
    monkeypatch.setattr("structures.patterns.zigzag_double_structure.ZigzagDoubleStructure.detect_with_truncated", lambda self: ("not zd", None))
    monkeypatch.setattr("structures.patterns.zigzag_triple_structure.ZigzagTripleStructure.detect_with_truncated", lambda self: ("not zt", None))
    monkeypatch.setattr(
        "structures.patterns.sideways_double_structure.StructureUtil.any_allowed_child_structure",
        lambda elliott_wave, job_payload, allowed_structures: (
            (None, [DNextsEnumWaveType.FLAT])
            if job_payload.child_label == DNextsEnumSubwaveLabel.WAVEX
            else (None, [DNextsEnumWaveType.TRIANGLE_CONTRACTING])
        ),
    )

    err, valid = SidewaysDoubleStructure(job_payload=job_payload).check_children(wave)

    assert valid is False
    assert "Wave C of W cannot be a failure" in err
