from typing import List

from entities.commons.json_encoded_object import JSONEncodedObject
from enums.enum_check_type import EnumCheckType


def test_json_encoded_object_round_trips_enum_check_type_list():
    codec = JSONEncodedObject(List[EnumCheckType])

    stored = codec.process_bind_param([EnumCheckType.rules, EnumCheckType.geometries], dialect=None)
    restored = codec.process_result_value(stored, dialect=None)

    assert stored == '["rules", "geometries"]'
    assert restored == [EnumCheckType.rules, EnumCheckType.geometries]


def test_json_encoded_object_round_trips_empty_enum_check_type_list():
    codec = JSONEncodedObject(List[EnumCheckType])

    stored = codec.process_bind_param([], dialect=None)
    restored = codec.process_result_value(stored, dialect=None)

    assert stored == "[]"
    assert restored == []
