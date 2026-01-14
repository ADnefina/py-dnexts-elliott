# services/pg_compute_status_service.py
from datetime import datetime, timezone
from sqlalchemy import select, text
from database import get_session
from entities.compute_status import ComputeStatus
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
                stmt = select(ComputeStatus).limit(1)
                status = session.execute(stmt).scalars().first()
                if not status:
                    # 不存在则创建
                    status = ComputeStatus(
                        status=EnumComputeStatus.unknown,
                    )
                    session.add(status)
                    session.flush()  # INSERT，拿到 id
                    session.refresh(status)  # ⭐ 从数据库重新加载整行

                # 在 session 内 materialize
                new_status = ComputeStatus(
                    status=status.status,
                    started_at=status.started_at,
                    finished_at=status.finished_at,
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

                state.status = EnumComputeStatus.running
                state.started_at = datetime.now(timezone.utc)
                return True

    def mark_finished(self) -> bool:
        with get_session() as session:
            with session.begin():
                state = session.scalars(select(ComputeStatus).limit(1)).first()
                if not state:
                    return False

                state.status = EnumComputeStatus.idle
                state.started_at = datetime.now(timezone.utc)
                return True

    def reset(self) -> bool:
        with get_session() as session:
            with session.begin():
                state = session.scalars(select(ComputeStatus).limit(1)).first()
                if not state:
                    return False

                state.status = EnumComputeStatus.idle
                return True
