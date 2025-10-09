import logging
import os
from datetime import datetime

try:
    # Python 3.9+
    from zoneinfo import ZoneInfo
except Exception:
    ZoneInfo = None  # 可选：在旧 Python 上回退到本地时区处理


class LogDailyFileHandler(logging.FileHandler):
    """
    每个文件以 YYYY-MM-DD.log 命名。按 record.created 的日期决定文件归属。
    说明：
    - 启动时会创建当天的文件（因为 __init__ 打开了以当天命名的文件）。
    - 切换文件是在 emit(record) 时：如果 record 的日期 != self.current_date，则先关闭旧文件并打开对应日期的新文件。
    - 不要在 emit 中手动 acquire()，因为 Handler.handle 已经为 emit 持锁。
    """

    def __init__(self, log_dir="logs", tz_name: str | None = None, encoding="utf-8"):
        os.makedirs(log_dir, exist_ok=True)
        self.log_dir = log_dir
        self.encoding = encoding
        self.tz = ZoneInfo(tz_name) if (tz_name and ZoneInfo) else None
        self.current_date = self._now_date()
        filename = self._filename_for_date(self.current_date)
        super().__init__(filename, mode="a", encoding=encoding)

    def _now_date(self):
        if self.tz:
            return datetime.now(self.tz).date()
        return datetime.now().date()

    def _date_from_record(self, record):
        # record.created 是 epoch 秒（float）
        dt = datetime.fromtimestamp(record.created, self.tz) if self.tz else datetime.fromtimestamp(record.created)
        return dt.date()

    def _filename_for_date(self, d):
        return os.path.join(self.log_dir, f"{d:%Y-%m-%d}.log")

    def emit(self, record):
        try:
            record_date = self._date_from_record(record)
            if record_date != self.current_date:
                # NOTE: Handler.handle() 在调用 emit 前已加锁，所以在这里不再显式 acquire()
                try:
                    if self.stream:
                        self.stream.close()
                except Exception:
                    pass
                self.current_date = record_date
                self.baseFilename = self._filename_for_date(self.current_date)
                # 重新打开新的文件流
                self.stream = self._open()
            # 正常写入（FileHandler.emit 会执行写+flush）
            super().emit(record)
        except Exception:
            self.handleError(record)
