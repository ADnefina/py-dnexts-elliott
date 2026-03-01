import os
import shutil
import re
import sys
from typing import Optional
import pydash as _
import inspect

from utils.convert_util import ConvertUtil

from ray._private.worker import global_worker
from ray._private.worker import SCRIPT_MODE
import ray
import multiprocessing


class SysUtil:

    @staticmethod
    def is_debugging() -> bool:
        return "debugpy" in sys.modules

    @staticmethod
    def get_env_type():
        return os.environ.get("ENV_TYPE")

    #   是否是 cli 环境
    @staticmethod
    def is_cli_env():
        return SysUtil.get_env_type() == "CLI"

    @staticmethod
    def is_ray_worker() -> bool:
        """
        判断当前进程是否是 Ray worker。
        只有 Driver(SCRIPT_MODE) 才返回 False。
        """
        try:
            if not ray.is_initialized():
                return False

            return global_worker.mode != SCRIPT_MODE
        except Exception:
            return False

    @staticmethod
    def is_main_process() -> bool:
        return multiprocessing.current_process().name == "MainProcess"

    @staticmethod
    def pascal_to_snake(name: str) -> Optional[str]:
        """
        # 示例
        print(camel_to_snake("TriangleContractingStructure"))
        # 输出：triangle_contracting_structure
        """
        if not isinstance(name, str) or _.is_empty(name.strip()):
            return None

        #   将大写字母前加下划线，并将整个字符串小写化
        s1 = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", name)
        return re.sub("([a-z0-9])([A-Z])", r"\1_\2", s1).lower()

    @staticmethod
    def current_class_name():
        """
        获取当前类名
        """
        stack = inspect.stack()
        for frame_info in stack:
            func = frame_info.function
            code = frame_info.frame.f_code
            # 跳过内部或模块层函数
            if code.co_name == func and "." in code.co_qualname:
                return code.co_qualname.split(".")[0]
        return None

    @staticmethod
    def current_method_name():
        """
        获取当前方法名
        """
        return inspect.currentframe().f_back.f_code.co_name

    @staticmethod
    def get_class_id(obj, base=62) -> str:
        return ConvertUtil.short_id(num=id(obj), base=base)

    #
    #   删除指定目录下的所有文件
    #   @param path: 要清空的目录路径
    #
    @staticmethod
    def delete_all_files(path: str):

        if not os.path.isdir(path):
            print(f"SysUtil.delete_all_files :: invalid path, not a directory: { path }")
            return

        for filename in os.listdir(path):
            filePath = os.path.join(path, filename)
            try:
                if os.path.isfile(filePath) or os.path.islink(filePath):
                    os.unlink(filePath)
                    print(f"SysUtil.delete_all_files :: delete file: { filePath }")

                elif os.path.isdir(filePath):
                    shutil.rmtree(filePath)
                    print(f"SysUtil.delete_all_files :: delete directory: { filePath }")

            except Exception as e:
                print("SysUtil.delete_all_files :: failed to delete %s, reason: %s" % (filePath, e))
