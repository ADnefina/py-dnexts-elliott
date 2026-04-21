from typing import Any, Dict, Tuple
import json
from dataclasses import dataclass, field
from typing import Optional, Set
from models.derivable_dataclass import DerivableDataclass
from models.elliott_wave import ElliottWave


@dataclass
class DetectResult(DerivableDataclass):

    err: Optional[str] = None
    elliott_wave_set: Optional[Set[ElliottWave]] = field(default_factory=set)

    def __post_init__(self):
        if self.elliott_wave_set is None:
            self.elliott_wave_set = set()
        else:
            new_set = set()
            for w in self.elliott_wave_set:
                if isinstance(w, ElliottWave):
                    new_set.add(w)
                elif isinstance(w, dict):
                    new_set.add(ElliottWave.from_dict(w))
                else:
                    raise TypeError(f"Unexpected type in elliott_wave_set: {type(w)}")
            self.elliott_wave_set = new_set

    #
    #   to tuple
    #
    def to_tuple(self) -> Tuple[Optional[str], Set[ElliottWave]]:
        if self.elliott_wave_set is None:
            self.elliott_wave_set = set()
        return self.err, self.elliott_wave_set

    #
    #   序列化成 dict
    #
    def to_dict(self) -> Dict[str, Any]:
        return {
            "err": self.err,
            # set 不能直接转 json，这里转成 list
            "elliott_wave_set": (
                [wave.to_dict() for wave in self.elliott_wave_set] if self.elliott_wave_set is not None else None
            ),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DetectResult":
        try:
            from models.elliott_wave import ElliottWave
        except ImportError:
            ElliottWave = None

        waves = data.get("elliott_wave_set")
        return cls(
            err=data.get("err"),
            elliott_wave_set=(set(ElliottWave.from_dict(w) for w in waves) if waves is not None else None),
        )

    ############################################################
    #   for storage
    def to_storage_dict(self) -> Dict[str, Any]:
        return {
            "err": self.err,
            "elliott_wave_set": (
                [wave.to_storage_dict() for wave in self.elliott_wave_set] if self.elliott_wave_set is not None else None
            ),
        }

    @classmethod
    def from_storage_dict(cls, data: Dict[str, Any]) -> "DetectResult":
        waves = data.get("elliott_wave_set")
        return cls(
            err=data.get("err"),
            elliott_wave_set=(set(ElliottWave.from_storage_dict(w) for w in waves) if waves is not None else None),
        )

    def to_storage_json(self) -> str:
        try:
            return json.dumps(self.to_storage_dict(), ensure_ascii=False)
        except Exception as e:
            print(f"{self.__class__.__name__}.to_storage_json error: {e}")
            return None

    @classmethod
    def from_storage_json(cls, json_str) -> "DetectResult":
        try:
            data = json.loads(json_str)
            return cls.from_storage_dict(data)
        except Exception as e:
            print(f"{cls.__name__}.from_storage_json error: {e}")
            return None

    #
    #   序列化成 JSON 字符串
    #
    def to_json(self) -> str:
        try:
            return json.dumps(self.to_dict(), ensure_ascii=False)
        except Exception as e:
            print(f"{self.__class__.__name__}.to_json error: {e}")
            return None

    #
    #   从 JSON 字符串开始反序列化为类实例
    #
    @classmethod
    def from_json(cls, json_str) -> "DetectResult":
        try:
            data = json.loads(json_str)
            return cls.from_dict(data)
        except Exception as e:
            print(f"{cls.__name__}.from_json error: {e}")
            return None

    #
    def __eq__(self, other):
        if not isinstance(other, DetectResult):
            return False
        return self.err == other.err and set(self.elliott_wave_set) == set(other.elliott_wave_set)
