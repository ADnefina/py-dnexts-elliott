import json
from sqlalchemy.types import TypeDecorator, TEXT


class JSONEncodedObject(TypeDecorator):
    impl = TEXT

    def __init__(self, obj_type, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.obj_type = obj_type

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return json.dumps(value.__dict__)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        data = json.loads(value)
        return self.obj_type(**data)
