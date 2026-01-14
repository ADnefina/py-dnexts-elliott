from fastapi import APIRouter, Depends, HTTPException
from models.rest.rest_base_model import IdRead
from models.rest.rest_ana_job_model import (
    RequestAnaJobList,
    ResponseAnaJobItem,
    ResponseAnaJobList,
)
from services.compute_status_service import AnaJobService
from services.data.pg_compute_status_service import PgComputeStatusService

router = APIRouter()


def get_pg_compute_status_service() -> PgComputeStatusService:
    return PgComputeStatusService()


def get_compute_status_service(
    pg_compute_status_service: PgComputeStatusService = Depends(get_pg_compute_status_service),
) -> AnaJobService:
    return ComputeStatusService(pg_compute_status_service=pg_compute_status_service)


#
#   controllers
#
@router.post("/", response_model=ResponseAnaJobList)
def get_job_list(
    request_analysis_job_list: RequestAnaJobList,
    service: AnaJobService = Depends(get_compute_status_service),
):
    try:
        return service.get_jobs_by_page(request_analysis_job_list=request_analysis_job_list)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Value error: {str(e)}")
    except Exception as e:
        import traceback, sys

        print("ERROR:", e)
        traceback.print_exc()

        # # 关键调试
        # if "isinstance" in str(e):
        #     print("DEBUG isinstance arg2:", repr(arg2), type(arg2))

        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")


@router.get("/{ana_job_id}", response_model=ResponseAnaJobItem)
def get_job(ana_job_id: int, service: AnaJobService = Depends(get_compute_status_service)):
    try:
        ana_job = service.get_job_by_id(id=ana_job_id)
        if not ana_job:
            raise HTTPException(status_code=404, detail="ana job not found")
        return ana_job
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Value error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")
