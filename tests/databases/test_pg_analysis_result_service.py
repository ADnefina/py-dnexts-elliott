import time
from enums.enum_market_trend import EnumMarketTrend
from enums.enum_wave_category import EnumWaveCategory
from enums.enum_wave_type import EnumWaveType
from models.detect_result import DetectResult
from enums.enum_timeframe import EnumTimeframe
from models.job_payload import JobPayload
from services.data.pg_analysis_result_service import PgAnalysisResultService

worker_tag = "work001"
detect_result_service = PgAnalysisResultService()
root_payload = JobPayload(
    market_trend=EnumMarketTrend.UPTREND,
    wave_category=EnumWaveCategory.MOTIVE,
    wave_type=EnumWaveType.IMPULSE,
    symbol="BTC/USDT",
    exchange="binance",
    timeframe=EnumTimeframe.ONE_WEEK,
    timeframe_stop=EnumTimeframe.ONE_HOUR,
    skip=15,
    timestamp_start=1636329600000,
    timestamp_end=1737619200000,
)


def test_add_get_result():

    result = DetectResult(err=None, elliott_wave_set=set())
    detect_id = detect_result_service.save_item(structure_name="ImpulseStructure", payload=root_payload)
    assert isinstance(detect_id, int) and detect_id > 0

    cache_info = detect_result_service.get_result(structure_name="ImpulseStructure", payload=root_payload)
    assert cache_info
    assert isinstance(cache_info, DetectResult)
    assert cache_info == result
    assert cache_info.err is None or isinstance(cache_info.err, str)
    assert cache_info.elliott_wave_set is None or isinstance(cache_info.elliott_wave_set, set)


def test_update_result():

    result = DetectResult(err=None, elliott_wave_set=set())
    detect_id = detect_result_service.save_item(structure_name="ImpulseStructure", payload=root_payload, result=result)
    assert isinstance(detect_id, int) and detect_id > 0

    updated = detect_result_service.update_result(id=detect_id, result=result)
    assert updated

    #   添加子节点
    child_result = result.derive(err="this is the child item")
    child_payload = root_payload.derive(timeframe=EnumTimeframe.ONE_DAY)
    child_detect_id = detect_result_service.add_subitem(
        structure_name="TriangleContractingStructure",
        payload=child_payload,
        parent_id=detect_id,
        result=child_result,
    )
    assert isinstance(child_detect_id, int) and child_detect_id > 0

    updated = detect_result_service.update_result(id=child_detect_id, result=child_result)
    assert updated

    #   获取父节点
    result_info = detect_result_service.get_result(structure_name="ImpulseStructure", payload=root_payload)
    assert result_info
    assert result_info == result
    assert result_info.err is None or isinstance(result_info.err, str)
    assert result_info.elliott_wave_set is None or isinstance(result_info.elliott_wave_set, set)

    info = detect_result_service.get_by_id(detect_id)
    assert info
    assert isinstance(info.id, int) and info.id > 0
    assert info.id == detect_id
    assert info.timeframe == EnumTimeframe.ONE_WEEK
    assert info.structure_name == "ImpulseStructure"

    child_info = detect_result_service.get_by_id(id=child_detect_id)
    assert child_info
    assert isinstance(child_info.id, int) and child_info.id > 0
    assert child_info.id == child_detect_id
    assert child_info.timeframe == EnumTimeframe.ONE_DAY
    assert child_info.structure_name == "TriangleContractingStructure"
    assert child_info.result.err == child_result.err

    #   更新 error
    timestamp = str(int(time.time()))  # 秒级时间戳
    error = f"no error, { timestamp }"
    updated = detect_result_service.update_error(id=child_detect_id, error=error)
    assert updated
    child_info = detect_result_service.get_by_id(id=child_detect_id)
    assert child_info
    assert child_info.error == error
