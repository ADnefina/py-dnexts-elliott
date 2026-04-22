import numpy as np
import pytest
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumTimeframe
from dnextsutils.enums import DNextsEnumWaveCategory
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload


def test_derive():
    root_payload = JobPayload(
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_week,
        timeframe_stop=DNextsEnumTimeframe.one_hour,
        skip=15,
        timestamp_start=1636329600000,
        timestamp_end=1737619200000,
    )

    child_payload = root_payload.derive(
        timestamp_start=1636329600001,
        timestamp_end=1737619200001,
    )

    assert root_payload.timestamp_start == 1636329600000
    assert root_payload.timestamp_end == 1737619200000

    assert child_payload.timestamp_start == 1636329600001
    assert child_payload.timestamp_end == 1737619200001


def test_derive_child():
    root_payload = JobPayload(
        market_trend=DNextsEnumMarketTrend.UPTREND,
        wave_category=DNextsEnumWaveCategory.MOTIVE,
        wave_type=DNextsEnumWaveType.IMPULSE,
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_week,
        timeframe_stop=DNextsEnumTimeframe.one_hour,
        skip=15,
        timestamp_start=1636329600000,
        timestamp_end=1737619200000,
    )
    assert root_payload.validate() is None

    child_payload = root_payload.derive_child(
        child_label=1,
        timestamp_start=1636329600001,
        timestamp_end=1737619200001,
    )

    assert root_payload.timestamp_start == 1636329600000
    assert root_payload.timestamp_end == 1737619200000

    assert child_payload.timestamp_start == 1636329600001
    assert child_payload.timestamp_end == 1737619200001

    for i in [1, 2, 3, 4, 5]:
        child_payload = root_payload.derive_child(
            child_label=i,
        )
        if 0 == i % 2:
            assert child_payload.market_trend == root_payload.market_trend.opposite()

    with pytest.raises(ValueError, match=".*invalid child_wave_num, it must be one of 1, 2, 3, 4, 5"):
        child_payload = root_payload.derive_child(
            child_label=0,
        )
    with pytest.raises(ValueError, match=".*invalid child_wave_num, it must be one of 1, 2, 3, 4, 5"):
        child_payload = root_payload.derive_child(
            child_label=6,
        )

    #   ABCDE
    child_payload = root_payload.derive_child(
        child_label=DNextsEnumSubwaveLabel.WAVEA,  # 1
    )
    assert child_payload.market_trend == root_payload.market_trend

    child_payload = root_payload.derive_child(
        child_label=DNextsEnumSubwaveLabel.WAVEB,  # 2
    )
    assert child_payload.market_trend == root_payload.market_trend.opposite()

    child_payload = root_payload.derive_child(
        child_label=DNextsEnumSubwaveLabel.WAVEC,  # 3
    )
    assert child_payload.market_trend == root_payload.market_trend

    child_payload = root_payload.derive_child(
        child_label=DNextsEnumSubwaveLabel.WAVED,  # 4
    )
    assert child_payload.market_trend == root_payload.market_trend.opposite()

    child_payload = root_payload.derive_child(
        child_label=DNextsEnumSubwaveLabel.WAVEE,  # 5
    )
    assert child_payload.market_trend == root_payload.market_trend

    #   XYZ
    child_payload = root_payload.derive_child(
        child_label=DNextsEnumSubwaveLabel.WAVEW,  # 1
    )
    assert child_payload.market_trend == root_payload.market_trend

    child_payload = root_payload.derive_child(
        child_label=DNextsEnumSubwaveLabel.WAVEX,  # 2
    )
    assert child_payload.market_trend == root_payload.market_trend.opposite()

    child_payload = root_payload.derive_child(
        child_label=DNextsEnumSubwaveLabel.WAVEY,  # 3
    )
    assert child_payload.market_trend == root_payload.market_trend

    child_payload = root_payload.derive_child(
        child_label=DNextsEnumSubwaveLabel.WAVEXX,  # 4
    )
    assert child_payload.market_trend == root_payload.market_trend.opposite()

    child_payload = root_payload.derive_child(
        child_label=DNextsEnumSubwaveLabel.WAVEZ,  # 5
    )
    assert child_payload.market_trend == root_payload.market_trend


