import json
from typing import List, Optional, Tuple

from sqlalchemy import select, text

from database import get_session
from entities.analysis_candidates import AnalysisCandidates
from entities.analysis_jobs import AnalysisJobs

from dnextsutils.enums import (
    DNextsEnumCheckType,
    is_valid_dnexts_enum_check_type,
    is_valid_dnexts_enum_check_type_list,
    to_dnexts_enum_check_type,
)
from dnextsutils.enums import get_dnexts_enum_timeframe_value
from dnextsutils.enums import DNextsEnumWaveType, is_valid_dnexts_enum_wave_type, to_dnexts_enum_wave_type
from models.detect_result import DetectResult
from models.elliott_wave import ElliottWave
from models.job_payload import JobPayload
from options.wave_option import WaveOption
from dnextsutils.utils import DNextsDatetimeUtil
from dnextsutils.utils import DNextsLogUtil
from dnextsutils.utils import DNextsSysUtil
from dnextsutils.utils import DNextsTypeUtil
from utils.job_cache_key_util import JobCacheKeyUtil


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
        payload: JobPayload = None,
    ) -> Tuple[Optional[str], int]:
        """
        Params:
            payload  -
        Returns:
            error, id
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not isinstance(payload, JobPayload):
            msg = f"{ method_name } :: invalid payload={ payload }"
            return msg, -1
        if (err := payload.validate()) is not None:
            msg = f"{ method_name } :: failed to validate payload={ payload }, err={ err }"
            return msg, -1
        if not DNextsDatetimeUtil.is_valid_millisecond_timestamp(payload.timestamp_start):
            msg = f"{ method_name } :: invalid payload.timestamp_start={ payload.timestamp_start }"
            return msg, -1
        if not DNextsDatetimeUtil.is_valid_millisecond_timestamp(payload.timestamp_end):
            msg = f"{ method_name } :: invalid payload.timestamp_end={ payload.timestamp_end }"
            return msg, -1

        #   格式化成 UTC 时区的字符串形式
        timestamp_start_str = DNextsDatetimeUtil.format_utc_timestamp(timestamp=payload.timestamp_start)
        timestamp_end_str = DNextsDatetimeUtil.format_utc_timestamp(timestamp=payload.timestamp_end)

        target_wave_type = to_dnexts_enum_wave_type(payload.wave_type)

        #   build job_cache_key
        job_cache_key = JobCacheKeyUtil.build(payload)

        with get_session() as session:
            with session.begin():  # 自动事务管理
                res = session.execute(
                    text(
                        """
                        INSERT INTO analysis_jobs 
                            ( parent_job_id,   parent_candidate_id,   pair,  exchange,  timeframe,  timestamp_start,  timestamp_end,  timestamp_start_str,  timestamp_end_str, target_wave_type, job_cache_key,  payload )
                        VALUES 
                            ( :parent_job_id, :parent_candidate_id, :pair, :exchange, :timeframe, :timestamp_start, :timestamp_end, :timestamp_start_str, :timestamp_end_str, :target_wave_type, :job_cache_key, CAST(:payload AS jsonb) )
                        ON CONFLICT 
                            ( job_cache_key )
                        DO UPDATE SET 
                            job_cache_key = EXCLUDED.job_cache_key
                        RETURNING id                            -- 💚 无论是否有冲突，都会返回 id
                        """
                    ),
                    {
                        "parent_job_id": payload.parent_job_id,
                        "parent_candidate_id": payload.parent_candidate_id,
                        "pair": payload.pair.strip().lower(),
                        "exchange": payload.exchange.strip().lower(),
                        "timeframe": get_dnexts_enum_timeframe_value(payload.timeframe),
                        "timestamp_start": int(payload.timestamp_start),
                        "timestamp_end": int(payload.timestamp_end),
                        "timestamp_start_str": timestamp_start_str,
                        "timestamp_end_str": timestamp_end_str,
                        "target_wave_type": target_wave_type,
                        "job_cache_key": job_cache_key,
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
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if result is not None:
            if not isinstance(result, DetectResult):
                msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid result={ result }"
                return msg, -1

        #
        #   从 result 中提取 wave_type、wave_count
        #
        wave_type: DNextsEnumWaveType = None
        wave_count: int = 0
        if isinstance(result, DetectResult) and isinstance(result.elliott_wave_set, set):
            elliott_wave: ElliottWave
            for elliott_wave in result.elliott_wave_set:
                if is_valid_dnexts_enum_wave_type(elliott_wave.wave_type):
                    wave_type = to_dnexts_enum_wave_type(elliott_wave.wave_type)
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
                        "result": result.to_storage_json() if result is not None else None,  # nullable
                        "wave_type": wave_type,
                        "wave_count": wave_count,
                        "id": id,
                    },
                )
                affected_rows = res.rowcount
                return None, affected_rows

        return f"{ method_name } :: unknown error", -1

    def update_job_current_state(
        self,
        id: int,
        current_result: DetectResult = None,
        current_passed: List[DNextsEnumCheckType] = None,
    ) -> Tuple[Optional[str], int]:
        """
        用于更新当前timeframe的波浪计算结果，不考虑下钻

        Returns:
            err, affected_rows
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if current_result is not None:
            if not isinstance(current_result, DetectResult):
                msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid current_result={ current_result }"
                return msg, -1
        if current_passed is not None:
            if not is_valid_dnexts_enum_check_type_list(current_passed):
                msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid current_passed={ current_passed }"
                return msg, -1

        #
        #   从 result 中提取 wave_type、wave_count
        #
        current_wave_type: DNextsEnumWaveType = None
        current_wave_count: int = 0
        if isinstance(current_result, DetectResult) and isinstance(current_result.elliott_wave_set, set):
            elliott_wave: ElliottWave
            for elliott_wave in current_result.elliott_wave_set:
                if is_valid_dnexts_enum_wave_type(elliott_wave.wave_type):
                    current_wave_type = to_dnexts_enum_wave_type(elliott_wave.wave_type)
                    break
            current_wave_count = len(current_result.elliott_wave_set)

        #
        analysis_job: AnalysisJobs = self.get_job_by_id(id=id)
        if analysis_job is None:
            msg = f"{ method_name } :: analysis_job not found by id={ id }"
            return msg, -1

        #
        current_passed_json = json.dumps([])  # 默认值 [] 表示“已计算但无通过项”
        if current_passed is not None:
            current_passed_json = json.dumps([to_dnexts_enum_check_type(x).value for x in current_passed])

        with get_session() as session:
            with session.begin():
                res = session.execute(
                    text(
                        """
                        UPDATE analysis_jobs
                        SET current_result = CAST(:current_result AS jsonb),
                            current_wave_type = :current_wave_type,
                            current_wave_count = :current_wave_count,
                            current_passed = CAST(:current_passed AS jsonb)
                        WHERE id = :id
                        """
                    ),
                    {
                        "current_result": current_result.to_storage_json() if current_result is not None else None,  # nullable
                        "current_wave_type": current_wave_type,
                        "current_wave_count": current_wave_count,
                        "current_passed": current_passed_json,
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
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_int(id):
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
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_int(ana_job_id):
            msg = f"{ method_name } :: invalid ana_job_id={ ana_job_id }"
            return msg, -1
        if not isinstance(wave_option, WaveOption):
            msg = f"{ method_name } :: invalid wave_option={ wave_option }"
            return msg, -1
        if not DNextsTypeUtil.is_non_empty_str(wave_option.string_values):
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
        error_type: DNextsEnumCheckType = None,
        error_desc: str = None,
    ) -> Tuple[Optional[str], int]:
        """
        Returns:
            err, affected_rows
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if elliott_wave is not None:
            if not isinstance(elliott_wave, ElliottWave):
                msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid elliott_wave"
                return msg, -1
        if error_type is not None:
            if not is_valid_dnexts_enum_check_type(error_type):
                msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid error_type={ error_type }"
                return msg, -1
        if error_desc is not None:
            if not isinstance(error_desc, str):
                msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid error_desc={ error_desc }"
                return msg, -1

        # candidate
        analysis_candidate: AnalysisCandidates = self.get_candidate_by_id(id=id)
        if analysis_candidate is None:
            msg = f"{ method_name } :: analysis_candidate not found by id={ id }"
            return msg, -1

        #
        error_type = to_dnexts_enum_check_type(error_type)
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
                        "elliott_wave": elliott_wave.to_storage_json() if elliott_wave is not None else None,  # nullable
                        "error_type": error_type,
                        "error_desc": error_desc,
                        "id": id,
                    },
                )
                affected_rows = res.rowcount
                return None, affected_rows

        return f"{ method_name } :: unknown error", -1

    #
    #   批量创建无结果的 candidate
    #
    def bulk_create_candidate_placeholders(
        self,
        ana_job_id: int,
        wave_options: list[WaveOption],
        page_size: int = 1000,
    ) -> Tuple[Optional[str], dict]:
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"

        if not DNextsTypeUtil.is_int(ana_job_id):
            return f"{ method_name } :: invalid ana_job_id={ ana_job_id }", {}

        if not isinstance(wave_options, list):
            return f"{ method_name } :: invalid wave_options={ wave_options }", {}

        if not DNextsTypeUtil.is_int(page_size) or page_size <= 0:
            return f"{ method_name } :: invalid page_size={ page_size }", {}

        if len(wave_options) == 0:
            return None, {}

        unique_wave_option_values = []
        seen_wave_options = set()

        for wave_option in wave_options:
            if not isinstance(wave_option, WaveOption):
                return f"{ method_name } :: invalid wave_option={ wave_option }", {}

            wave_option_value = wave_option.string_values
            if not DNextsTypeUtil.is_non_empty_str(wave_option_value):
                return f"{ method_name } :: empty wave_option={ wave_option }", {}

            if wave_option_value in seen_wave_options:
                continue

            seen_wave_options.add(wave_option_value)
            unique_wave_option_values.append(wave_option_value)

        if len(unique_wave_option_values) == 0:
            return None, {}

        candidate_id_map = {}

        with get_session() as session:
            with session.begin():
                for offset in range(0, len(unique_wave_option_values), page_size):
                    chunk = unique_wave_option_values[offset : offset + page_size]

                    values_sql = []
                    params = {}

                    for i, wave_option_value in enumerate(chunk):
                        values_sql.append(f"(:ana_job_id_{i}, :wave_option_{i})")
                        params[f"ana_job_id_{i}"] = ana_job_id
                        params[f"wave_option_{i}"] = wave_option_value

                    sql = f"""
                        INSERT INTO analysis_candidates
                            (ana_job_id, wave_option)
                        VALUES
                            {", ".join(values_sql)}
                        ON CONFLICT
                            (ana_job_id, wave_option)
                        DO UPDATE SET
                            ana_job_id = EXCLUDED.ana_job_id
                        RETURNING id, wave_option
                    """

                    result = session.execute(text(sql), params)
                    rows = result.fetchall()

                    for row in rows:
                        candidate_id_map[row.wave_option] = int(row.id)

        if len(candidate_id_map) != len(unique_wave_option_values):
            return (
                f"{ method_name } :: candidate_id_map size mismatch, "
                f"expected={ len(unique_wave_option_values) }, actual={ len(candidate_id_map) }",
                {},
            )

        return None, candidate_id_map

    #
    #   批量插入 candidate results
    #
    def bulk_upsert_candidate_results(
        self,
        ana_job_id: int,
        candidate_items: list[dict],
        page_size: int = 1000,
    ) -> Tuple[Optional[str], dict]:
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"

        if not DNextsTypeUtil.is_int(ana_job_id):
            return f"{ method_name } :: invalid ana_job_id={ ana_job_id }", {}

        if not isinstance(candidate_items, list):
            return f"{ method_name } :: invalid candidate_items={ candidate_items }", {}

        if not DNextsTypeUtil.is_int(page_size) or page_size <= 0:
            return f"{ method_name } :: invalid page_size={ page_size }", {}

        if len(candidate_items) == 0:
            return None, {}

        rows = []
        seen_wave_options = set()
        for item in candidate_items:
            if not isinstance(item, dict):
                return f"{ method_name } :: invalid candidate item={ item }", {}

            elliott_wave = item.get("elliott_wave")
            error_type = item.get("error_type")
            error_desc = item.get("error_desc")

            if not isinstance(elliott_wave, ElliottWave):
                return f"{ method_name } :: invalid elliott_wave={ elliott_wave }", {}

            if not isinstance(elliott_wave.wave_option, WaveOption):
                return f"{ method_name } :: invalid wave_option={ elliott_wave.wave_option }", {}

            wave_option = elliott_wave.wave_option.string_values
            if not DNextsTypeUtil.is_non_empty_str(wave_option):
                return f"{ method_name } :: empty wave_option={ elliott_wave.wave_option }", {}

            if wave_option in seen_wave_options:
                continue
            seen_wave_options.add(wave_option)

            if error_type is not None and not is_valid_dnexts_enum_check_type(error_type):
                return f"{ method_name } :: invalid error_type={ error_type }", {}
            error_type = to_dnexts_enum_check_type(error_type)

            if error_desc is not None and not isinstance(error_desc, str):
                return f"{ method_name } :: invalid error_desc={ error_desc }", {}

            rows.append(
                {
                    "ana_job_id": ana_job_id,
                    "wave_option": wave_option,
                    "elliott_wave": elliott_wave.to_storage_json(),
                    "error_type": error_type,
                    "error_desc": error_desc,
                }
            )

        if len(rows) == 0:
            return None, {}

        candidate_id_map = {}

        with get_session() as session:
            with session.begin():
                for offset in range(0, len(rows), page_size):
                    chunk = rows[offset : offset + page_size]

                    values_sql = []
                    params = {}
                    for i, row in enumerate(chunk):
                        values_sql.append(
                            f"(:ana_job_id_{i}, :wave_option_{i}, CAST(:elliott_wave_{i} AS jsonb), :error_type_{i}, :error_desc_{i})"
                        )
                        params[f"ana_job_id_{i}"] = row["ana_job_id"]
                        params[f"wave_option_{i}"] = row["wave_option"]
                        params[f"elliott_wave_{i}"] = row["elliott_wave"]
                        params[f"error_type_{i}"] = row["error_type"]
                        params[f"error_desc_{i}"] = row["error_desc"]

                    sql = f"""
                        INSERT INTO analysis_candidates
                            (ana_job_id, wave_option, elliott_wave, error_type, error_desc)
                        VALUES
                            {", ".join(values_sql)}
                        ON CONFLICT
                            (ana_job_id, wave_option)
                        DO UPDATE SET
                            elliott_wave = EXCLUDED.elliott_wave,
                            error_type = EXCLUDED.error_type,
                            error_desc = EXCLUDED.error_desc
                        RETURNING id, wave_option
                    """

                    result = session.execute(text(sql), params)
                    returned_rows = result.fetchall()

                    for returned_row in returned_rows:
                        candidate_id_map[returned_row.wave_option] = int(returned_row.id)

        if len(candidate_id_map) != len(rows):
            return (
                f"{ method_name } :: candidate_id_map size mismatch, "
                f"expected={ len(rows) }, actual={ len(candidate_id_map) }",
                {},
            )

        return None, candidate_id_map

    #
    #   完整地保存 candidate_item
    #
    def save_candidate_item(
        self,
        ana_job_id: int,
        wave_option: WaveOption,
        elliott_wave: ElliottWave = None,
        error_type: DNextsEnumCheckType = None,
        error_desc: str = None,
    ) -> Tuple[Optional[str], int]:
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_int(ana_job_id):
            msg = f"{ method_name } :: invalid ana_job_id={ ana_job_id }"
            return msg, -1
        if not isinstance(wave_option, WaveOption):
            msg = f"{ method_name } :: invalid wave_option={ wave_option }"
            return msg, -1
        if not DNextsTypeUtil.is_non_empty_str(wave_option.string_values):
            msg = f"{ method_name } :: empty wave_option={ wave_option }"
            return msg, -1

        if elliott_wave is not None:
            if not isinstance(elliott_wave, ElliottWave):
                msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid elliott_wave"
                return msg, -1
        if error_type is not None:
            if not is_valid_dnexts_enum_check_type(error_type):
                msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid error_type={ error_type }"
                return msg, -1
        if error_desc is not None:
            if not isinstance(error_desc, str):
                msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid error_desc={ error_desc }"
                return msg, -1

        error_type = to_dnexts_enum_check_type(error_type)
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
                        "elliott_wave": elliott_wave.to_storage_json() if elliott_wave is not None else None,  # nullable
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
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_int(id) or id <= 0:
            msg = f"{ method_name } :: invalid id={ id }"
            DNextsLogUtil.error(msg)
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
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_int(id) or id <= 0:
            msg = f"{ method_name } :: invalid id={ id }"
            DNextsLogUtil.error(msg)
            raise ValueError(msg)

        with get_session() as session:
            stmt = select(AnalysisCandidates).where(AnalysisCandidates.id == id)
            row = session.execute(stmt).scalars().first()  # .scalars() 返回 ORM 映射对象
            if row:
                # row 会自动映射为 AnalysisCandidates
                return row
        #
        return None
