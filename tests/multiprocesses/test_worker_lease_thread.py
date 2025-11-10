from time import sleep
from enums.enum_timeframe import EnumTimeframe
from models.job_payload import JobPayload
from multiprocesses.worker_lease_thread import WorkerLeaseThread
from utils.log_util import LogUtil


worker_tag = "worker01"
root_payload = JobPayload(
    symbol="BTC/USDT",
    exchange="binance",
    timeframe=EnumTimeframe.one_week,
    timeframe_stop=EnumTimeframe.one_hour,
    skip=15,
    timestamp_start=1636329600000,
    timestamp_end=1737619200000,
)


def test_worker_lease_thread():

    job_id = 1
    lease_sec = 3
    extend_lease_count = 0
    lease_error = None

    def handle_extend_lease(job_id: int):
        nonlocal extend_lease_count  # 告诉 Python 用外层的变量
        extend_lease_count += 1

    def handle_failure(job_id: int, exc: Exception):
        nonlocal lease_error  # 告诉 Python 用外层的变量
        lease_error = f"Lease thread failure: {exc}"

    def process_payload(payload: JobPayload):
        sleep(6)  # 暂停 3 秒
        return True, []

    def retry_or_fail_job(job_id: int, worker_tag: str, error: str):
        pass

    with WorkerLeaseThread(
        job_id=job_id,
        lease_sec=lease_sec,
        on_extend_lease=handle_extend_lease,
        max_failures=3,
        on_failure=handle_failure,
    ):
        try:
            result, children = process_payload(root_payload)
        except Exception as e:
            retry_or_fail_job(job_id, worker_tag, str(e))

    #
    assert extend_lease_count > 0

    #
    LogUtil.stop()


def test_worker_lease_thread_failure1():

    job_id = 1
    lease_sec = 3
    extend_lease_count = 0
    lease_error = None

    def handle_extend_lease(job_id: int):
        nonlocal extend_lease_count
        extend_lease_count += 1
        if extend_lease_count <= 1:
            raise ValueError("invalid value")

    def handle_failure(job_id: int, exc: Exception):
        nonlocal lease_error  # 告诉 Python 用外层的变量
        lease_error = f"Lease thread failure: {exc}"

    def process_payload(payload: JobPayload):
        sleep(22)
        return True, []

    def retry_or_fail_job(job_id: int, worker_tag: str, error: str):
        pass

    with WorkerLeaseThread(
        job_id=job_id,
        lease_sec=lease_sec,
        on_extend_lease=handle_extend_lease,
        max_failures=3,
        on_failure=handle_failure,
    ):
        try:
            process_payload(root_payload)
        except Exception as e:
            retry_or_fail_job(job_id, worker_tag, str(e))

    #
    assert lease_error is None
    assert extend_lease_count > 0

    #
    LogUtil.stop()


def test_worker_lease_thread_failure2():

    job_id = 1
    lease_sec = 3
    lease_error = None

    def handle_extend_lease(job_id: int):
        raise ValueError("invalid value")

    def handle_failure(job_id: int, exc: Exception):
        nonlocal lease_error  # 告诉 Python 用外层的变量
        lease_error = f"Lease thread failure: {exc}"

    def process_payload(payload: JobPayload):
        sleep(22)
        return True, []

    def retry_or_fail_job(job_id: int, worker_tag: str, error: str):
        pass

    with WorkerLeaseThread(
        job_id=job_id,
        lease_sec=lease_sec,
        on_extend_lease=handle_extend_lease,
        max_failures=3,
        on_failure=handle_failure,
    ):
        try:
            process_payload(root_payload)
        except Exception as e:
            retry_or_fail_job(job_id, worker_tag, str(e))

    #
    assert lease_error is not None

    #
    LogUtil.stop()
