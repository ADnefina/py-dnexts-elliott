# db_queue.py
from typing import Optional, Tuple

from sqlalchemy import select, text

from database import get_session
from entities.tradings import Tradings
from dnextsutils.enums import is_valid_dnexts_enum_market_trend, to_dnexts_enum_market_trend
from dnextsutils.enums import is_valid_dnexts_enum_wave_type, to_dnexts_enum_wave_type
from enums.tradings.enum_trading_status import EnumTradingStatus, is_valid_enum_trading_status, to_enum_trading_status

from dnextsutils.enums import get_dnexts_enum_timeframe_value
from models.elliott_wave import ElliottWave, is_valid_elliott_wave
from models.job_payload import JobPayload
from options.wave_option import WaveOption
from dnextsutils.utils import DNextsDatetimeUtil
from dnextsutils.utils import DNextsLogUtil
from dnextsutils.utils import DNextsSysUtil
from dnextsutils.utils import DNextsTypeUtil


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
    #   save trading
    #
    def lock_trading(
        self,
        payload: JobPayload,
        elliott_wave: ElliottWave,
        error: str = None,
    ) -> Optional[int]:
        """
        Params:
            payload  -
        Returns:
            id
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not isinstance(payload, JobPayload):
            msg = f"{ method_name } :: invalid payload={ payload }"
            DNextsLogUtil.error(msg)
            raise ValueError(msg)
        if (err := payload.validate()) is not None:
            msg = f"{ method_name } :: failed to validate payload={ payload }, err={ err }"
            DNextsLogUtil.error(msg)
            raise ValueError(msg)
        if not DNextsDatetimeUtil.is_valid_millisecond_timestamp(payload.timestamp_start):
            msg = f"{ method_name } :: invalid payload.timestamp_start={ payload.timestamp_start }"
            DNextsLogUtil.error(msg)
            raise ValueError(msg)
        if not DNextsDatetimeUtil.is_valid_millisecond_timestamp(payload.timestamp_end):
            msg = f"{ method_name } :: invalid payload.timestamp_end={ payload.timestamp_end }"
            DNextsLogUtil.error(msg)
            raise ValueError(msg)

        if not is_valid_elliott_wave(elliott_wave):
            msg = f"{ method_name } :: invalid elliott_wave={ elliott_wave }"
            DNextsLogUtil.error(msg)
            raise ValueError(msg)
        if not isinstance(elliott_wave.wave_option, WaveOption):
            msg = f"{ method_name } :: invalid elliott_wave.wave_option={ elliott_wave.wave_option }"
            DNextsLogUtil.error(msg)
            raise ValueError(msg)
        if not is_valid_dnexts_enum_market_trend(elliott_wave.market_trend):
            msg = f"{ method_name } :: invalid elliott_wave.market_trend={ elliott_wave.market_trend }"
            DNextsLogUtil.error(msg)
            raise ValueError(msg)
        if not is_valid_dnexts_enum_wave_type(elliott_wave.wave_type):
            msg = f"{ method_name } :: invalid elliott_wave.wave_type={ elliott_wave.wave_type }"
            DNextsLogUtil.error(msg)
            raise ValueError(msg)

        if error is not None:
            if not isinstance(error, str):
                msg = f"{ method_name } :: invalid error={ error }"
                DNextsLogUtil.error(msg)
                raise ValueError(msg)

        locked_status = self.get_by_status(status=EnumTradingStatus.LOCKED)
        followed_status = self.get_by_status(status=EnumTradingStatus.FOLLOWED)
        if locked_status is not None:
            msg = f"{ method_name } :: unable to lock, current status is in LOCKED"
            DNextsLogUtil.error(msg)
            raise ValueError(msg)
        if followed_status is not None:
            msg = f"{ method_name } :: unable to lock, current status is in FOLLOWED"
            DNextsLogUtil.error(msg)
            raise ValueError(msg)

        #
        market_trend = to_dnexts_enum_market_trend(elliott_wave.market_trend)
        wave_type = to_dnexts_enum_wave_type(elliott_wave.wave_type)

        # payload: Mapped[JobPayload | None] = mapped_column(JSONEncodedObject(JobPayload), nullable=True, default=None)
        # elliott_wave: Mapped[ElliottWave | None] = mapped_column(JSONEncodedObject(ElliottWave), nullable=True, default=None)

        with get_session() as session:
            with session.begin():  # 自动事务管理
                res = session.execute(
                    text(
                        """
                        INSERT INTO tradings 
                            ( pair, exchange, timeframe, timestamp_start, timestamp_end,  wave_option,  market_trend, wave_type, last_subwave_extreme_price, payload, elliott_wave, status, error)
                        VALUES 
                            ( :pair, :exchange, :timeframe, :timestamp_start, :timestamp_end, :wave_option, :market_trend, :wave_type, :last_subwave_extreme_price, CAST(:payload AS jsonb), CAST(:elliott_wave AS jsonb), :status, :error )
                        ON CONFLICT 
                            ( pair, exchange, timeframe, timestamp_start, timestamp_end )
                        DO UPDATE SET pair = EXCLUDED.pair  -- 💚 并不实际修改数据
                        RETURNING id                            -- 💚 无论是否有冲突，都会返回 id
                        """
                    ),
                    {
                        "pair": payload.pair.strip().lower(),
                        "exchange": payload.exchange.strip().lower(),
                        "timeframe": get_dnexts_enum_timeframe_value(payload.timeframe),
                        "timestamp_start": int(payload.timestamp_start),
                        "timestamp_end": int(payload.timestamp_end),
                        "wave_option": elliott_wave.wave_option.string_values,
                        "market_trend": market_trend.value,
                        "wave_type": wave_type.value,
                        "last_subwave_extreme_price": elliott_wave.get_last_subwave_extreme_price(),
                        "payload": payload.to_json(),
                        "elliott_wave": elliott_wave.to_storage_json(),
                        "status": EnumTradingStatus.LOCKED,
                        "error": error,
                    },
                )
                row = res.first()
                return row[0] if row else None

    #
    #   更新 FOLLOWED 子波浪
    #
    def update_followed_subwave(
        self,
        id: int,
        subwave: ElliottWave,
        predicted_subwave_no: int = None,
    ) -> Tuple[Optional[str], int]:
        """
        Params:
            predicted_subwave_no    - 1,2,3,4,5, None
        Returns:
            err, affected_rows
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not isinstance(subwave, ElliottWave):
            msg = f"{ method_name } :: invalid subwave={ subwave }"
            raise ValueError(msg)

        #
        trading: Tradings = self.get_by_id(id=id)
        if trading is None:
            msg = f"{ method_name } :: invalid trading={ trading }"
            raise ValueError(msg)
        if trading.status not in [EnumTradingStatus.LOCKED, EnumTradingStatus.FOLLOWED]:
            msg = f"{ method_name } :: unable to follow the trading, status not in [ LOCKED, FOLLOWED ], trading.status={ trading.status }"
            raise ValueError(msg)
        if predicted_subwave_no is not None:
            if predicted_subwave_no not in [1, 2, 3, 4, 5]:
                msg = f"{ method_name } :: invalid predicted_subwave_no={ predicted_subwave_no }"
                raise ValueError(msg)

        # 生成 SQL 与参数
        field = None
        if predicted_subwave_no is not None:
            field = f"predicted_subwave{ predicted_subwave_no }"
        else:
            if trading.predicted_subwave1 is None:
                field = "predicted_subwave1"
            elif trading.predicted_subwave2 is None:
                field = "predicted_subwave2"
            elif trading.predicted_subwave3 is None:
                field = "predicted_subwave3"
            elif trading.predicted_subwave4 is None:
                field = "predicted_subwave4"
            elif trading.predicted_subwave5 is None:
                field = "predicted_subwave5"
            else:
                return f"{method_name} :: all subwaves have been set", -1

        sql = f"""
            UPDATE tradings
            SET status = :followed,
                {field} = CAST(:subwave AS jsonb)
            WHERE id = :id
        """
        params = (
            {
                "followed": EnumTradingStatus.FOLLOWED.value,
                "subwave": subwave.to_json(),
                "id": id,
            },
        )

        #
        with get_session() as session:
            with session.begin():
                res = session.execute(
                    text(sql),
                    params,
                )
                affected_rows = res.rowcount
                return None, affected_rows

        return f"{ method_name } :: unknown error", -1

    #
    #   获取当前是第几个浪已经赋值
    #
    def get_current_following_step(self, id: int) -> Optional[int]:
        """
        根据 id 统计当前 TradingStatus 已经赋值到第几个 predicted_subwave

        Returns:
            int: 0~5，表示目前已赋值的浪编号；None 表示找不到记录
        """
        if not DNextsTypeUtil.is_int(id) or id <= 0:
            msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid id={ id }"
            DNextsLogUtil.error(msg)
            raise ValueError(msg)

        sql = text(
            """
            SELECT
                CASE
                    WHEN predicted_subwave5 IS NOT NULL THEN 5
                    WHEN predicted_subwave4 IS NOT NULL THEN 4
                    WHEN predicted_subwave3 IS NOT NULL THEN 3
                    WHEN predicted_subwave2 IS NOT NULL THEN 2
                    WHEN predicted_subwave1 IS NOT NULL THEN 1
                    ELSE 0
                END AS current_subwave_index
            FROM tradings
            WHERE id = :id
            """
        )

        with get_session() as session:
            row = session.execute(sql, {"id": id}).first()
            if row:
                return row[0]

        return None

    def complete_trading(self, id: int) -> Optional[int]:
        """
        Returns:
            更新成功返回 affected_rows
            失败 None
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        trading: Tradings = self.get_by_id(id=id)
        if trading is None:
            msg = f"{ method_name } :: invalid trading={ trading }"
            raise ValueError(msg)
        if trading.status not in [EnumTradingStatus.FOLLOWED]:
            msg = (
                f"{ method_name } :: unable to complete the trading, status not in FOLLOWED, trading.status={ trading.status }"
            )
            raise ValueError(msg)
        if trading.status == EnumTradingStatus.COMPLETED:
            #   该交易的状态已经是 completed
            return 100

        #
        sql = """
            UPDATE tradings 
            SET status = :completed 
            WHERE id = :id
            """
        params = {
            "completed": EnumTradingStatus.COMPLETED.value,
            "id": id,
        }
        with get_session() as session:
            with session.begin():
                res = session.execute(
                    text(sql),
                    params,
                )
                affected_rows = res.rowcount
                return affected_rows

        return None

    def get_status_by_id(self, id: int) -> Optional[EnumTradingStatus]:
        trading: Tradings = self.get_by_id(id=id)
        if trading:
            return trading.status
        return None

    #
    #   根据 id 获取完整记录
    #
    def get_by_id(self, id: int) -> Optional[Tradings]:
        """
        根据 id 查询完整记录

        Args:
            id: 记录 ID

        Returns:
            TradingStatus 或 None
        """
        if not DNextsTypeUtil.is_int(id) or id <= 0:
            msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid id={ id }"
            DNextsLogUtil.error(msg)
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
                # row 会自动映射为 TradingStatus
                return row
        #
        return None

    #
    #   获取未完成/进行中的交易
    #
    def get_ongoing_trading(self) -> Optional[Tradings]:
        ongoing_tradings = self.get_all_by_status(status=[EnumTradingStatus.LOCKED, EnumTradingStatus.FOLLOWED])
        if isinstance(ongoing_tradings, list) and len(ongoing_tradings) > 0:
            return ongoing_tradings[0]
        #
        return None

    #
    #   获取当前任务
    #
    def get_by_status(self, status: EnumTradingStatus = None) -> Optional[Tradings]:
        if status is not None:
            if not is_valid_enum_trading_status(status):
                msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid status={ status }"
                DNextsLogUtil.error(msg)
                raise ValueError(msg)

        status = to_enum_trading_status(status)
        with get_session() as session:
            # 使用 ORM 查询
            stmt = select(Tradings).where(Tradings.status == status)
            row = session.execute(stmt).scalars().first()  # .scalars() 返回 ORM 映射对象
            if row:
                # row 会自动映射为 TradingStatus
                return row
        #
        return None

    #
    #   获取多个指定状态的记录
    #
    def get_all_by_status(
        self,
        status: Optional[EnumTradingStatus | list[EnumTradingStatus]] = None,
        limit: int = 1024,
    ) -> Optional[list[Tradings]]:
        """
        Params:
            status : EnumTradingStatus 或 List[EnumTradingStatus]
            limit  : 返回记录数限制（默认 1024）

        Returns:
            Optional[List[Tradings]]
        """
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_int(limit) or limit <= 0:
            msg = f"{method_name} :: invalid limit={limit}"
            raise ValueError(msg)

        #
        enum_status_list = []
        if isinstance(status, list):
            if len(status) == 0:
                msg = f"{method_name} :: status list is empty"
                raise ValueError(msg)
            for s in status:
                if not is_valid_enum_trading_status(s):
                    msg = f"{method_name} :: invalid status element={s}"
                    raise ValueError(msg)
                enum_status_list.append(to_enum_trading_status(s))
        else:
            # 单个枚举值
            if not is_valid_enum_trading_status(status):
                msg = f"{method_name} :: invalid status={status}"
                raise ValueError(msg)
            #
            enum_status_list.append(to_enum_trading_status(status))

        #
        # 执行 SQL 查询
        #
        with get_session() as session:
            stmt = select(Tradings).where(Tradings.status.in_(enum_status_list)).limit(limit)
            rows = session.execute(stmt).scalars().all()
            return rows if rows else None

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
        if not DNextsTypeUtil.is_int(id):
            msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid id={ id }"
            DNextsLogUtil.error(msg)
            raise ValueError(msg)

        if error is not None:
            if not isinstance(error, str):
                msg = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid error={ error }"
                DNextsLogUtil.error(msg)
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

    def update_exchange_order_id(self, id: int, id_type: str, order_id: str) -> Optional[int]:
        method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not DNextsTypeUtil.is_int(id) or id <= 0:
            raise ValueError(f"{ method_name } :: invalid id={ id }")
        if id_type not in ["main", "take_profit", "stop_loss"]:
            raise ValueError(f"{ method_name } :: invalid id_type={ id_type }")
        if not DNextsTypeUtil.is_non_empty_str(order_id):
            raise ValueError(f"{ method_name } :: invalid order_id={ order_id }")

        field_map = {
            "main": "exchange_main_order_id",
            "take_profit": "exchange_take_profit_order_id",
            "stop_loss": "exchange_stop_loss_order_id",
        }
        field = field_map[id_type]
        self._ensure_exchange_order_id_columns()

        with get_session() as session:
            with session.begin():
                res = session.execute(
                    text(f"UPDATE tradings SET {field} = :order_id WHERE id = :id"),
                    {"id": id, "order_id": order_id},
                )
                return res.rowcount

    def _ensure_exchange_order_id_columns(self):
        with get_session() as session:
            with session.begin():
                session.execute(text("ALTER TABLE tradings ADD COLUMN IF NOT EXISTS exchange_main_order_id VARCHAR(64)"))
                session.execute(text("ALTER TABLE tradings ADD COLUMN IF NOT EXISTS exchange_take_profit_order_id VARCHAR(64)"))
                session.execute(text("ALTER TABLE tradings ADD COLUMN IF NOT EXISTS exchange_stop_loss_order_id VARCHAR(64)"))
