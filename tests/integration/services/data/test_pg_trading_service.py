import time
import pytest
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumTimeframe
from dnextsutils.enums import DNextsEnumWaveCategory
from dnextsutils.enums import DNextsEnumWaveType
from enums.tradings.enum_trading_status import EnumTradingStatus
from models.elliott_wave import ElliottWave, get_empty_elliott_wave
from models.job_payload import JobPayload
from options.wave_option import WaveOption
from services.data.pg_trading_service import PgTradingService

pg_trading_service = PgTradingService()
root_payload = JobPayload(
    market_trend=DNextsEnumMarketTrend.UPTREND,
    wave_category=DNextsEnumWaveCategory.MOTIVE,
    wave_type=DNextsEnumWaveType.IMPULSE,
    pair="BTC/USDT",
    exchange="binance",
    timeframe=DNextsEnumTimeframe.one_hour,
    timeframe_stop=DNextsEnumTimeframe.fifteen_minutes,
    skip=15,
    timestamp_start=1636329600000,
    timestamp_end=1737619200000,
)


def test_get_by_status():
    pg_trading_service.clear_all()

    locked_status = pg_trading_service.get_by_status(status=EnumTradingStatus.LOCKED)
    followed_status = pg_trading_service.get_by_status(status=EnumTradingStatus.FOLLOWED)
    completed_status = pg_trading_service.get_by_status(status=EnumTradingStatus.COMPLETED)
    assert locked_status is None
    assert followed_status is None
    assert completed_status is None


def test_get_all_by_status():

    pg_trading_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = DNextsEnumMarketTrend.UPTREND
    elliott_wave.wave_type = DNextsEnumWaveType.IMPULSE

    #   状态变为 EnumTradingStatus.LOCKED
    trading_id = pg_trading_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_id is not None
    assert trading_id > 0

    locked_tradings = pg_trading_service.get_all_by_status(status=EnumTradingStatus.LOCKED)
    assert locked_tradings
    assert len(locked_tradings) > 0
    for trading in locked_tradings:
        assert trading.id == trading_id
        assert trading.status == EnumTradingStatus.LOCKED

    #   状态变为 EnumTradingStatus.FOLLOWED
    sub_elliott_wave: ElliottWave = get_empty_elliott_wave()
    err, affected_rows = pg_trading_service.update_followed_subwave(id=trading_id, subwave=sub_elliott_wave)
    assert err is None
    assert affected_rows == 1

    #   再次测试 LOCKED 是否存在
    locked_tradings = pg_trading_service.get_all_by_status(status=[EnumTradingStatus.LOCKED])
    assert locked_tradings is None

    #   status=EnumTradingStatus.FOLLOWED 测试
    locked_tradings = pg_trading_service.get_all_by_status(status=EnumTradingStatus.FOLLOWED)
    assert locked_tradings
    assert len(locked_tradings) > 0
    for trading in locked_tradings:
        assert trading.id == trading_id
        assert trading.status == EnumTradingStatus.FOLLOWED

    #   status=[EnumTradingStatus.FOLLOWED] 测试
    locked_tradings = pg_trading_service.get_all_by_status(status=[EnumTradingStatus.FOLLOWED])
    assert locked_tradings
    assert len(locked_tradings) > 0
    for trading in locked_tradings:
        assert trading.id == trading_id
        assert trading.status == EnumTradingStatus.FOLLOWED

    #   status=[EnumTradingStatus.LOCKED, EnumTradingStatus.FOLLOWED] 测试
    locked_tradings = pg_trading_service.get_all_by_status(status=[EnumTradingStatus.LOCKED, EnumTradingStatus.FOLLOWED])
    assert locked_tradings
    assert len(locked_tradings) > 0
    for trading in locked_tradings:
        assert trading.id == trading_id
        assert trading.status == EnumTradingStatus.FOLLOWED


def test_lock_trading():
    pg_trading_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = DNextsEnumMarketTrend.UPTREND
    elliott_wave.wave_type = DNextsEnumWaveType.IMPULSE
    trading_id = pg_trading_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_id is not None
    assert trading_id > 0

    locked_trading = pg_trading_service.get_by_id(id=trading_id)
    assert locked_trading
    assert locked_trading.id == trading_id
    assert locked_trading.status == EnumTradingStatus.LOCKED

    locked_trading = pg_trading_service.get_by_status(status=EnumTradingStatus.LOCKED)
    assert locked_trading
    assert locked_trading.id == trading_id
    assert locked_trading.status == EnumTradingStatus.LOCKED


