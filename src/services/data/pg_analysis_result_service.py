# db_queue.py
from typing import Optional

from sqlalchemy import select, text

from database import get_session
from models.detect_result import DetectResult

from models.databases.db_analysis_result_item import DbAnalysisResultItem
from enums.enum_structure_type import is_valid_structure_class_name
from enums.enum_timeframe import get_enum_timeframe_value
from models.job_payload import JobPayload
from utils.datetime_util import DatetimeUtil
from utils.log_util import LogUtil
from utils.sys_util import SysUtil
from utils.type_util import TypeUtil


class PgAnalysisResultService:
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
                res = session.execute(text("DELETE FROM analysis_results;"))
                return res.rowcount

    #
    #   保存 item
    #
    def save_item(
        self,
        structure_name: str,
        payload: JobPayload,
        parent_id: int = None,
        result: DetectResult = None,
        error: str = None,
    ) -> Optional[int]:
        """
        Params:
            payload  -
        Returns:
            id
        """
        if not is_valid_structure_class_name(structure_name):
            msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid structure_name={ structure_name }"
            LogUtil.error(msg)
            raise ValueError(msg)

        if not isinstance(payload, JobPayload):
            msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid payload={ payload }"
            LogUtil.error(msg)
            raise ValueError(msg)
        else:
            if (err := payload.validate()) is not None:
                msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: failed to validate payload={ payload }, err={ err }"
                LogUtil.error(msg)
                raise ValueError(msg)
            if not DatetimeUtil.is_valid_millisecond_timestamp(payload.timestamp_start):
                msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid payload.timestamp_start={ payload.timestamp_start }"
                LogUtil.error(msg)
                raise ValueError(msg)
            if not DatetimeUtil.is_valid_millisecond_timestamp(payload.timestamp_end):
                msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid payload.timestamp_end={ payload.timestamp_end }"
                LogUtil.error(msg)
                raise ValueError(msg)

        if parent_id is not None:
            if not TypeUtil.is_int(parent_id) or parent_id <= 0:
                msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid parent_id={ parent_id }"
                LogUtil.error(msg)
                raise ValueError(msg)

        if result is not None:
            if not isinstance(result, DetectResult):
                msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid result={ result }"
                LogUtil.error(msg)
                raise ValueError(msg)

        if error is not None:
            if not isinstance(error, str):
                msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid error={ error }"
                LogUtil.error(msg)
                raise ValueError(msg)

        #
        with get_session() as session:
            with session.begin():  # 自动事务管理
                res = session.execute(
                    text(
                        """
                        INSERT INTO analysis_results 
                            ( parent_id,  symbol,  exchange,  timeframe,  timeframe_stop,  skip,  timestamp_start,  timestamp_end,  structure_name,  result, error)
                        VALUES 
                            ( :parent_id, :symbol, :exchange, :timeframe, :timeframe_stop, :skip, :timestamp_start, :timestamp_end, :structure_name, CAST(:result AS jsonb), :error )
                        ON CONFLICT 
                            ( symbol, exchange, timeframe, timeframe_stop, skip, timestamp_start, timestamp_end, structure_name )
                        DO UPDATE SET symbol = EXCLUDED.symbol  -- 💚 并不实际修改数据
                        RETURNING id                            -- 💚 无论是否有冲突，都会返回 id
                        """
                    ),
                    {
                        "parent_id": parent_id,  # nullable
                        "symbol": payload.symbol.strip().lower(),
                        "exchange": payload.exchange.strip().lower(),
                        "timeframe": get_enum_timeframe_value(payload.timeframe),
                        "timeframe_stop": get_enum_timeframe_value(payload.timeframe_stop),
                        "skip": int(payload.skip),
                        "timestamp_start": int(payload.timestamp_start),
                        "timestamp_end": int(payload.timestamp_end),
                        "structure_name": structure_name,
                        "result": result.to_json() if result is not None else None,  # nullable
                        "error": error,
                    },
                )
                row = res.first()
                return row[0] if row else None

    #
    #   添加子 item
    #
    def add_subitem(
        self,
        structure_name: str,
        payload: JobPayload,
        parent_id: int,
        result: DetectResult = None,
        error: str = None,
    ) -> Optional[int]:
        if not TypeUtil.is_int(parent_id) or parent_id <= 0:
            msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid parent_id={ parent_id }"
            LogUtil.error(msg)
            raise ValueError(msg)

        return self.save_item(
            structure_name=structure_name,
            payload=payload,
            parent_id=parent_id,
            result=result,
            error=error,
        )

    #
    #   获取 item
    #
    def get_result(
        self,
        structure_name: str,
        payload: JobPayload,
    ) -> Optional[DetectResult]:
        """
        根据 job_id 查询任务详情

        :param session: SQLAlchemy Session
        :param job_id: 任务 ID
        :return: 任务详情字典，若不存在则返回 None
        """
        if not is_valid_structure_class_name(structure_name):
            msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid structure_name={ structure_name }"
            LogUtil.error(msg)
            raise ValueError(msg)

        if not isinstance(payload, JobPayload):
            msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid payload={ payload }"
            LogUtil.error(msg)
            raise ValueError(msg)
        if (err := payload.validate()) is not None:
            msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: failed to validate payload={ payload }, err={ err }"
            LogUtil.error(msg)
            raise ValueError(msg)

        #
        with get_session() as session:
            # row = (
            #     session.execute(
            #         text(
            #             """
            #         SELECT result FROM analysis_results
            #         WHERE
            #             symbol = :symbol AND
            #             exchange = :exchange AND
            #             timeframe = :timeframe AND
            #             timeframe_stop = :timeframe_stop AND
            #             skip = :skip AND
            #             timestamp_start = :timestamp_start AND
            #             timestamp_end = :timestamp_end AND
            #             structure_name = :structure_name
            #         """
            #         ),
            #         {
            #             "symbol": payload.symbol.strip().lower(),
            #             "exchange": payload.exchange.strip().lower(),
            #             "timeframe": get_enum_timeframe_value(payload.timeframe),
            #             "timeframe_stop": get_enum_timeframe_value(payload.timeframe_stop),
            #             "skip": int(payload.skip),
            #             "timestamp_start": int(payload.timestamp_start),
            #             "timestamp_end": int(payload.timestamp_end),
            #             "structure_name": structure_name,
            #         },
            #     )
            #     .mappings()
            #     .first()
            # )
            # # if row and "result" in row and row["result"] is not None:
            # #     return DetectResult(**row["result"])
            # if row and "result" in row:
            #     return row["result"]
            stmt = select(DbAnalysisResultItem.result).where(
                DbAnalysisResultItem.symbol == payload.symbol.strip().lower(),
                DbAnalysisResultItem.exchange == payload.exchange.strip().lower(),
                DbAnalysisResultItem.timeframe == get_enum_timeframe_value(payload.timeframe),
                DbAnalysisResultItem.timeframe_stop == get_enum_timeframe_value(payload.timeframe_stop),
                DbAnalysisResultItem.skip == int(payload.skip),
                DbAnalysisResultItem.timestamp_start == int(payload.timestamp_start),
                DbAnalysisResultItem.timestamp_end == int(payload.timestamp_end),
                DbAnalysisResultItem.structure_name == structure_name,
            )
            row = session.execute(stmt).first()
            if row:
                # row[0] 已经过 JSONEncodedObject 自动映射为 DetectResult
                return row[0]
        #
        return None

    #
    #   根据 id 获取完整记录
    #
    def get_by_id(self, id: int) -> Optional[DbAnalysisResultItem]:
        """
        根据 id 查询完整记录

        Args:
            id: 记录 ID

        Returns:
            DbAnalysisResultItem 或 None
        """
        if not TypeUtil.is_int(id) or id <= 0:
            msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid id={ id }"
            LogUtil.error(msg)
            raise ValueError(msg)

        with get_session() as session:
            # row = (
            #     session.execute(
            #         text(
            #             """
            #             SELECT * FROM analysis_results
            #             WHERE id = :id
            #             """
            #         ),
            #         {"id": id},
            #     )
            #     .mappings()
            #     .first()
            # )
            # if row:
            #     # 只保留 dataclass init=True 的字段
            #     all_fields = fields(DbAnalysisResultItem)
            #     init_fields = {f.name for f in all_fields if f.init}
            #     data = {k: v for k, v in row.items() if k in init_fields}
            #     # # 如果 result 字段不为 None，将其转换为 DetectResult 实例
            #     # result = data.get("result")
            #     # if result is not None:
            #     #     data["result"] = DetectResult(**result)

            # 使用 ORM 查询
            stmt = select(DbAnalysisResultItem).where(DbAnalysisResultItem.id == id)
            row = session.execute(stmt).scalars().first()  # .scalars() 返回 ORM 映射对象
            if row:
                # row 已经是 DbAnalysisResultItem 实例，result 会自动映射为 DetectResult
                return row
        #
        return None

    #
    #   更新 result
    #
    def update_result(self, id: int, result: DetectResult) -> bool:
        """
        根据 id 更新 result 字段

        Args:
            id: 记录 ID
            result: DetectResult 实例

        Returns:
            是否更新成功
        """
        if not TypeUtil.is_int(id):
            msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid id={ id }"
            LogUtil.error(msg)
            raise ValueError(msg)

        if not isinstance(result, DetectResult):
            msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid result={ result }"
            LogUtil.error(msg)
            raise ValueError(msg)

        with get_session() as session:
            with session.begin():
                res = session.execute(
                    text(
                        """
                        UPDATE analysis_results
                        SET result = CAST(:result AS jsonb)
                        WHERE id = :id
                        """
                    ),
                    {"id": id, "result": result.to_json()},
                )
                return res.rowcount > 0

    #
    #   更新 error
    #
    def update_error(self, id: int, error: str) -> bool:
        """
        根据 id 更新 error 字段

        Args:
            id: 记录 ID
            error: 错误信息

        Returns:
            是否更新成功
        """
        if not TypeUtil.is_int(id):
            msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid id={ id }"
            LogUtil.error(msg)
            raise ValueError(msg)

        if error is not None:
            if not isinstance(error, str):
                msg = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid error={ error }"
                LogUtil.error(msg)
                raise ValueError(msg)

        with get_session() as session:
            with session.begin():
                res = session.execute(
                    text(
                        """
                        UPDATE analysis_results
                        SET error = :error
                        WHERE id = :id
                        """
                    ),
                    {"id": id, "error": error},
                )
                return res.rowcount > 0
