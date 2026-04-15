import pandas as pd

from utils.price_util import PriceUtil


def test_read_tsohlcv_parses_markdown_table_and_normalizes_timestamps_to_milliseconds():
    data = """| timestamp | open | high | low | close | volume |
| -------: | ---: | ---: | --: | ----: | -----: |
| 1690000000 | 100.00 | 110.00 | 90.00 | 105.00 | 12 |
| 2023-07-23 00:00:00 | 105.00 | 115.00 | 95.00 | 110.00 | 13 |"""

    df = PriceUtil.read_tsohlcv(data)

    assert list(df.columns) == ["timestamp", "open", "high", "low", "close", "volume"]
    assert df.loc[0, "timestamp"] == 1690000000000
    assert df.loc[1, "timestamp"] == 1690070400000
    assert df["open"].dtype == float
    assert df["volume"].dtype == int


def test_dataframe_to_markdown_formats_ohlc_and_adds_missing_volume():
    df = pd.DataFrame(
        {
            "timestamp": [1690000000000],
            "open": [100],
            "high": [110.123],
            "low": [90.1],
            "close": [105.567],
        }
    )

    markdown = PriceUtil.dataframe_to_markdown(df)

    assert "| timestamp | open | high | low | close | volume |" in markdown
    assert "| 1690000000000 | 100.00 | 110.12 | 90.10 | 105.57 | 0.00 |" in markdown


def test_dataframe_to_markdown_returns_none_for_non_dataframe():
    assert PriceUtil.dataframe_to_markdown("not a dataframe") is None
