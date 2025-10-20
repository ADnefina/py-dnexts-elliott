# db_queue.py
from typing import Optional, Tuple

from sqlalchemy import select, text

from database import get_session
from entities.tradings import Tradings
from enums.tradings.enum_trading_status import EnumTradingStatus
from models.detect_result import DetectResult

from enums.enum_structure_type import is_valid_structure_class_name
from enums.enum_timeframe import get_enum_timeframe_value
from models.elliott_wave import ElliottWave
from models.job_payload import JobPayload
from utils.datetime_util import DatetimeUtil
from utils.log_util import LogUtil
from utils.sys_util import SysUtil
from utils.type_util import TypeUtil


class PgTradingService:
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
                res = session.execute(text("DELETE FROM tradings;"))
                return res.rowcount

    #
    #   获取当前任务
    #
    def get_active_trading():
        with get_session() as session:
            row = (
                session.execute(
                    text(
                        """
                        SELECT * FROM tradings
                        WHERE status IN ( :LOCKED, :FOLLOWED )
                        """
                    ),
                    {
                        "LOCKED": EnumTradingStatus.LOCKED.value,
                        "FOLLOWED": EnumTradingStatus.FOLLOWED.value,
                    },
                )
                .mappings()
                .first()
            )
            if row:
                return row

        return None

    #
    #   save trading
    #
    def save_trading(
        self,
        structure_name: str,
        payload: JobPayload,
        main_wave: ElliottWave,
        error: str = None,
    ) -> Optional[int]:
        """
        Params:
            payload  -
        Returns:
            id
        """
        method_name = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() }"
        if not is_valid_structure_class_name(structure_name):
            msg = f"{ method_name } :: invalid structure_name={ structure_name }"
            LogUtil.error(msg)
            raise ValueError(msg)

        if not isinstance(payload, JobPayload):
            msg = f"{ method_name } :: invalid payload={ payload }"
            LogUtil.error(msg)
            raise ValueError(msg)
        if (err := payload.validate()) is not None:
            msg = f"{ method_name } :: failed to validate payload={ payload }, err={ err }"
            LogUtil.error(msg)
            raise ValueError(msg)
        if not DatetimeUtil.is_valid_millisecond_timestamp(payload.timestamp_start):
            msg = f"{ method_name } :: invalid payload.timestamp_start={ payload.timestamp_start }"
            LogUtil.error(msg)
            raise ValueError(msg)
        if not DatetimeUtil.is_valid_millisecond_timestamp(payload.timestamp_end):
            msg = f"{ method_name } :: invalid payload.timestamp_end={ payload.timestamp_end }"
            LogUtil.error(msg)
            raise ValueError(msg)

        if not isinstance(main_wave, ElliottWave):
            msg = f"{ method_name } :: invalid main_wave={ main_wave }"
            LogUtil.error(msg)
            raise ValueError(msg)

        if error is not None:
            if not isinstance(error, str):
                msg = f"{ method_name } :: invalid error={ error }"
                LogUtil.error(msg)
                raise ValueError(msg)

        #
        with get_session() as session:
            with session.begin():  # 自动事务管理
                res = session.execute(
                    text(
                        """
                        INSERT INTO tradings 
                            ( symbol,  exchange,  timeframe,  timeframe_stop,  skip,  timestamp_start,  timestamp_end,  structure_name,  main_wave, status, error)
                        VALUES 
                            ( :symbol, :exchange, :timeframe, :timeframe_stop, :skip, :timestamp_start, :timestamp_end, :structure_name, CAST(:main_wave AS jsonb), :status, :error )
                        ON CONFLICT 
                            ( symbol, exchange, timeframe, timeframe_stop, skip, timestamp_start, timestamp_end, structure_name )
                        DO UPDATE SET symbol = EXCLUDED.symbol  -- 💚 并不实际修改数据
                        RETURNING id                            -- 💚 无论是否有冲突，都会返回 id
                        """
                    ),
                    {
                        "symbol": payload.symbol.strip().lower(),
                        "exchange": payload.exchange.strip().lower(),
                        "timeframe": get_enum_timeframe_value(payload.timeframe),
                        "timeframe_stop": get_enum_timeframe_value(payload.timeframe_stop),
                        "skip": int(payload.skip),
                        "timestamp_start": int(payload.timestamp_start),
                        "timestamp_end": int(payload.timestamp_end),
                        "structure_name": structure_name,
                        "main_wave": main_wave.to_json() if main_wave is not None else None,  # nullable
                        "status": EnumTradingStatus.LOCKED,
                        "error": error,
                    },
                )
                row = res.first()
                return row[0] if row else None

    #
    #   更新 FOLLOWED 子波浪
    #
    def update_followed_subwave(self, id: int, subwave: ElliottWave) -> Tuple[Optional[str], int]:
        method_name = f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() }"
        if not isinstance(subwave, ElliottWave):
            msg = f"{ method_name } :: invalid subwave={ subwave }"
            raise ValueError(msg)
        trading: Tradings = self.get_by_id(id=id)
        if trading is None:
            msg = f"{ method_name } :: invalid trading={ trading }"
            raise ValueError(msg)
        if trading.main_wave is None:
            msg = f"{ method_name } :: invalid trading.main_wave={ trading.main_wave }"
            raise ValueError(msg)

        sql = ""
        params = {}
        if trading.predicted_subwave1 is None:
            sql = """
                UPDATE tradings
                SET predicted_subwave1 = CAST(:predicted_subwave1 AS jsonb)
                WHERE id = :id
            """
            params = {"id": id, "predicted_subwave1": subwave.to_json()}
        elif trading.predicted_subwave2 is None:
            sql = """
                UPDATE tradings
                SET predicted_subwave2 = CAST(:predicted_subwave2 AS jsonb)
                WHERE id = :id
            """
            params = {"id": id, "predicted_subwave2": subwave.to_json()}
        elif trading.predicted_subwave3 is None:
            sql = """
                UPDATE tradings
                SET predicted_subwave3 = CAST(:predicted_subwave3 AS jsonb)
                WHERE id = :id
            """
            params = {"id": id, "predicted_subwave3": subwave.to_json()}
        elif trading.predicted_subwave4 is None:
            sql = """
                UPDATE tradings
                SET predicted_subwave4 = CAST(:predicted_subwave4 AS jsonb)
                WHERE id = :id
            """
            params = {"id": id, "predicted_subwave4": subwave.to_json()}
        elif trading.predicted_subwave5 is None:
            sql = """
                UPDATE tradings
                SET predicted_subwave5 = CAST(:predicted_subwave5 AS jsonb)
                WHERE id = :id
            """
            params = {"id": id, "predicted_subwave5": subwave.to_json()}
        else:
            msg = f"{ method_name } :: all subwaves have been set."
            return msg, -1

        with get_session() as session:
            with session.begin():
                res = session.execute(
                    text(sql),
                    params,
                )
                return None, res.rowcount

        return f"{ method_name } :: unknown error", -1

    #
    #   根据 id 获取完整记录
    #
    def get_by_id(self, id: int) -> Optional[Tradings]:
        """
        根据 id 查询完整记录

        Args:
            id: 记录 ID

        Returns:
            Tradings 或 None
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
            #             SELECT * FROM tradings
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
            stmt = select(Tradings).where(Tradings.id == id)
            row = session.execute(stmt).scalars().first()  # .scalars() 返回 ORM 映射对象
            if row:
                # row 已经是 DbAnalysisResultItem 实例，result 会自动映射为 DetectResult
                return row
        #
        return None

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
                        UPDATE tradings
                        SET error = :error
                        WHERE id = :id
                        """
                    ),
                    {"id": id, "error": error},
                )
                return res.rowcount > 0
