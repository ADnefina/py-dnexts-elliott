import threading

from database import get_session
from utils.log_util import LogUtil
from sqlalchemy.exc import SQLAlchemyError

stop_heartbeat = threading.Event()


def heartbeat(worker_tag, job_id, lease_sec, handle_extend_lease):
    with get_session() as hb_session:
        try:
            while not stop_heartbeat.wait(lease_sec / 2):
                handle_extend_lease(hb_session, job_id, worker_tag, lease_sec)
        except SQLAlchemyError as e:
            LogUtil.exception(
                "database query exception : ",
                str(e),
            )
        except Exception as e:
            LogUtil.exception(
                "other exception : ",
                str(e),
            )


hb_thread = threading.Thread(target=heartbeat, daemon=True)
hb_thread.start()

stop_heartbeat.set()
hb_thread.join()
