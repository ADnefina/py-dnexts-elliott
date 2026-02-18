# services/pg_compute_command_service.py
from typing import Optional, List
from datetime import datetime
from sqlalchemy import select, update
from database import get_session
from entities.compute_commands import ComputeCommands
from enums.controls.enum_compute_command_status import EnumComputeCommandStatus
from enums.controls.enum_compute_command_type import EnumComputeCommandType


class PgComputeCommandService:

    def add_command(self, command_type: EnumComputeCommandType, payload: dict = None) -> int:
        payload = payload or {}
        with get_session() as session:
            cmd = ComputeCommands(
                command_type=command_type,
                payload=payload,
                status=EnumComputeCommandStatus.pending,
            )
            session.add(cmd)
            session.commit()
            return cmd.id

    def get_pending_commands(self, limit: int = 100) -> List[ComputeCommands]:
        with get_session() as session:
            stmt = (
                select(ComputeCommands)
                .where(ComputeCommands.status == EnumComputeCommandStatus.pending)
                .order_by(ComputeCommands.created_at)
                .limit(limit)
            )
            return session.execute(stmt).scalars().all()

    def mark_consumed(self, command_id: int) -> bool:
        with get_session() as session:
            stmt = (
                update(ComputeCommands)
                .where(ComputeCommands.id == command_id)
                .values(status=EnumComputeCommandStatus.consumed, consumed_at=datetime.utcnow())
            )
            res = session.execute(stmt)
            session.commit()
            return res.rowcount > 0
