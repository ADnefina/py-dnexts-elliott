import pandas as pd
import pytest

import services.data.pg_price_service as pg_price_service_module
from dnextsutils.enums import DNextsEnumTimeframe
from dnextsutils.enums.databases import DNextsEnumFetchDirection
from services.data.pg_price_service import PgPriceService


def _install_query_spy(monkeypatch):
    calls = []

    def fake_query_with_pandas(sql, params):
        calls.append({"sql": sql, "params": params})
        return pd.DataFrame(
            {
                "timestamp": [3000, 1000, 2000],
                "open": [3.0, 1.0, 2.0],
                "high": [3.0, 1.0, 2.0],
                "low": [3.0, 1.0, 2.0],
                "close": [3.0, 1.0, 2.0],
            }
        )

    monkeypatch.setattr(pg_price_service_module, "query_with_pandas", fake_query_with_pandas)
    return calls


def test_query_dataframe_omits_limit_when_limit_is_none(monkeypatch):
    calls = _install_query_spy(monkeypatch)

    df = PgPriceService().query_dataframe(
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_hour,
        timestamp_start=1690000000000,
        timestamp_end=1690007200000,
        limit=None,
    )

    assert " LIMIT " not in calls[0]["sql"]
    assert " OFFSET " not in calls[0]["sql"]
    assert "limit" not in calls[0]["params"]
    assert "offset" not in calls[0]["params"]
    assert calls[0]["params"]["start_timestamp"] == 1690000000000
    assert calls[0]["params"]["end_timestamp"] == 1690007200000
    assert list(df["timestamp"]) == [1000, 2000, 3000]


def test_query_dataframe_adds_limit_when_offset_is_zero(monkeypatch):
    calls = _install_query_spy(monkeypatch)

    PgPriceService().query_dataframe(
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_hour,
        limit=256,
        offset=0,
    )

    assert " LIMIT %(limit)s OFFSET %(offset)s" in calls[0]["sql"]
    assert calls[0]["params"]["limit"] == 256
    assert calls[0]["params"]["offset"] == 0


def test_query_dataframe_adds_offset_without_limit_when_requested(monkeypatch):
    calls = _install_query_spy(monkeypatch)

    PgPriceService().query_dataframe(
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_hour,
        limit=None,
        offset=10,
    )

    assert " LIMIT " not in calls[0]["sql"]
    assert " OFFSET %(offset)s" in calls[0]["sql"]
    assert calls[0]["params"]["offset"] == 10


def test_query_dataframe_head_direction_orders_ascending_before_normalization(monkeypatch):
    calls = _install_query_spy(monkeypatch)

    PgPriceService().query_dataframe(
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_hour,
        limit=10,
        fetch_direction=DNextsEnumFetchDirection.HEAD,
    )

    assert "ORDER BY timestamp ASC" in calls[0]["sql"]


@pytest.mark.parametrize("limit", [0, -1, "abc"])
def test_query_dataframe_rejects_invalid_limit(monkeypatch, limit):
    calls = _install_query_spy(monkeypatch)

    with pytest.raises(ValueError, match="invalid limit"):
        PgPriceService().query_dataframe(
            pair="BTC/USDT",
            exchange="binance",
            timeframe=DNextsEnumTimeframe.one_hour,
            limit=limit,
        )

    assert calls == []


@pytest.mark.parametrize("offset", [-1, "abc"])
def test_query_dataframe_rejects_invalid_offset(monkeypatch, offset):
    calls = _install_query_spy(monkeypatch)

    with pytest.raises(ValueError, match="invalid offset"):
        PgPriceService().query_dataframe(
            pair="BTC/USDT",
            exchange="binance",
            timeframe=DNextsEnumTimeframe.one_hour,
            offset=offset,
        )

    assert calls == []


def test_query_dataframe_treats_none_offset_as_zero(monkeypatch):
    calls = _install_query_spy(monkeypatch)

    PgPriceService().query_dataframe(
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_hour,
        limit=100,
        offset=None,
    )

    assert " LIMIT %(limit)s OFFSET %(offset)s" in calls[0]["sql"]
    assert calls[0]["params"]["limit"] == 100
    assert calls[0]["params"]["offset"] == 0
