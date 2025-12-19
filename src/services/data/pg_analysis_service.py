# db_queue.py
from typing import Optional, Tuple

from sqlalchemy import select, text

from database import get_session
from entities.analysis_candidates import AnalysisCandidates
from entities.analysis_jobs import AnalysisJobs

from enums.enum_check_type import EnumCheckType, is_valid_enum_check_type, to_enum_check_type
from enums.enum_timeframe import get_enum_timeframe_value
from enums.enum_wave_type import EnumWaveType, is_valid_enum_wave_type, to_enum_wave_type
from models.detect_result import DetectResult
from models.elliott_wave import ElliottWave
from models.job_payload import JobPayload
from options.wave_option import WaveOption
from utils.datetime_util import DatetimeUtil
from utils.log_util import LogUtil
from utils.sys_util import SysUtil
from utils.type_util import TypeUtil


class PgAnalysisService:
    def __init__(self):
        pass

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
                res_analysis_candidates = session.execute(text("DELETE FROM analysis_candidates;"))
                res_analysis_jobs = session.execute(text("DELETE FROM analysis_jobs;"))
                return res_analysis_jobs.rowcount + res_analysis_candidates.rowcount

    #
    #   create job
    #
    def create_job_placeholder(
        self,
        parent_candidate_id: int = None,
        payload: JobPayload = None,
    ) -> Tuple[Optional[str], int]:
        """
        Params:
            payload  -
        Returns:
            error, id
        """
        method_name = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() }"
        if parent_candidate_id is not None:
            if not TypeUtil.is_int(parent_candidate_id) or parent_candidate_id <= 0:
                msg = f"{ method_name } :: invalid parent_candidate_id={ parent_candidate_id }"
                return msg, -1
        if not isinstance(payload, JobPayload):
            msg = f"{ method_name } :: invalid payload={ payload }"
            return msg, -1
        if (err := payload.validate()) is not None:
            msg = f"{ method_name } :: failed to validate payload={ payload }, err={ err }"
            return msg, -1
        if not DatetimeUtil.is_valid_millisecond_timestamp(payload.timestamp_start):
            msg = f"{ method_name } :: invalid payload.timestamp_start={ payload.timestamp_start }"
            return msg, -1
        if not DatetimeUtil.is_valid_millisecond_timestamp(payload.timestamp_end):
            msg = f"{ method_name } :: invalid payload.timestamp_end={ payload.timestamp_end }"
            return msg, -1

        #   格式化成 UTC 时区的字符串形式
        timestamp_start_str = DatetimeUtil.format_utc_timestamp(timestamp=payload.timestamp_start)
        timestamp_end_str = DatetimeUtil.format_utc_timestamp(timestamp=payload.timestamp_end)

        target_wave_type = to_enum_wave_type(payload.wave_type)
        with get_session() as session:
            with session.begin():  # 自动事务管理
                res = session.execute(
                    text(
                        """
                        INSERT INTO analysis_jobs 
                            ( parent_candidate_id,   pair,  exchange,  timeframe,  timestamp_start,  timestamp_end,  timestamp_start_str,  timestamp_end_str, target_wave_type, payload )
                        VALUES 
                            ( :parent_candidate_id, :pair, :exchange, :timeframe, :timestamp_start, :timestamp_end, :timestamp_start_str, :timestamp_end_str, :target_wave_type, CAST(:payload AS jsonb) )
                        ON CONFLICT 
                            ( pair, exchange, timeframe, timestamp_start, timestamp_end, target_wave_type )
                        DO UPDATE SET pair = EXCLUDED.pair  -- 💚 并不实际修改数据
                        RETURNING id                            -- 💚 无论是否有冲突，都会返回 id
                        """
                    ),
                    {
                        "parent_candidate_id": parent_candidate_id,
                        "pair": payload.pair.strip().lower(),
                        "exchange": payload.exchange.strip().lower(),
                        "timeframe": get_enum_timeframe_value(payload.timeframe),
                        "timestamp_start": int(payload.timestamp_start),
                        "timestamp_end": int(payload.timestamp_end),
                        "timestamp_start_str": timestamp_start_str,
                        "timestamp_end_str": timestamp_end_str,
                        "target_wave_type": target_wave_type,
                        "payload": payload.to_json(),
                    },
                )
                row = res.first()
                if row:
                    return None, row[0]

        return f"{ method_name } :: unknown error", -1

    def update_job_result(
        self,
        id: int,
        result: DetectResult = None,
    ) -> Tuple[Optional[str], int]:
        """
        Returns:
            err, affected_rows
        """
        method_name = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() }"
        if result is not None:
            if not isinstance(result, DetectResult):
                msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid result={ result }"
                return msg, -1

        #
        #   从 result 中提取 wave_type、wave_count
        #
        wave_type: EnumWaveType = None
        wave_count: int = 0
        if isinstance(result, DetectResult) and isinstance(result.elliott_wave_set, set):
            elliott_wave: ElliottWave
            for elliott_wave in result.elliott_wave_set:
                if is_valid_enum_wave_type(elliott_wave.wave_type):
                    wave_type = to_enum_wave_type(elliott_wave.wave_type)
                    break
            wave_count = len(result.elliott_wave_set)

        #
        analysis_job: AnalysisJobs = self.get_job_by_id(id=id)
        if analysis_job is None:
            msg = f"{ method_name } :: analysis_job not found by id={ id }"
            return msg, -1

        #
        with get_session() as session:
            with session.begin():
                res = session.execute(
                    text(
                        """
                        UPDATE analysis_jobs
                        SET result = CAST(:result AS jsonb),
                            wave_type = :wave_type,
                            wave_count = :wave_count
                        WHERE id = :id
                        """
                    ),
                    {
                        "result": result.to_json() if result is not None else None,  # nullable
                        "wave_type": wave_type,
                        "wave_count": wave_count,
                        "id": id,
                    },
                )
                affected_rows = res.rowcount
                return None, affected_rows

        return f"{ method_name } :: unknown error", -1

    #
    #   更新 error
    #
    def update_job_error(
        self,
        id: int,
        error: str,
    ) -> Tuple[Optional[str], int]:
        """
        根据 id 更新 error 字段

        Args:
            id: 记录 ID
            error: 错误信息

        Returns:
            是否更新成功
        """
        method_name = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() }"
        if not TypeUtil.is_int(id):
            msg = f"{ method_name } :: invalid id={ id }"
            return msg, -1

        if error is not None:
            if not isinstance(error, str):
                msg = f"{ method_name } :: invalid error={ error }"
                return msg, -1

        #
        analysis_job: AnalysisJobs = self.get_job_by_id(id=id)
        if analysis_job is None:
            msg = f"{ method_name } :: analysis_job not found by id={ id }"
            return msg, -1

        with get_session() as session:
            with session.begin():
                res = session.execute(
                    text(
                        """
                        UPDATE analysis_jobs
                        SET error = :error
                        WHERE id = :id
                        """
                    ),
                    {"id": id, "error": error},
                )
                affected_rows = res.rowcount
                return None, affected_rows

        return f"{ method_name } :: unknown error", -1

    #
    #   创建一个无结果的 candidate
    #
    def create_candidate_placeholder(
        self,
        ana_job_id: int,
        wave_option: WaveOption,
    ) -> Tuple[Optional[str], int]:
        method_name = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() }"
        if not TypeUtil.is_int(ana_job_id):
            msg = f"{ method_name } :: invalid ana_job_id={ ana_job_id }"
            return msg, -1
        if not isinstance(wave_option, WaveOption):
            msg = f"{ method_name } :: invalid wave_option={ wave_option }"
            return msg, -1
        if not TypeUtil.is_non_empty_str(wave_option.string_values):
            msg = f"{ method_name } :: empty wave_option={ wave_option }"
            return msg, -1

        with get_session() as session:
            with session.begin():  # 自动事务管理
                res = session.execute(
                    text(
                        """
                        INSERT INTO analysis_candidates 
                            ( ana_job_id,   wave_option )
                        VALUES 
                            ( :ana_job_id, :wave_option )
                        ON CONFLICT 
                            ( ana_job_id, wave_option )
                        DO UPDATE SET ana_job_id = EXCLUDED.ana_job_id  -- 💚 并不实际修改数据
                        RETURNING id                            -- 💚 无论是否有冲突，都会返回 id
                        """
                    ),
                    {
                        "ana_job_id": ana_job_id,
                        "wave_option": wave_option.string_values,
                    },
                )
                row = res.first()
                if row:
                    return None, row[0]

        return f"{ method_name } :: unknown error", -1

    def update_candidate_results(
        self,
        id: int,
        elliott_wave: ElliottWave = None,
        error_type: EnumCheckType = None,
        error_desc: str = None,
    ) -> Tuple[Optional[str], int]:
        """
        Returns:
            err, affected_rows
        """
        method_name = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() }"
        if elliott_wave is not None:
            if not isinstance(elliott_wave, ElliottWave):
                msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid elliott_wave"
                return msg, -1
        if error_type is not None:
            if not is_valid_enum_check_type(error_type):
                msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid error_type={ error_type }"
                return msg, -1
        if error_desc is not None:
            if not isinstance(error_desc, str):
                msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid error_desc={ error_desc }"
                return msg, -1

        # candidate
        analysis_candidate: AnalysisCandidates = self.get_candidate_by_id(id=id)
        if analysis_candidate is None:
            msg = f"{ method_name } :: analysis_candidate not found by id={ id }"
            return msg, -1

        #
        error_type = to_enum_check_type(error_type)
        with get_session() as session:
            with session.begin():
                res = session.execute(
                    text(
                        """
                        UPDATE analysis_candidates
                        SET elliott_wave = CAST(:elliott_wave AS jsonb),
                            error_type = :error_type,
                            error_desc = :error_desc
                        WHERE id = :id
                        """
                    ),
                    {
                        "elliott_wave": elliott_wave.to_json() if elliott_wave is not None else None,  # nullable
                        "error_type": error_type,
                        "error_desc": error_desc,
                        "id": id,
                    },
                )
                affected_rows = res.rowcount
                return None, affected_rows

        return f"{ method_name } :: unknown error", -1

    #
    #   完整地保存 candidate_item
    #
    def save_candidate_item(
        self,
        ana_job_id: int,
        wave_option: WaveOption,
        elliott_wave: ElliottWave = None,
        error_type: EnumCheckType = None,
        error_desc: str = None,
    ) -> Tuple[Optional[str], int]:
        method_name = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() }"
        if not TypeUtil.is_int(ana_job_id):
            msg = f"{ method_name } :: invalid ana_job_id={ ana_job_id }"
            return msg, -1
        if not isinstance(wave_option, WaveOption):
            msg = f"{ method_name } :: invalid wave_option={ wave_option }"
            return msg, -1
        if not TypeUtil.is_non_empty_str(wave_option.string_values):
            msg = f"{ method_name } :: empty wave_option={ wave_option }"
            return msg, -1

        if elliott_wave is not None:
            if not isinstance(elliott_wave, ElliottWave):
                msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid elliott_wave"
                return msg, -1
        if error_type is not None:
            if not is_valid_enum_check_type(error_type):
                msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid error_type={ error_type }"
                return msg, -1
        if error_desc is not None:
            if not isinstance(error_desc, str):
                msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid error_desc={ error_desc }"
                return msg, -1

        error_type = to_enum_check_type(error_type)
        with get_session() as session:
            with session.begin():  # 自动事务管理
                res = session.execute(
                    text(
                        """
                        INSERT INTO analysis_candidates 
                            ( ana_job_id,   wave_option, elliott_wave,                  error_type, error_desc )
                        VALUES 
                            ( :ana_job_id, :wave_option, CAST(:elliott_wave AS jsonb), :error_type, :error_desc )
                        ON CONFLICT 
                            ( ana_job_id, wave_option )
                        DO UPDATE SET ana_job_id = EXCLUDED.ana_job_id  -- 💚 并不实际修改数据
                        RETURNING id                            -- 💚 无论是否有冲突，都会返回 id
                        """
                    ),
                    {
                        "ana_job_id": ana_job_id,
                        "wave_option": wave_option.string_values,
                        "elliott_wave": elliott_wave.to_json() if elliott_wave is not None else None,  # nullable
                        "error_type": error_type,
                        "error_desc": error_desc,
                    },
                )
                row = res.first()
                if row:
                    return None, row[0]

        return f"{ method_name } :: unknown error", -1

    #
    #   根据 id 获取完整记录
    #
    def get_job_by_id(self, id: int) -> Optional[AnalysisJobs]:
        """
        根据 id 查询完整记录

        Args:
            id: 记录 ID

        Returns:
            TradingStatus 或 None
        """
        method_name = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() }"
        if not TypeUtil.is_int(id) or id <= 0:
            msg = f"{ method_name } :: invalid id={ id }"
            LogUtil.error(msg)
            raise ValueError(msg)

        with get_session() as session:
            stmt = select(AnalysisJobs).where(AnalysisJobs.id == id)
            row = session.execute(stmt).scalars().first()  # .scalars() 返回 ORM 映射对象
            if row:
                # row 会自动映射为 AnalysisJobs
                return row
        #
        return None

    def get_candidate_by_id(self, id: int) -> Optional[AnalysisCandidates]:
        method_name = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() }"
        if not TypeUtil.is_int(id) or id <= 0:
            msg = f"{ method_name } :: invalid id={ id }"
            LogUtil.error(msg)
            raise ValueError(msg)

        with get_session() as session:
            stmt = select(AnalysisCandidates).where(AnalysisCandidates.id == id)
            row = session.execute(stmt).scalars().first()  # .scalars() 返回 ORM 映射对象
            if row:
                # row 会自动映射为 AnalysisCandidates
                return row
        #
        return None
