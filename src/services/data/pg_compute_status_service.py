# services/pg_compute_status_service.py
from datetime import datetime, timezone
from sqlalchemy import select, text
from database import get_session
from entities.compute_status import ComputeStatus
from entities.compute_status_logs import ComputeStatusLog
from enums.controls.enum_compute_status import EnumComputeStatus


class PgComputeStatusService:

    #
    #   删除所有记录
    #
    def clear_all(self) -> int:
        """
        Returns:
            删除的行数
        """
        with get_session() as session:
            with session.begin():  # 自动事务管理
                res = session.execute(text("DELETE FROM compute_status;"))
                return res.rowcount

    def get_state(self) -> ComputeStatus:
        new_status = None
        with get_session() as session:
            with session.begin():
                status = session.execute(select(ComputeStatus).limit(1)).scalars().first()
                if not status:
                    # 不存在则创建
                    now = datetime.now(timezone.utc)
                    status = ComputeStatus(
                        status=EnumComputeStatus.unknown,
                        status_since=now,
                    )
                    session.add(status)
                    session.flush()  # INSERT，拿到 id
                    session.refresh(status)  # ⭐ 从数据库重新加载整行

                    session.add(
                        ComputeStatusLog(
                            compute_status_id=status.id,
                            from_status=None,
                            to_status=status.status,
                            reason="init",
                        )
                    )

                # 在 session 内 materialize
                new_status = ComputeStatus(
                    status=status.status,
                    status_since=status.status_since,
                )
                new_status.id = status.id
                new_status.created_at = status.created_at
                new_status.updated_at = status.updated_at
        #
        return new_status

    def mark_started(self) -> bool:
        with get_session() as session:
            with session.begin():
                state = session.scalars(select(ComputeStatus).limit(1)).first()
                if not state:
                    return False

                #   修改状态
                from_status = state.status
                to_status = EnumComputeStatus.running

                #   记录日志
                self._log_status(
                    session=session,
                    compute_status_id=state.id,
                    from_status=from_status,
                    to_status=to_status,
                    reason="compute started",
                )

                #   更新快照
                state.status = to_status
                state.status_since = datetime.now(timezone.utc)

                return True

    def mark_finished(self) -> bool:
        with get_session() as session:
            with session.begin():
                state = session.scalars(select(ComputeStatus).limit(1)).first()
                if not state:
                    return False

                #   修改状态
                from_status = state.status
                to_status = EnumComputeStatus.idle

                #   记录日志
                self._log_status(
                    session=session,
                    compute_status_id=state.id,
                    from_status=from_status,
                    to_status=to_status,
                    reason="compute finished",
                )

                #   更新快照
                state.status = to_status
                state.status_since = datetime.now(timezone.utc)

                return True

    def reset(self) -> bool:
        with get_session() as session:
            with session.begin():
                state = session.scalars(select(ComputeStatus).limit(1)).first()
                if not state:
                    return False

                #   修改状态
                from_status = state.status
                to_status = EnumComputeStatus.idle

                #   记录日志
                self._log_status(
                    session=session,
                    compute_status_id=state.id,
                    from_status=from_status,
                    to_status=to_status,
                    reason="manual reset",
                )

                #   更新快照
                state.status = to_status
                state.status_since = datetime.now(timezone.utc)

                return True

    def _log_status(
        self,
        session,
        compute_status_id: int,
        from_status: EnumComputeStatus,
        to_status: EnumComputeStatus,
        reason: str | None = None,
    ) -> None:
        if from_status == to_status:
            return

        #   写日志
        session.add(
            ComputeStatusLog(
                compute_status_id=compute_status_id,
                from_status=from_status,
                to_status=to_status,
                reason=reason,
            )
        )
