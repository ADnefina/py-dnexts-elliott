# db_queue.py
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import text

from database import get_session
from entities.jobs import Jobs
from models.detect_result import DetectResult
from enums.enum_job_status import EnumJobStatus

from models.databases.db_job_item import DbJobItem
from models.job_payload import JobPayload
from models.databases.db_job_result_item import DbJobResultItem
from utils.log_util import LogUtil
from utils.sys_util import SysUtil
from utils.type_util import TypeUtil


#
#   处理分布式任务
#
#   分布式/多机：任意数量的应用进程和独立 worker 节点共同消费任务。
#   递归异步化：递归调用不再同步等待，转为“派生子任务 + 结果入库”。
#   无死锁：利用 FOR UPDATE SKIP LOCKED + 任务租约（lease）消除互相等待。
#   幂等与去重：跨进程/跨机重复提交不重复执行。
#   优先级、配额、限流：按租户/业务线/队列优先级公平调度。
#   可观测性：任务树追踪、重试、DLQ（死信队列）、SLO/告警。
#   弹性与容错：节点崩溃自动回收任务；支持跨可用区/跨区域部署。
#   演进与治理：灰度发布、向后兼容、在线迁移/回收。
#
class PgDistributedJobQueue:
    def __init__(self):
        pass

    #
    #   submit/enqueue a job (幂等插入主任务)
    #
    def submit_job(
        self,
        payload: JobPayload,
        parent_id: Optional[int] = None,
        priority: int = 0,
        run_at: Optional[datetime] = None,
        dedupe: bool = True,
    ) -> int:
        """
        Params:
            dedupe  - 是否开启幂等处理/去重
        Returns:
            job id
        """
        if not isinstance(payload, JobPayload):
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid payload"
            LogUtil.error(err)
            raise ValueError(err)

        if parent_id is not None:
            if not isinstance(parent_id, int) or parent_id <= 0:
                err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid parent_id"
                LogUtil.error(err)
                raise ValueError(err)

        if not isinstance(priority, int) or priority < 0:
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid priority"
            LogUtil.error(err)
            raise ValueError(err)

        if run_at is not None:
            if not isinstance(run_at, datetime):
                err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid run_at"
                LogUtil.error(err)
                raise ValueError(err)

        #
        payload_hash = payload.sha256()
        run_at_val = run_at or datetime.now(timezone.utc)

        with get_session() as session:
            with session.begin():  # 自动事务管理
                if dedupe and parent_id is not None:
                    #   dedupe 去重/幂等
                    #   使用 parent + payload_hash 做唯一约束（如果你建了这样的唯一索引）
                    #   插入成功 → 返回新 id
                    #   冲突 → update 不改实际数据，但 RETURNING 把原 id 返回
                    res = session.execute(
                        text(
                            """
                        INSERT INTO jobs (parent_id, payload, payload_hash, priority, run_at, status, attempts)
                        VALUES (:parent_id, CAST(:payload AS jsonb), :ph, :priority, :run_at, :queued, :attempts)
                        ON CONFLICT (parent_id, payload_hash)
                        DO UPDATE SET parent_id = EXCLUDED.parent_id    -- 💚 并不实际修改数据
                        RETURNING id                                    -- 💚 无论是否有冲突，都会返回 id
                        """
                        ),
                        {
                            "parent_id": parent_id,
                            "payload": payload.to_json(),
                            "ph": payload_hash,
                            "priority": priority,
                            "run_at": run_at_val,
                            "queued": EnumJobStatus.queued,
                            "attempts": 0,
                        },
                    )
                    row = res.first()
                    if row:
                        return row[0]

                    # # 若冲突，则查找已有 job id
                    # row = session.execute(
                    #     text(
                    #         """
                    #         SELECT id FROM jobs WHERE parent_id = :parent_id AND payload_hash = :ph
                    #         """
                    #     ),
                    #     {"parent_id": parent_id, "ph": ph},
                    # ).first()
                    # if row:
                    #     return row[0]

                # 普通插入
                job = Jobs(
                    parent_id=parent_id,
                    payload=payload.to_json(),
                    payload_hash=payload_hash,
                    priority=priority,
                    run_at=run_at_val,
                    status=EnumJobStatus.queued,
                )
                session.add(job)
                session.flush()  # flush 确保 id 可用，但不提交
                session.refresh(job)

                #
                return job.id

    #
    #    插入子任务
    #
    def submit_subjob(
        self,
        parent_id: int,
        payload: JobPayload,
        priority: int = 0,
        run_at: Optional[datetime] = None,
        dedupe: bool = True,
    ) -> int:
        if not isinstance(parent_id, int) or parent_id <= 0:
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid parent_id"
            LogUtil.error(err)
            raise ValueError(err)

        return self.submit_job(payload=payload, parent_id=parent_id, priority=priority, run_at=run_at, dedupe=dedupe)

    #
    #   根据 job_id 获取任务详情
    #
    def get_job(self, job_id: int) -> Optional[DbJobItem]:
        """
        根据 job_id 查询任务详情

        :param session: SQLAlchemy Session
        :param job_id: 任务 ID
        :return: 任务详情字典，若不存在则返回 None
        """
        if not isinstance(job_id, int) or job_id <= 0:
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid job_id"
            LogUtil.error(err)
            raise ValueError(err)

        with get_session() as session:
            row = (
                session.execute(
                    text(
                        """
                    SELECT id, parent_id, payload, payload_hash, priority, status,
                        attempts, run_at, locked_by, locked_at, lease_until,
                        finished_at, error, created_at, updated_at
                    FROM jobs
                    WHERE id = :job_id
                    """
                    ),
                    {"job_id": job_id},
                )
                .mappings()
                .first()
            )

            if not row:
                return None

            job_item: DbJobItem = DbJobItem(
                parent_id=row["parent_id"],
                priority=row["priority"],
                payload=JobPayload(**row["payload"]),  # 假设 payload 存的是 JSON
                payload_hash=row["payload_hash"],
                status=EnumJobStatus(row["status"]),  # 转成枚举
                attempts=row["attempts"],
                run_at=row["run_at"],
                locked_by=row["locked_by"],
                locked_at=row["locked_at"],
                lease_until=row["lease_until"],
                error=row["error"],
            )
            job_item.id = row["id"]
            job_item.created_at = row["created_at"]
            job_item.updated_at = row["updated_at"]
            job_item.finished_at = row["finished_at"]
            return job_item

    #
    #   根据 job_id 获取 DbJobResultItem
    #
    def get_job_result_by_id(self, job_id: int) -> Optional[DbJobResultItem]:
        """
        根据 job_id 获取 DbJobResultItem
        Params:
            job_id       - job id
        """
        if not TypeUtil.is_int(job_id) or job_id <= 0:
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid job_id"
            LogUtil.error(err)
            raise ValueError(err)

        #
        with get_session() as session:
            row = (
                session.execute(
                    text(
                        """
                    SELECT job_id, parent_id, payload_hash, result, created_at, updated_at
                    FROM job_results
                    WHERE job_id = :job_id
                    """
                    ),
                    {
                        "job_id": job_id,
                    },
                )
                .mappings()
                .first()
            )

            if not row:
                return None

            #
            job_result_item = DbJobResultItem(
                job_id=row["job_id"],
                parent_id=row["parent_id"],
                payload_hash=row["payload_hash"],
                result=DetectResult(**row["result"]),
            )
            job_result_item.created_at = row["created_at"]
            job_result_item.updated_at = row["updated_at"]
            #
            return job_result_item

    #
    #   根据 job_payload 获取 DbJobResultItem
    #
    def get_result_by_payload(self, job_payload: JobPayload) -> Optional[DbJobResultItem]:
        """
        根据 payload 获取 DbJobResultItem
        """
        if not isinstance(job_payload, JobPayload) or job_payload.validate() is not None:
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid job_payload"
            LogUtil.error(err)
            raise ValueError(err)
        #
        job_result_item: DbJobResultItem = None
        if TypeUtil.is_int(job_payload.job_id) and job_payload.job_id > 0:
            #   by job_id
            job_result_item = self.get_job_result_by_id(job_payload.job_id)
        if job_result_item is None:
            #   by parent_id + payload_hash
            job_result_item = self.get_result_by_pid_and_plhash(job_payload.parent_id, job_payload.sha256())
        #
        return job_result_item

    #
    #   根据 parent_id + payload_hash 获取 DbJobResultItem
    #
    def get_result_by_pid_and_plhash(self, parent_id: int, payload_hash: str) -> Optional[DbJobResultItem]:
        """
        根据 parent_id + payload_hash 获取 DbJobResultItem
        Params:
            parent_id       - parent job id
            payload_hash    - hash( JobPayload )
        """
        if not isinstance(parent_id, int) or parent_id <= 0:
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid parent_id"
            LogUtil.error(err)
            raise ValueError(err)

        #
        with get_session() as session:
            row = (
                session.execute(
                    text(
                        """
                    SELECT job_id, parent_id, payload_hash, result, created_at, updated_at
                    FROM job_results
                    WHERE parent_id = :parent_id AND payload_hash= :payload_hash
                    """
                    ),
                    {
                        "parent_id": parent_id,
                        "payload_hash": payload_hash,
                    },
                )
                .mappings()
                .first()
            )

            if not row:
                return None

            #
            job_result_item = DbJobResultItem(
                job_id=row["job_id"],
                parent_id=row["parent_id"],
                payload_hash=row["payload_hash"],
                result=DetectResult(**row["result"]),
            )
            job_result_item.created_at = row["created_at"]
            job_result_item.updated_at = row["updated_at"]
            #
            return job_result_item

    #
    #   抢 N 条任务并加租约（原子）
    #
    def acquire_jobs(self, worker_tag: str, batch_size: int = 3, lease_seconds: int = 30) -> List[DbJobItem]:
        """
        Params:
            lease_seconds   - 续约秒数
        """
        if not TypeUtil.is_non_empty_str(worker_tag):
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid worker_tag"
            LogUtil.error(err)
            raise ValueError(err)

        if not TypeUtil.is_int(batch_size):
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid batch_size"
            LogUtil.error(err)
            raise ValueError(err)

        if not TypeUtil.is_int(lease_seconds):
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid lease_seconds"
            LogUtil.error(err)
            raise ValueError(err)

        #
        #   WITH
        #   是公用表表达式（CTE, Common Table Expression） 的语法关键字。
        #   它的作用：定义一个临时的结果集，在随后的主查询里可以像表一样使用。
        #   cte 是给这个临时结果集起的 名字（alias）
        #   完整语法结构是：
        #   WITH <名字> AS (
        #     <子查询>
        #   )
        #   <后续查询使用这个名字>
        #
        #   FOR UPDATE SKIP LOCKED
        #   FOR UPDATE：
        #   对选中的行加锁（排它锁），表示准备要修改它们，其他事务在尝试 FOR UPDATE 时会等待（阻塞）。
        #   SKIP LOCKED：
        #   遇到已被其它事务锁住的行时 跳过这些行，而不是等待。这个组合是多工作器并发取任务的常用模式
        #   —— 每个 worker 跳过被别人的事务锁住的行，从剩下的可锁行中挑选任务，避免互相阻塞。
        #   注意：SKIP LOCKED 会导致“最先拿到锁的 worker”取得那些行；被跳过的行会被其他 worker 之后再取到。
        #
        #   使用原生 SQL 方便 RETURNING 多列
        #
        #
        #   WITH cte AS 定义了将抓取的 jobs：
        #   情况1：有子任务，全部是 done
        #   → 子查询找不到 != done 的行 → 返回空 → NOT EXISTS = TRUE ✅
        #
        #   情况2：有子任务，至少有一个不是 done
        #   → 子查询返回行 → NOT EXISTS = FALSE ❌
        #
        #   情况3：完全没有子任务
        #   → 子查询返回空 → NOT EXISTS = TRUE ✅
        #
        rows = []
        with get_session() as session:
            with session.begin():  # 自动事务
                rows = (
                    session.execute(
                        text(
                            """
                    WITH cte AS (
                        SELECT j.id
                        FROM jobs j
                        WHERE ( j.status = :queued
                                OR (j.status = :processing AND j.lease_until <= now())  -- 💚: 支持抢占过期任务
                        )
                        AND j.run_at <= now()
                        AND j.parent_id IS NOT NULL   -- ⬅️ 排除根任务
                        AND NOT EXISTS (
                            SELECT 1 FROM jobs c
                            WHERE c.parent_id = j.id
                                AND c.status != :done
                        )
                        ORDER BY j.priority DESC, j.id
                        FOR UPDATE SKIP LOCKED
                        LIMIT :batch_size
                    )
                    UPDATE jobs j
                    SET status = :processing,
                        locked_by = :worker_tag,
                        locked_at = now(),
                        lease_until = now() + make_interval(secs => :lease_seconds),
                        attempts = attempts + 1
                    FROM cte
                    WHERE j.id = cte.id
                    RETURNING j.id, j.parent_id, j.priority, j.payload, j.payload_hash, j.status, j.attempts, j.run_at;
                """
                        ),
                        {
                            "batch_size": batch_size,
                            "worker_tag": worker_tag,
                            "lease_seconds": lease_seconds,
                            "queued": EnumJobStatus.queued.value,
                            "processing": EnumJobStatus.processing.value,
                            "done": EnumJobStatus.done.value,
                        },
                    )
                    .mappings()
                    .all()
                )

            # rows: list of tuples
            items: List[DbJobItem] = []
            for row in rows:
                job_item = DbJobItem(
                    parent_id=row["parent_id"],
                    priority=row["priority"],
                    payload=JobPayload(**row["payload"]),
                    payload_hash=row["payload_hash"],
                    status=row["status"],
                    attempts=row["attempts"],
                    run_at=row["run_at"],
                )
                job_item.id = row["id"]
                items.append(job_item)

            return items

    #
    #   任务续租
    #
    def extend_lease(self, job_id: int, worker_tag: str, lease_seconds: int) -> Optional[datetime]:
        """
        Returns
            返回更新后的时间
        """
        if not isinstance(job_id, int) or job_id <= 0:
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid job_id"
            LogUtil.error(err)
            raise ValueError(err)

        if not TypeUtil.is_non_empty_str(worker_tag):
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid worker_tag"
            LogUtil.error(err)
            raise ValueError(err)

        if not TypeUtil.is_int(lease_seconds) or lease_seconds <= 0:
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid lease_seconds"
            LogUtil.error(err)
            raise ValueError(err)

        #
        with get_session() as session:
            with session.begin():  # 自动事务管理
                result = session.execute(
                    text(
                        """
                        UPDATE jobs
                        SET lease_until = now() + (:lease_sec * interval '1 second')
                        WHERE id = :job_id AND locked_by = :worker_tag
                        RETURNING lease_until
                        """
                    ),
                    {"lease_sec": lease_seconds, "job_id": job_id, "worker_tag": worker_tag},
                ).mappings()  # 转成字典形式
                row = result.fetchone()
                if row:
                    return row.get("lease_until", None)  # 返回更新后的时间
                else:
                    return None  # 没有匹配行

    #
    #   取消任务
    #
    def cancel_job(self, job_id: int) -> bool:
        """
        尝试取消任务
        Returns:
            True  - 成功取消
            False - 未找到或状态不允许
        """
        if not TypeUtil.is_int(job_id) or job_id <= 0:
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid job_id"
            LogUtil.error(err)
            raise ValueError(err)

        with get_session() as session:
            with session.begin():  # 自动事务管理
                row = session.execute(
                    text(
                        """
                    UPDATE jobs SET status = :cancelled, finished_at = now()
                    WHERE id = :job_id AND 
                        ( status = :queued )    -- 💚 待处理的任务才能被取消
                    RETURNING id
                """
                    ),
                    {
                        "cancelled": EnumJobStatus.cancelled.value,
                        "job_id": job_id,
                        "queued": EnumJobStatus.queued.value,
                    },
                ).first()
                return row is not None

    #
    #   写入 result，并 mark done
    #
    def complete_job(
        self,
        job_id: int,
        parent_id: int,
        worker_tag: str,
        result: DetectResult,
    ):
        """
        完成任务：标记 jobs.done，并写入 job_results 表
        自动使用事务管理，异常时自动回滚
        """
        if not TypeUtil.is_int(job_id) or job_id <= 0:
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid job_id"
            LogUtil.error(err)
            raise ValueError(err)

        if not TypeUtil.is_int(parent_id) or parent_id <= 0:
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid parent_id"
            LogUtil.error(err)
            raise ValueError(err)

        if not TypeUtil.is_non_empty_str(worker_tag):
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid worker_tag"
            LogUtil.error(err)
            raise ValueError(err)

        if not isinstance(result, DetectResult):
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid result"
            LogUtil.error(err)
            raise ValueError(err)

        #
        with get_session() as session:
            with session.begin():  # 自动事务管理
                row = session.execute(
                    text(
                        """
                    UPDATE jobs SET status = :done, finished_at = now()
                    WHERE id = :job_id AND 
                        ( locked_by = :worker_tag OR lease_until <= now() )  -- 💚: 支持抢占过期任务
                    RETURNING id
                """
                    ),
                    {
                        "done": EnumJobStatus.done.value,
                        "job_id": job_id,
                        "worker_tag": worker_tag,
                    },
                ).first()

                # 直接从 jobs 拿 payload_hash，一并写入 job_results
                session.execute(
                    text(
                        """
                        INSERT INTO job_results (job_id, parent_id, payload_hash, result )
                        SELECT :job_id, :parent_id, j.payload_hash, CAST(:result AS jsonb)
                        FROM jobs j
                        WHERE j.id = :job_id
                        ON CONFLICT (job_id)
                        DO UPDATE SET
                            result = EXCLUDED.result,
                            payload_hash = EXCLUDED.payload_hash,
                            updated_at = NOW()
                        WHERE job_results.result::jsonb IS DISTINCT FROM EXCLUDED.result::jsonb
                        OR job_results.payload_hash IS DISTINCT FROM EXCLUDED.payload_hash;
                        """
                    ),
                    {
                        "job_id": job_id,
                        "parent_id": parent_id,
                        "result": result.to_json(),
                    },
                )

                #   上面两条语句有一个未成功，整个事务会回滚，所以不用担心安全问题
                return row is not None

    #
    #   处理未完成的任务
    #
    def retry_or_fail_job(
        self,
        job_id: int,
        worker_tag: str,
        error_text: str,
        max_retries: int = 5,
    ) -> bool:
        """
        标记任务失败或重试（指数退避）

        :param session: SQLAlchemy Session
        :param job_id: 任务 ID
        :param worker_tag: 当前 worker 标识
        :param error_text: 错误信息
        :param max_retries: 最大重试次数
        """
        if not TypeUtil.is_int(job_id) or job_id <= 0:
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid job_id"
            LogUtil.error(err)
            raise ValueError(err)

        if not TypeUtil.is_non_empty_str(worker_tag):
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid worker_tag"
            LogUtil.error(err)
            raise ValueError(err)

        if not TypeUtil.is_int(max_retries) or max_retries <= 0:
            err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid max_retries"
            LogUtil.error(err)
            raise ValueError(err)

        #
        base_backoff = 2  # 指数退避基数秒
        max_backoff = 300  # 最大退避时间秒

        with get_session() as session:
            with session.begin():  # 自动提交/回滚的事务管理
                # 锁定行，避免并发修改 attempts
                row = session.execute(
                    text("SELECT attempts FROM jobs WHERE id = :job_id FOR UPDATE"),
                    {"job_id": job_id},
                ).first()

                if not row:
                    #   根据 id 没有找到记录，下面的 SQL 也无法执行
                    return False

                attempts = row[0]
                if attempts >= max_retries:
                    # 超过最大重试次数，标记为 failed
                    row = session.execute(
                        text(
                            """
                            UPDATE jobs 
                                SET status = :failed, 
                                error = :err, 
                                finished_at = now()
                            WHERE id = :job_id AND ( locked_by = :worker_tag OR lease_until <= now() )  -- 💚: 支持抢占过期任务
                            RETURNING id
                            """
                        ),
                        {
                            "failed": EnumJobStatus.failed.value,
                            "err": error_text,
                            "job_id": job_id,
                            "worker_tag": worker_tag,
                        },
                    ).first()
                    #
                    err = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: ♦️ task #{ job_id } locked by worker[{ worker_tag }] was marked as failed, err={ error_text }"
                    LogUtil.error(err)
                    #
                    return row is not None

                else:
                    #   计算指数退避时间
                    #   ** 是幂运算符，2 ** attempts 的意思是 2 的 attempts 次方
                    backoff = min((2**attempts) * base_backoff, max_backoff)

                    #   重置锁，并延迟下次运行
                    #   获取任务的时候要求 run_at < NOW()，这里将 run_at 设置在未来的时间，就是要求任务延迟执行
                    # SET lease_until = now() + (:lease_sec * interval '1 second')
                    row = session.execute(
                        text(
                            """
                            UPDATE jobs
                            SET status = :queued,
                                run_at = now() + (:backoff * interval '1 second'),  -- 未来的时间再执行
                                locked_by = NULL,
                                locked_at = NULL,
                                lease_until = NULL,
                                error = :err,
                                attempts = attempts + 1
                            WHERE id = :job_id AND 
                                ( locked_by = :worker_tag OR lease_until <= now() )   -- 💚: 支持抢占过期任务
                            RETURNING id
                            """
                        ),
                        {
                            "queued": EnumJobStatus.queued.value,
                            "backoff": backoff,
                            "err": error_text,
                            "job_id": job_id,
                            "worker_tag": worker_tag,
                        },
                    ).first()
                    #
                    return row is not None
