import logging
import os
import re
import sys
from utils.log_daily_file_handler import LogDailyFileHandler
from utils.yml_config_util import YmlConfigUtil


class MillisecondFormatter(logging.Formatter):
    def formatTime(self, record, datefmt=None):
        from datetime import datetime

        dt = datetime.fromtimestamp(record.created)
        if datefmt:
            s = dt.strftime(datefmt)
            if "%f" in datefmt:
                s = self.trim_microseconds(s)
            return s
        else:
            return dt.strftime("%Y-%m-%d %H:%M:%S") + f".{int(record.msecs):03d}"

    def trim_microseconds(self, timestamp_str: str) -> str:
        match = re.search(r"\.(\d{6})$", timestamp_str)
        if match:
            ms3 = match.group(1)[:3]
            return timestamp_str[:-6] + ms3
        return timestamp_str


class ConsoleUtil:
    """
    单进程日志工具：终端 + 每日滚动文件日志
    """

    logger = logging.getLogger("console")
    logger.propagate = False

    _is_configured: bool = False
    _console_dir: str = "consoles"
    _console_level: str = "DEBUG"
    _console_console: bool = True

    TRACE_LEVEL_NUM = 5
    SUCCESS_LEVEL_NUM = 25

    @staticmethod
    def _configure():
        if ConsoleUtil._is_configured:
            return

        # 定义自定义日志级别
        logging.addLevelName(ConsoleUtil.TRACE_LEVEL_NUM, "TRACE")
        logging.TRACE = ConsoleUtil.TRACE_LEVEL_NUM

        logging.addLevelName(ConsoleUtil.SUCCESS_LEVEL_NUM, "SUCCESS")
        logging.SUCCESS = ConsoleUtil.SUCCESS_LEVEL_NUM

        # 配置项
        ConsoleUtil._console_dir = YmlConfigUtil.load_string("console.dir", "consoles")
        ConsoleUtil._console_level = YmlConfigUtil.load_string("console.level", "DEBUG")
        ConsoleUtil._console_console = YmlConfigUtil.load_bool("console.console", True)

        os.makedirs(ConsoleUtil._console_dir, exist_ok=True)

        # 格式器
        formatter = MillisecondFormatter(
            "[%(asctime)s] [%(levelname)s] %(name)s: %(message)s",
            "%Y-%m-%d %H:%M:%S.%f",
        )

        # 根 logger
        log_level_value = getattr(logging, ConsoleUtil._console_level.upper(), logging.DEBUG)
        ConsoleUtil.logger.setLevel(log_level_value)

        # 文件 handler（每日滚动）
        file_handler = LogDailyFileHandler(log_dir=ConsoleUtil._console_dir)
        file_handler.setFormatter(formatter)
        ConsoleUtil.logger.addHandler(file_handler)

        # 终端 handler
        if ConsoleUtil._console_console:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setFormatter(formatter)
            ConsoleUtil.logger.addHandler(console_handler)

        ConsoleUtil._is_configured = True

    # ---- 封装 API ----
    @staticmethod
    def trace(msg, *args, **kwargs):
        ConsoleUtil._configure()
        ConsoleUtil.logger.log(ConsoleUtil.TRACE_LEVEL_NUM, msg, *args, **kwargs)

    @staticmethod
    def debug(msg, *args, **kwargs):
        ConsoleUtil._configure()
        ConsoleUtil.logger.debug(msg, *args, **kwargs)

    @staticmethod
    def info(msg, *args, **kwargs):
        ConsoleUtil._configure()
        ConsoleUtil.logger.info(msg, *args, **kwargs)

    @staticmethod
    def success(msg, *args, **kwargs):
        ConsoleUtil._configure()
        ConsoleUtil.logger.log(ConsoleUtil.SUCCESS_LEVEL_NUM, msg, *args, **kwargs)

    @staticmethod
    def warning(msg, *args, **kwargs):
        ConsoleUtil._configure()
        ConsoleUtil.logger.warning(msg, *args, **kwargs)

    @staticmethod
    def error(msg, *args, **kwargs):
        ConsoleUtil._configure()
        ConsoleUtil.logger.error(msg, *args, **kwargs)

    @staticmethod
    def exception(msg, *args, **kwargs):
        ConsoleUtil._configure()
        ConsoleUtil.logger.exception(msg, *args, **kwargs)

    @staticmethod
    def critical(msg, *args, **kwargs):
        ConsoleUtil._configure()
        ConsoleUtil.logger.critical(msg, *args, **kwargs)
