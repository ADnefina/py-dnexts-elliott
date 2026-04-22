from dnextsutils import (
    DEFAULT_DNEXTS_TIMEFRAME_WINDOW_SIZE_MAP,
    DNEXTS_TIMEFRAME_SECOND_MAP,
    DNEXTS_TIMEFRAME_TEST_VALUES,
    DNEXTS_TIMEFRAME_VALUES,
    DNextsEnumTimeframe,
    get_dnexts_enum_timeframe_value,
    is_valid_dnexts_enum_timeframe,
    to_dnexts_enum_timeframe,
)


def test_dnexts_timeframe_api_exports_new_names():
    assert DNextsEnumTimeframe.one_hour in DNEXTS_TIMEFRAME_VALUES
    assert DNextsEnumTimeframe.one_hour in DNEXTS_TIMEFRAME_TEST_VALUES
    assert DNEXTS_TIMEFRAME_SECOND_MAP[DNextsEnumTimeframe.one_hour] == 3600
    assert DEFAULT_DNEXTS_TIMEFRAME_WINDOW_SIZE_MAP[DNextsEnumTimeframe.one_hour] == (100, 180)


def test_dnexts_timeframe_helpers_accept_enum_and_value():
    assert is_valid_dnexts_enum_timeframe(DNextsEnumTimeframe.one_hour)
    assert is_valid_dnexts_enum_timeframe(DNextsEnumTimeframe.one_hour.value)
    assert to_dnexts_enum_timeframe(DNextsEnumTimeframe.one_hour.value) == DNextsEnumTimeframe.one_hour
    assert get_dnexts_enum_timeframe_value(DNextsEnumTimeframe.one_hour) == DNextsEnumTimeframe.one_hour.value
