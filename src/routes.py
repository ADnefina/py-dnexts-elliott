# main.py
from fastapi import FastAPI
from controllers import compute_command_controller


app = FastAPI()

#
#   routers
#
app.include_router(compute_command_controller.router, prefix="/control_event", tags=["control event"])
app.include_router(
    compute_command_controller.router,
    prefix="/ana/candidates",
    tags=["analysis candidates"],
)
