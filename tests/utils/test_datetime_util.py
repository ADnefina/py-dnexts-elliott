from utils.datetime_util import DatetimeUtil
from utils.timeframe_util import TimeframeUtil


def test_format_timestamp():
    assert "2024-08-05 08:00:00" == DatetimeUtil.format_timestamp(1722816000000)


def test_is_valid_timeframe():
    assert TimeframeUtil.is_valid_timeframe("1s")
    assert TimeframeUtil.is_valid_timeframe("1m")
    assert TimeframeUtil.is_valid_timeframe("1h")
    assert TimeframeUtil.is_valid_timeframe("1H")
    assert TimeframeUtil.is_valid_timeframe("1d")
    assert TimeframeUtil.is_valid_timeframe("1D")
    assert TimeframeUtil.is_valid_timeframe("1W")
    assert TimeframeUtil.is_valid_timeframe("1w")
    assert TimeframeUtil.is_valid_timeframe("1M")
    assert TimeframeUtil.is_valid_timeframe("1n")
    assert not TimeframeUtil.is_valid_timeframe("1x")
    assert not TimeframeUtil.is_valid_timeframe("")
    assert not TimeframeUtil.is_valid_timeframe(None)


def test_get_timeframe_descendants():
    assert ["1m", "5m", "15m", "30m", "1h", "4h", "1d", "1w", "1n", "1y"] == TimeframeUtil.get_timeframe_descendants()


def test_is_min_timeframe():
    right = TimeframeUtil.get_timeframe_descendants()[0]
    assert TimeframeUtil.is_min_timeframe(right)
    assert not TimeframeUtil.is_min_timeframe("30m")
    assert not TimeframeUtil.is_min_timeframe("")
    assert not TimeframeUtil.is_min_timeframe(None)
    assert not TimeframeUtil.is_min_timeframe(1)


def test_is_supported_timeframe():
    for timeframe in TimeframeUtil.get_timeframe_descendants():
        assert TimeframeUtil.is_supported_timeframe(timeframe)


def test_get_parent_timeframe():
    #   [ "1m", "5m", "15m", "30m", "1h", "4h", "1d", "1w", "1n", "1y"]
    timeframe_values = TimeframeUtil.get_timeframe_descendants()
    assert timeframe_values[1] == TimeframeUtil.get_parent_timeframe(timeframe_values[0])
    assert timeframe_values[2] == TimeframeUtil.get_parent_timeframe(timeframe_values[1])
    assert timeframe_values[3] == TimeframeUtil.get_parent_timeframe(timeframe_values[2])
    assert timeframe_values[4] == TimeframeUtil.get_parent_timeframe(timeframe_values[3])
    assert timeframe_values[5] == TimeframeUtil.get_parent_timeframe(timeframe_values[4])
    assert timeframe_values[6] == TimeframeUtil.get_parent_timeframe(timeframe_values[5])

    assert TimeframeUtil.get_parent_timeframe(timeframe_values[len(timeframe_values) - 1]) is None
    assert TimeframeUtil.get_parent_timeframe("") is None
    assert TimeframeUtil.get_parent_timeframe("1x") is None


def test_get_child_timeframe():
    #   [ "1m", "5m", "15m", "30m", "1h", "4h", "1d", "1w", "1n", "1y"]
    timeframe_values = TimeframeUtil.get_timeframe_descendants()
    assert timeframe_values[0] == TimeframeUtil.get_child_timeframe(timeframe_values[1])
    assert timeframe_values[1] == TimeframeUtil.get_child_timeframe(timeframe_values[2])
    assert timeframe_values[2] == TimeframeUtil.get_child_timeframe(timeframe_values[3])
    assert timeframe_values[3] == TimeframeUtil.get_child_timeframe(timeframe_values[4])
    assert timeframe_values[4] == TimeframeUtil.get_child_timeframe(timeframe_values[5])

    assert TimeframeUtil.get_child_timeframe(timeframe_values[0]) is None
    assert TimeframeUtil.get_child_timeframe("") is None
    assert TimeframeUtil.get_child_timeframe("x") is None


def test_is_valid_time_unit():
    time_units = TimeframeUtil.get_time_units()
    assert isinstance(time_units, dict) and time_units and time_units.keys() and len(time_units.keys()) > 0
    for unit in time_units.keys():
        assert TimeframeUtil.is_valid_time_unit(unit)

    assert not TimeframeUtil.is_valid_time_unit("")
    assert not TimeframeUtil.is_valid_time_unit("x")
    assert not TimeframeUtil.is_valid_time_unit(None)


def test_parse_timeframe():
    assert (1, "h") == TimeframeUtil.parse_timeframe("1h")
    assert (1, "w") == TimeframeUtil.parse_timeframe("1w")
    assert (1, "W") == TimeframeUtil.parse_timeframe("1W")
    assert (1, "d") == TimeframeUtil.parse_timeframe("1d")
    assert (3, "d") == TimeframeUtil.parse_timeframe("3d")

    assert (None, None) == TimeframeUtil.parse_timeframe("")
    assert (None, None) == TimeframeUtil.parse_timeframe("3x")
    assert (None, None) == TimeframeUtil.parse_timeframe(None)


def test_string_time2milliseconds():
    assert 60000 == TimeframeUtil.timeframe2milliseconds("1m")
    assert 300000 == TimeframeUtil.timeframe2milliseconds("5m")
    assert 3600000 == TimeframeUtil.timeframe2milliseconds("1h")
    assert 86400000 == TimeframeUtil.timeframe2milliseconds("1d")
    assert 604800000 == TimeframeUtil.timeframe2milliseconds("1w")
    assert 2592000000 == TimeframeUtil.timeframe2milliseconds("1n")
    assert TimeframeUtil.timeframe2milliseconds("1x") is None
    assert TimeframeUtil.timeframe2milliseconds("") is None
    assert TimeframeUtil.timeframe2milliseconds(None) is None


def test_align_timestamp():
    assert 1722816120000 == TimeframeUtil.align_timestamp(1722816123456, "1m")
    assert 1722816000000 == TimeframeUtil.align_timestamp(1722816123456, "5m")
    assert 1722816000000 == TimeframeUtil.align_timestamp(1722816123456, "1h")
