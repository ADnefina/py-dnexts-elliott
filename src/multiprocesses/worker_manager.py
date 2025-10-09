import signal
import threading
from typing import List, Optional, Protocol

from sqlalchemy import Tuple
from exceptions.on_process_payload_error import OnProcessPayloadError
from models.detect_result import DetectResult
from models.job_payload import JobPayload
from multiprocesses.worker_lease_thread import WorkerLeaseThread
from services.data.pg_distributed_job_queue import PgDistributedJobQueue

from sqlalchemy.exc import SQLAlchemyError

from services.data.pg_notification_service import PgNotificationService
from utils.log_util import LogUtil
from utils.sys_util import SysUtil
from utils.type_util import TypeUtil
from utils.yml_config_util import YmlConfigUtil


class PayloadProcessor(Protocol):
    def __call__(self, job_id: int, payload: JobPayload) -> Tuple[DetectResult, List[JobPayload]]: ...


class WorkerManager:
    def __init__(
        self,
        dsn: str,
        worker_tag: str,
        lease_sec: int = 30,
        batch_size: int = 10,
        max_idle_secs=10,
        notification_channel: str = "jobs",
        on_process_payload: Optional[PayloadProcessor] = None,
    ):
        if not TypeUtil.is_non_empty_str(dsn):
            raise ValueError(f"{ SysUtil.current_class_name() }.{ SysUtil.current_method_name() } :: invalid dsn, {dsn}")
        if not TypeUtil.is_non_empty_str(worker_tag):
            raise ValueError(
                f"{ SysUtil.current_class_name() }.{ SysUtil.current_method_name() } :: invalid worker_tag, {worker_tag}"
            )
        if not TypeUtil.is_int(lease_sec) or lease_sec <= 0:
            raise ValueError(
                f"{ SysUtil.current_class_name() }.{ SysUtil.current_method_name() } :: invalid lease_sec, {lease_sec}"
            )
        if not TypeUtil.is_int(batch_size) or batch_size <= 0:
            raise ValueError(
                f"{ SysUtil.current_class_name() }.{ SysUtil.current_method_name() } :: invalid batch_size, {batch_size}"
            )
        if not TypeUtil.is_int(max_idle_secs) or max_idle_secs <= 0:
            raise ValueError(
                f"{ SysUtil.current_class_name() }.{ SysUtil.current_method_name() } :: invalid max_idle_secs, {max_idle_secs}"
            )
        if not TypeUtil.is_non_empty_str(notification_channel):
            raise ValueError(
                f"{ SysUtil.current_class_name() }.{ SysUtil.current_method_name() } :: invalid notification_channel, {notification_channel}"
            )
        if not callable(on_process_payload):
            raise TypeError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid on_process_payload, must be a callable (function or method)"
            )

        #
        self.dsn: str = dsn
        #
        self.worker_tag: str = worker_tag
        self.lease_sec: int = lease_sec
        self.batch_size: int = batch_size
        self.max_idle_secs: int = max_idle_secs
        #
        self.notification_channel: str = notification_channel
        self.on_process_payload: PayloadProcessor = on_process_payload
        #
        self.pg_job_service = PgDistributedJobQueue()

        #
        #   捕获系统退出信号，优雅退出
        #   threading.Event() 的行为就是一个 布尔型的标志位，但它内部是基于条件变量实现的。
        #   初始状态：Event 默认是 未触发 (unset) 状态。
        #   调用 .set()：状态变为触发 (set)，此时 .is_set() 返回 True。
        #   调用 .clear()：恢复为未触发 (unset)，.is_set() 返回 False。
        #
        #   stop_event = threading.Event()
        #   print(stop_event.is_set())  # False (默认)
        #   stop_event.set()
        #   print(stop_event.is_set())  # True
        #   stop_event.clear()
        #   print(stop_event.is_set())  # False
        #
        self._stop_event = threading.Event()

    def _setup_signal_handlers(self):
        def _handle_stop(signum, frame):
            LogUtil.info(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: received signal {signum}, shutting down..."
            )
            self._stop_event.set()

        signal.signal(signal.SIGINT, _handle_stop)  # Ctrl+C
        signal.signal(signal.SIGTERM, _handle_stop)  # kill 命令

    #
    #   开始 worker loop
    #
    def start_loop(self):
        #   挂载系统信号处理函数
        self._setup_signal_handlers()
        #
        # last_active = time.time()
        with PgNotificationService(dsn=self.dsn, channel=self.notification_channel) as pns:
            try:
                #   获取底层 connection 并用 pandas 读取
                while not self._stop_event.is_set():  # ✅ 优雅退出
                    # 1) 抢批任务
                    rows = self.pg_job_service.acquire_jobs(self.worker_tag, self.batch_size, self.lease_sec)
                    if not rows:
                        try:
                            notify = pns.wait_for_notifications(
                                timeout=self.max_idle_secs
                            )  # 阻塞直到收到一条通知（收到即返回）
                            if notify["pid"] is not None:
                                #   notify["pid"] 不为 None，真正收到通知
                                print(
                                    f"✅ 收到通知: pid={notify['pid']}, channel={notify['channel']}, payload={notify['payload']}"
                                )
                        except TimeoutError as e:
                            #   等待超时，没有收到任务通知（PgNotificationService）
                            #   防止 网络抖动、客户端连接断开等原因，导致可能的“卡死”
                            #   主动手动查询数据库
                            LogUtil.debug(
                                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: timeout while waiting for .wait_for_notifications",
                                str(e),
                            )

                        # 周期性空轮询
                        continue

                    # 2) 处理每个任务（可以在新的线程/进程中并发处理，但要注意同一 worker 内部的 lease 续约）
                    for row in rows:
                        job_id, payload_raw, parent_id, attempts, run_at = row
                        payload = payload_raw  # JSON -> python dict already
                        #
                        self.execute_job(pg=pns, job_id=job_id, payload=payload)

                        #
                        # last_active = time.time()

            except SQLAlchemyError as e:
                LogUtil.exception(
                    f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: database query exception : ", str(e)
                )
            except Exception as e:
                LogUtil.exception(
                    f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: other exception : ", str(e)
                )
            finally:
                pass

        #
        return None

    #
    #   处理单一 job
    #
    def execute_job(self, pg: PgNotificationService, job_id: int, payload: JobPayload):

        # 启动 lease heartbeat
        def handle_extend_lease(job_id: int):
            #   这里不要 try，
            #   因为如果 extend_lease 抛出异常 WorkerLeaseThread 会处理，多次失败会标记为失败
            self.pg_job_service.extend_lease(job_id, self.worker_tag, self.lease_sec)

        with WorkerLeaseThread(
            job_id=job_id,
            lease_sec=self.lease_sec,
            on_extend_lease=handle_extend_lease,
        ):
            try:
                result: DetectResult
                result, children_payloads = self.on_process_payload(job_id=job_id, payload=payload)
                if result.err is not None:
                    raise OnProcessPayloadError(job_id=job_id, payload=payload, message=result.err)

                # 写回 result & 标记 done
                self.pg_job_service.complete_job(job_id, self.worker_tag, result)

                # 派生子任务（异步入库，不等待）
                if children_payloads:
                    for child_pl in children_payloads:
                        self.pg_job_service.submit_subjob(parent_id=job_id, payload=child_pl)
                    # 发通知，唤醒其他 worker
                    pg.publish_notification(payload="go")

            except Exception as e:
                # 失败：写回并重试，或标记 failed
                self.pg_job_service.retry_or_fail_job(job_id, self.worker_tag, str(e), max_retries=5)


############################################################
#   demo
############################################################
if __name__ == "__main__":

    #
    #   处理 payload
    #
    def process_payload(self, job_id: int, payload: JobPayload) -> Tuple[DetectResult, List[JobPayload]]:
        result = DetectResult(err=None, elliott_wave_set={})
        children = {
            "err": None,
            "verified_wave_set": {},
        }
        return result, children

    dsn = YmlConfigUtil.load_string("database.dsn", "")
    worker_tag = YmlConfigUtil.load_string("node.worker_tag", "")
    lease_sec = YmlConfigUtil.load_int("node.lease_sec", 30)
    batch_size = YmlConfigUtil.load_int("node.batch_size", 4)
    max_idle_secs = YmlConfigUtil.load_int("node.max_idle_secs", 10)
