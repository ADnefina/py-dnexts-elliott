# api/compute_api.py
from fastapi import APIRouter
from enums.controls.enum_compute_command_type import EnumComputeCommandType
from services.data.pg_compute_command_service import PgComputeCommandService
from services.data.pg_compute_status_service import PgComputeStatusService

router = APIRouter()

cmd_svc = PgComputeCommandService()
status_svc = PgComputeStatusService()


# 添加命令
@router.post("/api/compute/command")
def add_command(command_type: EnumComputeCommandType, payload: dict = None):
    cmd_id = cmd_svc.add_command(command_type, payload)
    return {"command_id": cmd_id}


# 获取未消费命令
@router.get("/api/compute/commands/pending")
def get_pending_commands():
    cmds = cmd_svc.get_pending_commands()
    return [
        dict(id=c.id, command_type=c.command_type, payload=c.payload, status=c.status, created_at=c.created_at) for c in cmds
    ]


# 查询当前计算状态
@router.get("/api/compute/state")
def get_compute_state():
    state = status_svc.get_state()
    return dict(
        status=state.status,
        is_computing=state.is_computing,
        last_started_at=state.started_at,
        last_finished_at=state.finished_at,
        wave_count=state.wave_count,
        updated_at=state.updated_at,
    )