def test_update_followed_subwave1():
    pg_trading_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = DNextsEnumMarketTrend.UPTREND
    elliott_wave.wave_type = DNextsEnumWaveType.IMPULSE
    trading_id = pg_trading_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_id is not None
    assert trading_id > 0

    sub_elliott_wave: ElliottWave = get_empty_elliott_wave()
    err, affected_rows = pg_trading_service.update_followed_subwave(id=trading_id, subwave=sub_elliott_wave)
    assert err is None
    assert affected_rows == 1

    current_following_step: int = pg_trading_service.get_current_following_step(id=trading_id)
    assert current_following_step is not None
    assert current_following_step == 1

    #
    locked_trading = pg_trading_service.get_by_id(id=trading_id)
    assert locked_trading
    assert locked_trading.id == trading_id
    assert locked_trading.status == EnumTradingStatus.FOLLOWED
    assert locked_trading.predicted_subwave1 is not None
    assert locked_trading.predicted_subwave2 is None
    assert locked_trading.predicted_subwave3 is None
    assert locked_trading.predicted_subwave4 is None
    assert locked_trading.predicted_subwave5 is None


def test_update_followed_subwave2():
    pg_trading_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = DNextsEnumMarketTrend.UPTREND
    elliott_wave.wave_type = DNextsEnumWaveType.IMPULSE
    trading_id = pg_trading_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_id is not None
    assert trading_id > 0

    sub_elliott_wave: ElliottWave = get_empty_elliott_wave()
    err, affected_rows = pg_trading_service.update_followed_subwave(id=trading_id, subwave=sub_elliott_wave)
    assert err is None
    assert affected_rows == 1

    err, affected_rows = pg_trading_service.update_followed_subwave(id=trading_id, subwave=sub_elliott_wave)
    assert err is None
    assert affected_rows == 1

    locked_trading = pg_trading_service.get_by_id(id=trading_id)
    assert locked_trading
    assert locked_trading.id == trading_id
    assert locked_trading.status == EnumTradingStatus.FOLLOWED
    assert locked_trading.predicted_subwave1 is not None
    assert locked_trading.predicted_subwave2 is not None
    assert locked_trading.predicted_subwave3 is None
    assert locked_trading.predicted_subwave4 is None
    assert locked_trading.predicted_subwave5 is None


def test_update_followed_subwave3():
    pg_trading_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = DNextsEnumMarketTrend.UPTREND
    elliott_wave.wave_type = DNextsEnumWaveType.IMPULSE
    trading_id = pg_trading_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_id is not None
    assert trading_id > 0

    for i in range(1, 6):
        sub_elliott_wave: ElliottWave = get_empty_elliott_wave()
        err, affected_rows = pg_trading_service.update_followed_subwave(id=trading_id, subwave=sub_elliott_wave)
        assert err is None
        assert affected_rows == 1

        current_following_step: int = pg_trading_service.get_current_following_step(id=trading_id)
        assert current_following_step is not None
        assert current_following_step == i

    locked_trading = pg_trading_service.get_by_id(id=trading_id)
    assert locked_trading
    assert locked_trading.id == trading_id
    assert locked_trading.status == EnumTradingStatus.FOLLOWED
    assert locked_trading.predicted_subwave1 is not None
    assert locked_trading.predicted_subwave2 is not None
    assert locked_trading.predicted_subwave3 is not None
    assert locked_trading.predicted_subwave4 is not None
    assert locked_trading.predicted_subwave5 is not None


def test_update_followed_subwave4():
    pg_trading_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = DNextsEnumMarketTrend.UPTREND
    elliott_wave.wave_type = DNextsEnumWaveType.IMPULSE
    trading_id = pg_trading_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_id is not None
    assert trading_id > 0

    for i in range(1, 6):
        sub_elliott_wave: ElliottWave = get_empty_elliott_wave()
        err, affected_rows = pg_trading_service.update_followed_subwave(id=trading_id, subwave=sub_elliott_wave)
        assert err is None
        assert affected_rows == 1

    sub_elliott_wave: ElliottWave = get_empty_elliott_wave()
    err, affected_rows = pg_trading_service.update_followed_subwave(id=trading_id, subwave=sub_elliott_wave)
    assert err
    assert "all subwaves have been set" in err

    locked_trading = pg_trading_service.get_by_id(id=trading_id)
    assert locked_trading
    assert locked_trading.id == trading_id
    assert locked_trading.status == EnumTradingStatus.FOLLOWED
    assert locked_trading.predicted_subwave1 is not None
    assert locked_trading.predicted_subwave2 is not None
    assert locked_trading.predicted_subwave3 is not None
    assert locked_trading.predicted_subwave4 is not None
    assert locked_trading.predicted_subwave5 is not None


