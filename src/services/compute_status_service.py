from typing import List, Optional
from entities.analysis_jobs import AnalysisJobs
from models.rest.rest_ana_job_model import (
    RequestAnaJobList,
    ResponseAnaJobItem,
    ResponseAnaJobList,
)
from services.data.pg_compute_status_service import PgComputeStatusService
from utils.sys_util import SysUtil


class ComputeStatusService:

    def __init__(self, pg_compute_status_service: PgComputeStatusService):
        method_name = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() }"
        self.pg_compute_status_service = pg_compute_status_service

    def get_jobs_by_page(self, request_analysis_job_list: RequestAnaJobList) -> ResponseAnaJobList:

        total, jobs = self.pg_compute_status_service.get_jobs_by_page(
            pair=request_analysis_job_list.pair,
            exchange=request_analysis_job_list.exchange,
            timeframe=request_analysis_job_list.timeframe,
            parent_job_id=request_analysis_job_list.parent_job_id,
            page=request_analysis_job_list.page,
            page_size=request_analysis_job_list.page_size,
        )
        job_list: List[ResponseAnaJobItem] = []
        if total > 0:
            for analysis_job in jobs:
                job_item = self.to_response_ana_job_item(analysis_job=analysis_job)
                if job_item:
                    job_list.append(job_item)

        return ResponseAnaJobList(
            total=total,
            list=job_list,
        )

    def get_job_by_id(self, id: int) -> Optional[ResponseAnaJobItem]:
        analysis_job = self.pg_compute_status_service.get_job_by_id(
            id=id,
        )
        if analysis_job:
            return self.to_response_ana_job_item(analysis_job=analysis_job)

        return None

    #
    def to_response_ana_job_item(
        self,
        analysis_job: Optional[AnalysisJobs],
    ) -> Optional[ResponseAnaJobItem]:
        if analysis_job:
            return ResponseAnaJobItem(
                id=analysis_job.id,
                pair=analysis_job.pair,
                exchange=analysis_job.exchange,
                timeframe=analysis_job.timeframe,
                # timestamp
                timestamp_start=analysis_job.timestamp_start,
                timestamp_end=analysis_job.timestamp_end,
                timestamp_start_str=analysis_job.timestamp_start_str,
                timestamp_end_str=analysis_job.timestamp_end_str,
                #   检测目标
                target_wave_type=analysis_job.target_wave_type,
                #   计数
                child_count=analysis_job.child_count,  #   子任务计数器
                candidate_count=analysis_job.candidate_count,  #   候选计数器
                #   父节点
                parent_job_id=analysis_job.parent_job_id,
                parent_candidate_id=analysis_job.parent_candidate_id,
                #   市场方向
                market_trend=analysis_job.market_trend,
                wave_type=analysis_job.wave_type,
                wave_count=analysis_job.wave_count,
                #
                payload=(analysis_job.payload.to_json() if analysis_job.payload else None),
                result=analysis_job.result.to_json() if analysis_job.result else None,
                error=analysis_job.error,
                #
                created_at=analysis_job.created_at,
                updated_at=analysis_job.updated_at,
            )

        return None
