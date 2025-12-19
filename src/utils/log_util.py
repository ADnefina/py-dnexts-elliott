import logging
import multiprocessing
import os
import re
import sys
from logging.handlers import QueueHandler, QueueListener
from utils.log_daily_file_handler import LogDailyFileHandler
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

    _is_configured: bool = False
    _log_dir: str = "logs"
    _log_level: str = "DEBUG"
    _log_console: bool = False

    _queue: multiprocessing.Queue = None
    _listener: QueueListener = None

    # logging 不自带 TRACE/SUCCESS，我们自己定义：
    TRACE_LEVEL_NUM = 5
    SUCCESS_LEVEL_NUM = 25

    @staticmethod
    def _configure():
        if LogUtil._is_configured:
            return

        # 定义 TRACE/SUCCESS
        logging.addLevelName(LogUtil.TRACE_LEVEL_NUM, "TRACE")
        logging.TRACE = LogUtil.TRACE_LEVEL_NUM  # 手动绑定到 logging 模块
        logging.addLevelName(LogUtil.SUCCESS_LEVEL_NUM, "SUCCESS")
        logging.SUCCESS = LogUtil.SUCCESS_LEVEL_NUM  # 手动绑定到 logging 模块

        # 读取配置
        LogUtil._log_dir = YmlConfigUtil.load_string("log.dir", "logs")
        LogUtil._log_level = YmlConfigUtil.load_string("log.level", "DEBUG")
        LogUtil._log_console = YmlConfigUtil.load_bool("log.console", False)  # 是否开始控制台日志输出

        os.makedirs(LogUtil._log_dir, exist_ok=True)

        # 创建全局队列（主进程/子进程共享）
        if LogUtil._queue is None:
            LogUtil._queue = multiprocessing.Queue(10000)

        # 🟢 修改：只在主进程启动 QueueListener
        if multiprocessing.current_process().name == "MainProcess":
            # 文件 handler
            file_handler = LogDailyFileHandler(log_dir=LogUtil._log_dir)
            formatter = MillisecondFormatter(
                "[%(asctime)s] [%(processName)s:%(process)d] [%(levelname)s] %(name)s: %(message)s", "%Y-%m-%d %H:%M:%S.%f"
            )
            file_handler.setFormatter(formatter)

            # handlers 列表
            handlers = [file_handler]
            if LogUtil._log_console:
                console_handler = logging.StreamHandler(sys.stdout)
                console_handler.setFormatter(formatter)
                handlers.append(console_handler)

            # 监听器（主进程里运行）
            LogUtil._listener = QueueListener(LogUtil._queue, *handlers, respect_handler_level=True)
            LogUtil._listener.start()

        # 根 logger 用 QueueHandler（把子进程日志丢进队列）
        log_level_value = getattr(logging, LogUtil._log_level.upper(), logging.DEBUG)
        LogUtil.logger.setLevel(log_level_value)
        LogUtil.logger.addHandler(SafeQueueHandler(LogUtil._queue))

        #
        LogUtil._is_configured = True

    @staticmethod
    def stop():
        # 🟢 修改：只在主进程安全关闭 listener，并给 None 信号
        if multiprocessing.current_process().name == "MainProcess" and LogUtil._listener:
            try:
                LogUtil._queue.put_nowait(None)  # 退出信号
            except Exception:
                pass
            LogUtil._listener.stop()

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