def test_update_followed_subwave5():
    pg_trading_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = DNextsEnumMarketTrend.UPTREND
    elliott_wave.wave_type = DNextsEnumWaveType.IMPULSE
    trading_id = pg_trading_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_id is not None
    assert trading_id > 0

    sub_elliott_wave: ElliottWave = get_empty_elliott_wave()
    err, affected_rows = pg_trading_service.update_followed_subwave(id=trading_id, subwave=sub_elliott_wave)
    assert err is None
    assert affected_rows == 1

    #   指定只更新 1 浪
    sub_elliott_wave: ElliottWave = get_empty_elliott_wave()
    err, affected_rows = pg_trading_service.update_followed_subwave(
        id=trading_id, subwave=sub_elliott_wave, predicted_subwave_no=1
    )
    assert err is None
    assert affected_rows == 1

    locked_trading = pg_trading_service.get_by_id(id=trading_id)
    assert locked_trading
    assert locked_trading.id == trading_id
    assert locked_trading.status == EnumTradingStatus.FOLLOWED
    assert locked_trading.predicted_subwave1 is not None
    assert locked_trading.predicted_subwave2 is None
    assert locked_trading.predicted_subwave3 is None
    assert locked_trading.predicted_subwave4 is None
    assert locked_trading.predicted_subwave5 is None


def test_complete_trading1():

    pg_trading_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = DNextsEnumMarketTrend.UPTREND
    elliott_wave.wave_type = DNextsEnumWaveType.IMPULSE
    trading_id = pg_trading_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_id is not None
    assert trading_id > 0

    with pytest.raises(ValueError, match=".*unable to complete the trading, status not in FOLLOWED"):
        _affected_rows = pg_trading_service.complete_trading(id=trading_id)


def test_complete_trading2():
    pg_trading_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = DNextsEnumMarketTrend.UPTREND
    elliott_wave.wave_type = DNextsEnumWaveType.IMPULSE
    trading_id = pg_trading_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_id is not None
    assert trading_id > 0

    locked_trading = pg_trading_service.get_by_id(id=trading_id)
    assert locked_trading
    assert locked_trading.id == trading_id
    assert locked_trading.status == EnumTradingStatus.LOCKED

    sub_elliott_wave: ElliottWave = get_empty_elliott_wave()
    err, affected_rows = pg_trading_service.update_followed_subwave(id=trading_id, subwave=sub_elliott_wave)
    assert err is None
    assert affected_rows == 1

    err, affected_rows = pg_trading_service.update_followed_subwave(id=trading_id, subwave=sub_elliott_wave)
    assert err is None
    assert affected_rows == 1

    locked_trading = pg_trading_service.get_by_id(id=trading_id)
    assert locked_trading
    assert locked_trading.id == trading_id
    assert locked_trading.status == EnumTradingStatus.FOLLOWED
    assert locked_trading.predicted_subwave1 is not None
    assert locked_trading.predicted_subwave2 is not None
    assert locked_trading.predicted_subwave3 is None
    assert locked_trading.predicted_subwave4 is None
    assert locked_trading.predicted_subwave5 is None

    affected_rows = pg_trading_service.complete_trading(id=trading_id)
    assert affected_rows is not None
    assert affected_rows > 0

    locked_trading = pg_trading_service.get_by_id(id=trading_id)
    assert locked_trading
    assert locked_trading.id == trading_id
    assert locked_trading.status == EnumTradingStatus.COMPLETED


def test_update_exchange_order_id():
    pg_trading_service.clear_all()

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    elliott_wave.wave_option = WaveOption(1, 0, None, None, None)
    elliott_wave.market_trend = DNextsEnumMarketTrend.UPTREND
    elliott_wave.wave_type = DNextsEnumWaveType.IMPULSE
    trading_id = pg_trading_service.lock_trading(
        payload=root_payload,
        elliott_wave=elliott_wave,
        error=None,
    )
    assert trading_id is not None
    assert trading_id > 0

    locked_trading = pg_trading_service.get_by_id(id=trading_id)
    assert locked_trading
    assert locked_trading.id == trading_id
    assert locked_trading.status == EnumTradingStatus.LOCKED

    exchange_main_order_id = str(int(time.time()))
    affected_rows = pg_trading_service.update_exchange_order_id(
        id=trading_id,
        id_type="main",
        order_id=exchange_main_order_id,
    )
    assert affected_rows
    assert affected_rows > 0

    exchange_take_profit_order_id = str(int(time.time()) + 1)
    affected_rows = pg_trading_service.update_exchange_order_id(
        id=trading_id,
        id_type="take_profit",
        order_id=exchange_take_profit_order_id,
    )
    assert affected_rows
    assert affected_rows > 0

    exchange_stop_loss_order_id = str(int(time.time()) + 2)
    affected_rows = pg_trading_service.update_exchange_order_id(
        id=trading_id,
        id_type="stop_loss",
        order_id=exchange_stop_loss_order_id,
    )
    assert affected_rows
    assert affected_rows > 0

    locked_trading = pg_trading_service.get_by_id(id=trading_id)
    assert locked_trading
    assert locked_trading.id == trading_id
    assert locked_trading.exchange_main_order_id == exchange_main_order_id
    assert locked_trading.exchange_take_profit_order_id == exchange_take_profit_order_id
    assert locked_trading.exchange_stop_loss_order_id == exchange_stop_loss_order_id


if __name__ == "__main__":
    test_update_followed_subwave3()
