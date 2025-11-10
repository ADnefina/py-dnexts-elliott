import pytest
from enums.enum_market_trend import EnumMarketTrend
from enums.enum_timeframe import EnumTimeframe
from enums.enum_wave_category import EnumWaveCategory
from enums.enum_wave_type import EnumWaveType
from enums.tradings.enum_trading_status import EnumTradingStatus
from models.elliott_wave import ElliottWave, get_empty_elliott_wave
from models.job_payload import JobPayload
from options.wave_option import WaveOption
from services.data.pg_trading_status_service import PgTradingStatusService

pg_trading_status_service = PgTradingStatusService()
root_payload = JobPayload(
    market_trend=EnumMarketTrend.UPTREND,
    wave_category=EnumWaveCategory.MOTIVE,
    wave_type=EnumWaveType.IMPULSE,
    symbol="BTC/USDT",
    exchange="binance",
    timeframe=EnumTimeframe.one_hour,
    timeframe_stop=EnumTimeframe.fifteen_minutes,
    skip=15,
    timestamp_start=1636329600000,
    timestamp_end=1737619200000,
)


def test_get_by_status():
    pg_trading_status_service.clear_all()

    locked_status = pg_trading_status_service.get_by_status(trading_status=EnumTradingStatus.LOCKED)
    followed_status = pg_trading_status_service.get_by_status(trading_status=EnumTradingStatus.FOLLOWED)
    completed_status = pg_trading_status_service.get_by_status(trading_status=EnumTradingStatus.COMPLETED)
    assert locked_status is None
    assert followed_status is None
    assert completed_status is None


def test_lock_trading():
    pg_trading_status_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = EnumMarketTrend.UPTREND
    elliott_wave.wave_type = EnumWaveType.IMPULSE
    trading_status_id = pg_trading_status_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_status_id is not None
    assert trading_status_id > 0

    locked_trading = pg_trading_status_service.get_by_id(id=trading_status_id)
    assert locked_trading
    assert locked_trading.id == trading_status_id
    assert locked_trading.status == EnumTradingStatus.LOCKED

    locked_trading = pg_trading_status_service.get_by_status(trading_status=EnumTradingStatus.LOCKED)
    assert locked_trading
    assert locked_trading.id == trading_status_id
    assert locked_trading.status == EnumTradingStatus.LOCKED


def test_update_followed_subwave1():
    pg_trading_status_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = EnumMarketTrend.UPTREND
    elliott_wave.wave_type = EnumWaveType.IMPULSE
    trading_status_id = pg_trading_status_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_status_id is not None
    assert trading_status_id > 0

    sub_elliott_wave: ElliottWave = get_empty_elliott_wave()
    err, affected_rows = pg_trading_status_service.update_followed_subwave(id=trading_status_id, subwave=sub_elliott_wave)
    assert err is None
    assert affected_rows == 1

    current_following_step: int = pg_trading_status_service.get_current_following_step(id=trading_status_id)
    assert current_following_step is not None
    assert current_following_step == 1

    #
    locked_trading = pg_trading_status_service.get_by_id(id=trading_status_id)
    assert locked_trading
    assert locked_trading.id == trading_status_id
    assert locked_trading.status == EnumTradingStatus.FOLLOWED
    assert locked_trading.predicted_subwave1 is not None
    assert locked_trading.predicted_subwave2 is None
    assert locked_trading.predicted_subwave3 is None
    assert locked_trading.predicted_subwave4 is None
    assert locked_trading.predicted_subwave5 is None


def test_update_followed_subwave2():
    pg_trading_status_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = EnumMarketTrend.UPTREND
    elliott_wave.wave_type = EnumWaveType.IMPULSE
    trading_status_id = pg_trading_status_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_status_id is not None
    assert trading_status_id > 0

    sub_elliott_wave: ElliottWave = get_empty_elliott_wave()
    err, affected_rows = pg_trading_status_service.update_followed_subwave(id=trading_status_id, subwave=sub_elliott_wave)
    assert err is None
    assert affected_rows == 1

    err, affected_rows = pg_trading_status_service.update_followed_subwave(id=trading_status_id, subwave=sub_elliott_wave)
    assert err is None
    assert affected_rows == 1

    locked_trading = pg_trading_status_service.get_by_id(id=trading_status_id)
    assert locked_trading
    assert locked_trading.id == trading_status_id
    assert locked_trading.status == EnumTradingStatus.FOLLOWED
    assert locked_trading.predicted_subwave1 is not None
    assert locked_trading.predicted_subwave2 is not None
    assert locked_trading.predicted_subwave3 is None
    assert locked_trading.predicted_subwave4 is None
    assert locked_trading.predicted_subwave5 is None


