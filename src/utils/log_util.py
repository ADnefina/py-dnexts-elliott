import logging
import multiprocessing
import os
import re
import sys
import atexit

from logging.handlers import QueueHandler, QueueListener
from utils.log_daily_file_handler import LogDailyFileHandler
from utils.sys_util import SysUtil
from utils.yml_config_util import YmlConfigUtil

#
# multiprocessing.set_start_method("spawn", force=True)

# 降低 Kaleido/Choreographer 日志等级
logging.getLogger("kaleido").setLevel(logging.ERROR)
logging.getLogger("choreographer").setLevel(logging.ERROR)
logging.getLogger("browser_proc").setLevel(logging.ERROR)


class MillisecondFormatter(logging.Formatter):
    def formatTime(self, record, datefmt=None):
        from datetime import datetime

        dt = datetime.fromtimestamp(record.created)
        if datefmt:
            s = dt.strftime(datefmt)
            # 如果 datefmt 包含 %f，则替换为 3 位毫秒
            if "%f" in datefmt:
                # record.msecs 是 0~999 浮点数，保留 3 位
                # s = s.replace("%f", f"{int(record.msecs):03d}")
                s = self.trim_microseconds(s)
            return s
        else:
            return dt.strftime("%Y-%m-%d %H:%M:%S") + f".{int(record.msecs):03d}"

    def trim_microseconds(self, timestamp_str: str) -> str:
        """
        如果字符串最后 7 位是 . + 6 位数字，则保留前 3 位数字，替换为 .XXX
        否则返回原字符串
        """
        # 正则匹配末尾 .6位数字
        match = re.search(r"\.(\d{6})$", timestamp_str)
        if match:
            ms3 = match.group(1)[:3]  # 取前三位
            return timestamp_str[:-6] + ms3
        return timestamp_str


class SafeQueueHandler(QueueHandler):
    """
    安全队列Handler：队列满时丢弃日志，避免 queue.Full 异常
    """

    def enqueue(self, record):
        try:
            # 非阻塞
            self.queue.put_nowait(record)
        except Exception:
            # 队列满时丢弃，不抛错
            pass


class LogUtil:
    """
    日志工具类：使用标准库 logging + QueueHandler + QueueListener
    支持多进程安全写日志
    """

    logger = logging.getLogger("multiprocess")
    logger.propagate = False

    _is_configured = False

    _queue = None
    _listener = None

    _log_dir = "logs"
    _log_level = "DEBUG"
    _log_console = False

    TRACE_LEVEL_NUM = 5
    SUCCESS_LEVEL_NUM = 25

    # ----------------------
    # 初始化
    # ----------------------
    @staticmethod
    def _configure():

        if LogUtil._is_configured:
            return

        # 自定义级别
        logging.addLevelName(LogUtil.TRACE_LEVEL_NUM, "TRACE")
        logging.addLevelName(LogUtil.SUCCESS_LEVEL_NUM, "SUCCESS")

        # 读取配置
        LogUtil._log_dir = YmlConfigUtil.load_string("log.dir", "logs")
        LogUtil._log_level = YmlConfigUtil.load_string("log.level", "DEBUG")
        LogUtil._log_console = YmlConfigUtil.load_bool("log.console", False)

        os.makedirs(LogUtil._log_dir, exist_ok=True)

        level_value = getattr(logging, LogUtil._log_level.upper(), logging.DEBUG)
        LogUtil.logger.setLevel(level_value)

        formatter = MillisecondFormatter(
            "[%(asctime)s] [%(processName)s:%(process)d] " "[%(levelname)s] %(name)s: %(message)s",
            "%Y-%m-%d %H:%M:%S.%f",
        )

        is_driver = SysUtil.is_main_process() and not SysUtil.is_ray_worker()

        # ===============================
        # Driver 模式：使用 QueueListener
        # ===============================
        if is_driver:

            LogUtil._queue = multiprocessing.Queue(10000)

            file_handler = LogDailyFileHandler(log_dir=LogUtil._log_dir)
            file_handler.setFormatter(formatter)

            handlers = [file_handler]

            if LogUtil._log_console:
                console_handler = logging.StreamHandler(sys.stdout)
                console_handler.setFormatter(formatter)
                handlers.append(console_handler)

            LogUtil._listener = QueueListener(LogUtil._queue, *handlers, respect_handler_level=True)
            LogUtil._listener.start()

            # 关键：注册 atexit，保证优雅退出
            atexit.register(LogUtil.stop)

            LogUtil.logger.addHandler(SafeQueueHandler(LogUtil._queue))

        # ===============================
        # Ray Worker / 子进程模式
        # ===============================
        else:
            # 不使用 Queue，不创建监听线程
            file_handler = LogDailyFileHandler(log_dir=LogUtil._log_dir)
            file_handler.setFormatter(formatter)

            LogUtil.logger.addHandler(file_handler)

            if LogUtil._log_console:
                console_handler = logging.StreamHandler(sys.stdout)
                console_handler.setFormatter(formatter)
                LogUtil.logger.addHandler(console_handler)

        LogUtil._is_configured = True

    # ----------------------
    # 停止监听器（仅 Driver）
    # ----------------------
    @staticmethod
    def stop():
        if LogUtil._listener:
            try:
                LogUtil._listener.stop()
            except Exception:
                pass
            finally:
                LogUtil._listener = None

    # ---- 日志方法 ----
    @staticmethod
    def trace(msg, *args, **kwargs):
        LogUtil._configure()
        LogUtil.logger.log(LogUtil.TRACE_LEVEL_NUM, msg, *args, **kwargs)

    @staticmethod
    def debug(msg, *args, **kwargs):
        LogUtil._configure()
        LogUtil.logger.debug(msg, *args, **kwargs)

    @staticmethod
    def info(msg, *args, **kwargs):
        LogUtil._configure()
        LogUtil.logger.info(msg, *args, **kwargs)

    @staticmethod
    def success(msg, *args, **kwargs):
        LogUtil._configure()
        LogUtil.logger.log(LogUtil.SUCCESS_LEVEL_NUM, msg, *args, **kwargs)

    @staticmethod
    def warning(msg, *args, **kwargs):
        LogUtil._configure()
        LogUtil.logger.warning(msg, *args, **kwargs)

    @staticmethod
    def error(msg, *args, **kwargs):
        LogUtil._configure()
        LogUtil.logger.error(msg, *args, **kwargs)

    @staticmethod
    def exception(msg, *args, **kwargs):
        """自动记录堆栈"""
        LogUtil._configure()
        LogUtil.logger.exception(msg, *args, **kwargs)

    @staticmethod
    def critical(msg, *args, **kwargs):
        LogUtil._configure()
        LogUtil.logger.critical(msg, *args, **kwargs)
