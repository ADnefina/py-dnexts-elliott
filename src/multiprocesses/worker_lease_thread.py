import threading
from typing import Any, Optional
from typing import Protocol
from utils.log_util import LogUtil
from utils.sys_util import SysUtil
from utils.type_util import TypeUtil


#
#   定义租约续期回调函数
#
class WorkerLeaseExtender(Protocol):
    def __call__(self, *, job_id: int) -> Any: ...
class LeaseFailureHandler(Protocol):
    def __call__(self, job_id: int, exc: Exception) -> None: ...


#
#   worker 租约续期线程
#
class WorkerLeaseThread:

    def __init__(
        self,
        job_id: int,
        lease_sec: int,
        on_extend_lease: WorkerLeaseExtender,
        max_failures: int = 3,
        on_failure: Optional[LeaseFailureHandler] = None,
    ):
        """
        :param job_id: 任务 id
        :param lease_sec: 租约秒数
        :param on_extend_lease: 续租函数
        :param max_failures: 最大连续失败次数，超过后自动停止心跳
        :param on_failure: 回调函数，参数为 (job_id, last_exception)
        """
        if not TypeUtil.is_int(job_id) or job_id <= 0:
            raise TypeError(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid job_id")
        if not TypeUtil.is_int(lease_sec) or lease_sec <= 0:
            raise TypeError(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid lease_sec")
        if not callable(on_extend_lease):
            raise TypeError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid on_extend_lease, must be a callable (function or method)"
            )

        #
        self.job_id: int = job_id  #   任务 id
        self.lease_sec: int = lease_sec
        self.on_extend_lease: WorkerLeaseExtender = on_extend_lease
        self.max_failures: int = max_failures
        self.on_failure: LeaseFailureHandler = on_failure

        #   创建 线程间的 信号标志
        self._stop_event = threading.Event()

        #   创建线程
        self._thread = threading.Thread(target=self._run, daemon=True)

        # 连续失败次数
        self._failure_count = 0

    #
    #   线程主体
    #
    def _run(self):
        """
        线程执行体
        """
        #   .wait(timeout) 返回 True 表示事件被 set，False 表示超时未 set
        #   每隔 timeout 秒检查一次 stop_heartbeat 是否被设置
        #   如果没有被设置，就执行心跳
        timeout = max(1, self.lease_sec * 0.4)
        while not self._stop_event.wait(timeout=timeout):
            try:
                #   超时未被 set
                #   续租，延长任务的 lease（占用时间）
                self.on_extend_lease(job_id=self.job_id)
                self._failure_count = 0  # 成功一次就重置

            except Exception as e:
                #   调用续租失败
                self._failure_count += 1
                LogUtil.exception(
                    f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: [LeaseThread] job_id={self.job_id} heartbeat failed #{self._failure_count}, err={ str(e) }",
                )

                if self._failure_count >= self.max_failures:
                    LogUtil.error(
                        f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: [LeaseThread] job_id={self.job_id} exceeded max_failures={self.max_failures}, stopping thread, err={ str(e) }"
                    )
                    self._signal_stop()  # ✅ 只发信号，不 join 自己
                    if self.on_failure:
                        try:
                            self.on_failure(self.job_id, e)
                        except Exception as cb_err:
                            LogUtil.exception(
                                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: [LeaseThread] on_failure callback raised, err={ str(cb_err) }",
                            )
                    #
                    #   退出 while 循环
                    break

    #
    #   启动心跳线程
    #
    def start(self):
        if not self._thread.is_alive():
            self._thread.start()

    #
    #   安全停止心跳线程
    #
    def stop(self):
        """安全停止心跳线程（外部调用用这个）"""
        self._stop_event.set()
        # 避免 join 当前线程自己
        if threading.current_thread() != self._thread and self._thread.is_alive():
            self._thread.join(timeout=2)

    def _signal_stop(self):
        """仅发送停止信号，不做 join（避免线程 join 自己）"""
        self._stop_event.set()

    #
    #   进入上下文时自动启动
    #
    def __enter__(self):
        self.start()
        return self

    #
    #   退出上下文时自动停止并清理
    #
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()
