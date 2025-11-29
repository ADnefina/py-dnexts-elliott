import os
from typing import List, Tuple
import yaml
from utils.convert_util import ConvertUtil
import pydash as _
from threading import Lock


class YmlConfigUtil:

    __cache_data = None
    __lock = Lock()
    __file_path = ".yml"

    @staticmethod
    def reload() -> None:
        """
        强制重新加载配置文件到缓存
        """
        with YmlConfigUtil.__lock:
            YmlConfigUtil.__cache_data = YmlConfigUtil.__load_file()

    @staticmethod
    def load_string(keyPath: str, defaultVal: str = None) -> str | None:
        try:
            data = YmlConfigUtil.load()
            value = YmlConfigUtil.__get_nested_value(data, keyPath, defaultVal)
            return ConvertUtil.to_string(value, defaultVal)
        except Exception:
            return defaultVal

    @staticmethod
    def load_int(keyPath: str, defaultVal: int = 0) -> int:
        try:
            data = YmlConfigUtil.load()
            value = YmlConfigUtil.__get_nested_value(data, keyPath, defaultVal)
            return ConvertUtil.to_int(value, defaultVal)
        except Exception:
            return defaultVal

    @staticmethod
    def load_float(keyPath: str, defaultVal: float = 0.0) -> int:
        try:
            data = YmlConfigUtil.load()
            value = YmlConfigUtil.__get_nested_value(data, keyPath, defaultVal)
            return ConvertUtil.to_float(value, defaultVal)
        except Exception:
            return defaultVal

    @staticmethod
    def load_bool(keyPath: str, defaultVal: bool = False) -> bool:
        try:
            data = YmlConfigUtil.load()
            value = YmlConfigUtil.__get_nested_value(data, keyPath, defaultVal)
            return ConvertUtil.to_bool(value, defaultVal)
        except Exception:
            return defaultVal

    @staticmethod
    def load_array(keyPath: str, defaultVal: any = None) -> List:
        try:
            data = YmlConfigUtil.load()
            value = YmlConfigUtil.__get_nested_value(data, keyPath, defaultVal)
            if isinstance(value, list):
                return value
            else:
                return defaultVal
        except Exception:
            return defaultVal

    @staticmethod
    def load_tuple(keyPath: str, defaultVal: any = None) -> Tuple[any, any]:
        try:
            data = YmlConfigUtil.load()
            value = YmlConfigUtil.__get_nested_value(data, keyPath, defaultVal)
            if isinstance(value, (list, tuple)) and 2 == len(value):
                return tuple(value)
            else:
                return defaultVal
        except Exception:
            return defaultVal

    @staticmethod
    def load_object(keyPath: str, defaultVal: any = None) -> any:
        try:
            data = YmlConfigUtil.load()
            return YmlConfigUtil.__get_nested_value(data, keyPath, defaultVal)
        except Exception:
            return defaultVal

    @staticmethod
    def load(force_reload: bool = False) -> any:
        """
        获取配置数据，默认使用缓存，除非 force_reload=True
        """
        #   第一次判断（加锁前）
        #   目的：如果缓存已经存在且不需要刷新，就直接返回，避免无意义地加锁（锁操作有性能开销）。
        #   例子：在 99% 的情况缓存已经加载过，没必要每次都 with lock。
        if force_reload or YmlConfigUtil.__cache_data is None:
            with YmlConfigUtil.__lock:
                #   第二次判断（加锁后）
                #   目的：防止多线程并发时出现“重复加载”的问题。
                #   情况举例：
                #   线程 A 判断缓存为空，准备加锁加载。
                #   线程 B 此时也判断缓存为空，也准备加锁。
                #   线程 A 先加锁成功并加载完毕，释放锁。
                #   线程 B 获得锁后，如果不再判断，直接加载，就会造成 重复读取文件。
                #   解决办法：加锁后再次判断，确保只有一个线程真正执行加载操作。
                if force_reload or YmlConfigUtil.__cache_data is None:
                    YmlConfigUtil.__cache_data = YmlConfigUtil.__load_file()
        return YmlConfigUtil.__cache_data

    # @staticmethod
    # def load() -> any:
    #     filePath: str = ".yml"
    #     if not os.path.exists(filePath):
    #         raise FileNotFoundError(f"YmlConfigUtil.loadYml :: .yml Config file not found: {filePath}")

    #     try:
    #         with open(filePath, "r", encoding="utf-8") as file:
    #             return yaml.safe_load(file)
    #     except Exception as e:
    #         raise RuntimeError(f"YmlConfigUtil.loadYml :: failed to load YAML config file: {filePath}, error: {e}")

    #     return None

    #
    #   @param ymlData: 字典数据
    #   @param keyPath: 键路径（支持嵌套键，如 'app.name'）
    #
    @staticmethod
    def __get_nested_value(ymlData: any, keyPath: str, default=None) -> any:
        if not isinstance(ymlData, dict):
            return default
        if not _.is_string(keyPath) or _.is_empty(keyPath):
            return ymlData

        try:
            for key in keyPath.split("."):
                if key not in ymlData:
                    return default
                ymlData = ymlData[key]
            return ymlData
        except (KeyError, TypeError):
            return default

    @staticmethod
    def __load_file() -> any:
        if not os.path.exists(YmlConfigUtil.__file_path):
            raise FileNotFoundError(f"YmlConfigUtil.loadYml :: Config file not found: {YmlConfigUtil.__file_path}")
        try:
            with open(YmlConfigUtil.__file_path, "r", encoding="utf-8") as file:
                return yaml.safe_load(file)
        except Exception as e:
            raise RuntimeError(
                f"YmlConfigUtil.loadYml :: failed to load YAML config file: {YmlConfigUtil.__file_path}, error: {e}"
            )
