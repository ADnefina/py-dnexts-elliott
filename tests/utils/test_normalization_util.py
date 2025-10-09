import numpy as np

from utils.normalization_util import NormalizationUtil


def test_normalize_timestamps():

    test_data = [
        (1755993600000, 115666.68),
        (1755907200000, 117030.00),
        (1755820800000, 117429.05),
        (1755734400000, 114821.76),
        (1755648000000, 114615.38),
        (1755561600000, 116725.69),
        (1755475200000, 117543.75),
        (1755388800000, 118575.00),
        (1755302400000, 117898.99),
        (1755216000000, 119216.82),
        (1755129600000, 124474.00),
        (1755043200000, 123667.79),
        (1754956800000, 120324.43),
        (1754870400000, 122335.16),
        (1754784000000, 119311.11),
        (1754697600000, 117944.05),
    ]

    # 拆分为两个列表
    timestamp_arr, price_arr = zip(*test_data)

    # 转换为 numpy 数组
    timestamps = np.array(timestamp_arr, dtype=np.int64)
    prices = np.array(price_arr, dtype=np.float64)

    normalized_timestamps = NormalizationUtil.normalize_timestamps_with_prices(timestamps=timestamps, prices=prices)
    assert isinstance(normalized_timestamps, np.ndarray)
    assert len(normalized_timestamps) > 0

    prev_ts = 0
    for ts in normalized_timestamps:
        assert ts > prev_ts
        prev_ts = ts
