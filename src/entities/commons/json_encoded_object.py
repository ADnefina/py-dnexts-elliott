from dataclasses import asdict, fields, is_dataclass
from enum import Enum
from typing import Any, get_args, get_origin
import json

from sqlalchemy.types import TypeDecorator, TEXT


class JSONEncodedObject(TypeDecorator):
    impl = TEXT
    cache_ok = True

    def __init__(self, obj_type, decoder=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.obj_type = obj_type
        self.decoder = decoder

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return json.dumps(self._to_jsonable(value))

    def process_result_value(self, value, dialect):
        if value is None:
            return None

        data = json.loads(value)

        if self.decoder:
            return self.decoder(data)

        return self._from_jsonable(data, self.obj_type)

    def _to_jsonable(self, value: Any):
        if value is None:
            return None

        if isinstance(value, Enum):
            return value.value

        if is_dataclass(value):
            return {k: self._to_jsonable(v) for k, v in asdict(value).items()}

        if isinstance(value, list):
            return [self._to_jsonable(v) for v in value]

        if isinstance(value, dict):
            return {k: self._to_jsonable(v) for k, v in value.items()}

        return value

    def _from_jsonable(self, data: Any, target_type):
        if data is None:
            return None

        origin = get_origin(target_type)
        args = get_args(target_type)

        # 处理 list[T]
        if origin is list:
            item_type = args[0] if args else Any
            return [self._from_jsonable(item, item_type) for item in data]

        # 处理 dict[K, V]（这里主要处理 value）
        if origin is dict:
            key_type, value_type = args if len(args) == 2 else (Any, Any)
            return {k: self._from_jsonable(v, value_type) for k, v in data.items()}

        # 处理 Optional[T] / T | None
        if args and type(None) in args:
            real_types = [t for t in args if t is not type(None)]
            if len(real_types) == 1:
                return self._from_jsonable(data, real_types[0])

        # 处理 Enum
        if isinstance(target_type, type) and issubclass(target_type, Enum):
            return target_type(data)

        # 处理 dataclass
        if isinstance(target_type, type) and is_dataclass(target_type):
            field_map = {f.name: f.type for f in fields(target_type)}
            filtered = {k: self._from_jsonable(v, field_map[k]) for k, v in data.items() if k in field_map}
            return target_type(**filtered)

        # 其他基础类型直接返回
        return data