def test_update_followed_subwave3():
    pg_trading_status_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = EnumMarketTrend.UPTREND
    elliott_wave.wave_type = EnumWaveType.IMPULSE
    trading_status_id = pg_trading_status_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_status_id is not None
    assert trading_status_id > 0

    for i in range(1, 6):
        sub_elliott_wave: ElliottWave = get_empty_elliott_wave()
        err, affected_rows = pg_trading_status_service.update_followed_subwave(id=trading_status_id, subwave=sub_elliott_wave)
        assert err is None
        assert affected_rows == 1

        current_following_step: int = pg_trading_status_service.get_current_following_step(id=trading_status_id)
        assert current_following_step is not None
        assert current_following_step == i

    locked_trading = pg_trading_status_service.get_by_id(id=trading_status_id)
    assert locked_trading
    assert locked_trading.id == trading_status_id
    assert locked_trading.status == EnumTradingStatus.FOLLOWED
    assert locked_trading.predicted_subwave1 is not None
    assert locked_trading.predicted_subwave2 is not None
    assert locked_trading.predicted_subwave3 is not None
    assert locked_trading.predicted_subwave4 is not None
    assert locked_trading.predicted_subwave5 is not None


def test_update_followed_subwave4():
    pg_trading_status_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = EnumMarketTrend.UPTREND
    elliott_wave.wave_type = EnumWaveType.IMPULSE
    trading_status_id = pg_trading_status_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_status_id is not None
    assert trading_status_id > 0

    for i in range(1, 6):
        sub_elliott_wave: ElliottWave = get_empty_elliott_wave()
        err, affected_rows = pg_trading_status_service.update_followed_subwave(id=trading_status_id, subwave=sub_elliott_wave)
        assert err is None
        assert affected_rows == 1

    sub_elliott_wave: ElliottWave = get_empty_elliott_wave()
    err, affected_rows = pg_trading_status_service.update_followed_subwave(id=trading_status_id, subwave=sub_elliott_wave)
    assert err
    assert "all subwaves have been set" in err

    locked_trading = pg_trading_status_service.get_by_id(id=trading_status_id)
    assert locked_trading
    assert locked_trading.id == trading_status_id
    assert locked_trading.status == EnumTradingStatus.FOLLOWED
    assert locked_trading.predicted_subwave1 is not None
    assert locked_trading.predicted_subwave2 is not None
    assert locked_trading.predicted_subwave3 is not None
    assert locked_trading.predicted_subwave4 is not None
    assert locked_trading.predicted_subwave5 is not None


def test_complete_trading1():

    pg_trading_status_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = EnumMarketTrend.UPTREND
    elliott_wave.wave_type = EnumWaveType.IMPULSE
    trading_status_id = pg_trading_status_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_status_id is not None
    assert trading_status_id > 0

    with pytest.raises(ValueError, match=".*unable to complete the trading, status not in FOLLOWED"):
        affected_rows = pg_trading_status_service.complete_trading(id=trading_status_id)


def test_complete_trading2():
    pg_trading_status_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = EnumMarketTrend.UPTREND
    elliott_wave.wave_type = EnumWaveType.IMPULSE
    trading_status_id = pg_trading_status_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_status_id is not None
    assert trading_status_id > 0

    locked_trading = pg_trading_status_service.get_by_id(id=trading_status_id)
    assert locked_trading
    assert locked_trading.id == trading_status_id
    assert locked_trading.status == EnumTradingStatus.LOCKED

    sub_elliott_wave: ElliottWave = get_empty_elliott_wave()
    err, affected_rows = pg_trading_status_service.update_followed_subwave(id=trading_status_id, subwave=sub_elliott_wave)
    assert err is None
    assert affected_rows == 1

    err, affected_rows = pg_trading_status_service.update_followed_subwave(id=trading_status_id, subwave=sub_elliott_wave)
    assert err is None
    assert affected_rows == 1

    locked_trading = pg_trading_status_service.get_by_id(id=trading_status_id)
    assert locked_trading
    assert locked_trading.id == trading_status_id
    assert locked_trading.status == EnumTradingStatus.FOLLOWED
    assert locked_trading.predicted_subwave1 is not None
    assert locked_trading.predicted_subwave2 is not None
    assert locked_trading.predicted_subwave3 is None
    assert locked_trading.predicted_subwave4 is None
    assert locked_trading.predicted_subwave5 is None

    affected_rows = pg_trading_status_service.complete_trading(id=trading_status_id)
    assert affected_rows is not None
    assert affected_rows > 0

    locked_trading = pg_trading_status_service.get_by_id(id=trading_status_id)
    assert locked_trading
    assert locked_trading.id == trading_status_id
    assert locked_trading.status == EnumTradingStatus.COMPLETED


if __name__ == "__main__":
    test_update_followed_subwave3()
