from dnextsutils.enums import DNextsEnumTimeframe
from models.job_payload import JobPayload


def test_serialize_job_payload_dict():
    payload_org = JobPayload(
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_week,
        timeframe_stop=DNextsEnumTimeframe.one_hour,
        skip=15,
    )
    #   serialize
    json = payload_org.to_dict()
    assert isinstance(json, dict)

    #   unserialize
    payload_unserialized = JobPayload.from_dict(json)
    assert payload_unserialized

    #   compare
    assert payload_org == payload_unserialized


############################################################
#   JSON
############################################################


def test_serialize_job_payload_json():
    payload_org = JobPayload(
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_week,
        timeframe_stop=DNextsEnumTimeframe.one_hour,
        skip=15,
    )
    #   serialize
    json = payload_org.to_json()
    assert isinstance(json, str)

    #   unserialize
    payload_unserialized = JobPayload.from_json(json)
    assert payload_unserialized

    #   compare
    assert payload_org == payload_unserialized