def test_is_valid_pivot_timestamps():

    #
    #   有效数据验证
    #
    # list 输入（毫秒整数）
    assert JobPayload.is_valid_pivot_timestamps([1695974401000, 1695974402000, 1695974403000])
    assert JobPayload.is_valid_pivot_timestamps([1695974401000, 1695974402000, 1695974403000, 1695974404000, 1695974405000])

    # tuple 输入（毫秒整数）
    assert JobPayload.is_valid_pivot_timestamps((1695974401000, 1695974402000, 1695974403000))
    assert JobPayload.is_valid_pivot_timestamps((1695974401000, 1695974402000, 1695974403000, 1695974404000, 1695974405000))

    # np.ndarray 输入（毫秒整数）
    assert JobPayload.is_valid_pivot_timestamps(
        np.array([1695974401000, 1695974402000, 1695974403000, 1695974404000, 1695974405000])
    )
    # datetime64[ms] 类型
    assert JobPayload.is_valid_pivot_timestamps(
        np.array(
            [
                np.datetime64("2023-09-29T00:00:01.000"),
                np.datetime64("2023-09-29T00:00:02.000"),
                np.datetime64("2023-09-29T00:00:03.000"),
            ],
            dtype="datetime64[ms]",
        )
    )

    #
    #   错误数据验证
    #
    # 非 ndarray / list / tuple
    assert not JobPayload.is_valid_pivot_timestamps(12345)
    assert not JobPayload.is_valid_pivot_timestamps("1695974400000")
    # 空数组
    assert not JobPayload.is_valid_pivot_timestamps([])
    assert not JobPayload.is_valid_pivot_timestamps(np.array([]))

    # 长度不为 3 或 5
    assert not JobPayload.is_valid_pivot_timestamps([1695974401000, 1695974402000])
    assert not JobPayload.is_valid_pivot_timestamps([1695974401000, 1695974402000, 1695974403000, 1695974404000])
    assert not JobPayload.is_valid_pivot_timestamps(np.array([1695974400000] * 7))

    # 时间戳过小（非毫秒级）
    assert not JobPayload.is_valid_pivot_timestamps([1695974401, 1695974402, 1695974403])
    assert not JobPayload.is_valid_pivot_timestamps(np.array([1, 2, 3, 4]))

    # dtype 错误
    assert not JobPayload.is_valid_pivot_timestamps(np.array([1695974401000.0, 1695974402000.0, 1695974403000.0]))
    assert not JobPayload.is_valid_pivot_timestamps(np.array(["1695974401000", "1695974402000", "1695974403000"]))

    # datetime64 精度错误
    assert not JobPayload.is_valid_pivot_timestamps(
        np.array(
            [
                np.datetime64("2023-09-29T00:00:01"),
                np.datetime64("2023-09-29T00:00:02"),
                np.datetime64("2023-09-29T00:00:03"),
            ],
            dtype="datetime64[s]",
        )
    )


def test_pivot_timestamps():

    root_payload = JobPayload(
        market_trend=DNextsEnumMarketTrend.UPTREND,
        wave_category=DNextsEnumWaveCategory.CORRECTIVE,
        wave_type=DNextsEnumWaveType.ZIGZAG,
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_week,
        timeframe_stop=DNextsEnumTimeframe.one_hour,
        skip=15,
        timestamp_start=1636329600000,
        timestamp_end=1737619200000,
    )

    #   case 1
    pivot_timestamps = root_payload.get_pivot_timestamps()  #   if not specified, timeframe is set to self.timeframe
    assert pivot_timestamps is None

    pivot_timestamps = root_payload.get_pivot_timestamps(timeframe=DNextsEnumTimeframe.one_week)
    assert pivot_timestamps is None

    #   case 2
    one_week_list = [1714348800000, 1714348800001, 1714348800002]
    root_payload = root_payload.derive(
        pivot_timestamp_dict={
            DNextsEnumTimeframe.one_week: one_week_list,
        }
    )
    pivot_timestamps = root_payload.get_pivot_timestamps()  #   if not specified, timeframe is set to self.timeframe
    assert pivot_timestamps == one_week_list

    pivot_timestamps = root_payload.get_pivot_timestamps(timeframe=DNextsEnumTimeframe.one_week)
    assert pivot_timestamps == one_week_list
