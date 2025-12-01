import json
from sqlalchemy.types import TypeDecorator, TEXT


class JSONEncodedObject(TypeDecorator):
    impl = TEXT

    def __init__(self, obj_type, decoder=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.obj_type = obj_type
        self.decoder = decoder

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return json.dumps(value.__dict__)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        data = json.loads(value)

        # 使用自定义 decoder
        if self.decoder:
            return self.decoder(data)

        return self.obj_type(**data)
