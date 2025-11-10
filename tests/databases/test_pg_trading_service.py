import time
from entities.tradings import Tradings
from enums.enum_market_trend import EnumMarketTrend
from enums.enum_timeframe import EnumTimeframe
from enums.enum_wave_category import EnumWaveCategory
from enums.enum_wave_type import EnumWaveType
from models.elliott_wave import ElliottWave, get_empty_elliott_wave
from models.job_payload import JobPayload
from services.data.pg_trading_service import PgTradingService

pg_trading_service = PgTradingService()
root_payload = JobPayload(
    market_trend=EnumMarketTrend.UPTREND,
    wave_category=EnumWaveCategory.MOTIVE,
    wave_type=EnumWaveType.IMPULSE,
    symbol="BTC/USDT",
    exchange="binance",
    timeframe=EnumTimeframe.one_week,
    timeframe_stop=EnumTimeframe.one_hour,
    skip=15,
    timestamp_start=1636329600000,
    timestamp_end=1737619200000,
)


def test_save_trading():
    timestamp = time.time()
    milliseconds = int(timestamp * 1000)
    payload = root_payload.derive(
        timestamp_start=milliseconds - 100,
        timestamp_end=milliseconds - 1,
    )

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    saved_id = pg_trading_service.save_trading(
        structure_name="ImpulseStructure",
        payload=payload,
        main_wave=elliott_wave,
    )
    assert saved_id > 0


def test_update_followed_subwave():

    timestamp = time.time()
    milliseconds = int(timestamp * 1000)
    payload = root_payload.derive(
        timestamp_start=milliseconds - 100,
        timestamp_end=milliseconds - 1,
    )

    elliott_wave: ElliottWave = get_empty_elliott_wave()
    saved_id = pg_trading_service.save_trading(
        structure_name="ImpulseStructure",
        payload=payload,
        main_wave=elliott_wave,
    )
    assert saved_id > 0

    sub_elliott_wave1: ElliottWave = get_empty_elliott_wave()
    err, affected = pg_trading_service.update_followed_subwave(id=saved_id, subwave=sub_elliott_wave1)
    assert err is None
    assert affected > 0

    trading: Tradings = pg_trading_service.get_by_id(id=saved_id)
    assert trading


if __name__ == "__main__":
    test_save_trading()
