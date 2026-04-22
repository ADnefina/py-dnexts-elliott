from functools import lru_cache
from typing import List, Optional
from typing import Callable

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker, scoped_session
from contextlib import contextmanager

from entities.commons.registry import mapper_registry
from dnextsutils.utils import DNextsLogUtil
from dnextsutils.utils import DNextsSysUtil
from dnextsutils.utils import DNextsTypeUtil
from dnextsutils.utils import DNextsYmlConfigUtil
import pandas as pd

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker, scoped_session


#   自动缓存函数返回的结果
@lru_cache(maxsize=1)
def create_database_engine() -> Engine:
    """
    根据 yml 配置创建数据库引擎
    """
    method_name = f"{DNextsSysUtil.current_method_name()}"
    database_url = DNextsYmlConfigUtil.load_string("database.url", "")
    database_pool_size = DNextsYmlConfigUtil.load_int("database.pool_size", 100)
    database_echo = DNextsYmlConfigUtil.load_bool("database.echo", False)

    if not DNextsTypeUtil.is_non_empty_str(database_url):
        raise RuntimeError(f"{method_name} :: invalid database_url={database_url}")

    return create_engine(
        database_url,
        echo=database_echo,
        pool_size=database_pool_size,
        max_overflow=5,
        pool_timeout=30,
        pool_recycle=3600,
        pool_pre_ping=True,
    )


# ============================================================
# session provider
# ============================================================
@lru_cache(maxsize=32)
def create_session_provider(engine: Optional[Engine] = None) -> Callable[[], Session]:
    """
    创建 session provider（scoped_session）
    """
    method_name = f"{DNextsSysUtil.current_method_name()}"

    #
    engine = engine or create_database_engine()
    if engine is None:
        raise RuntimeError(f"{method_name} :: invalid engine={engine}")

    return scoped_session(sessionmaker(bind=engine))


def ensure_runtime_schema_compatibility(engine: Engine):
    """
    对已有数据库做向后兼容的增量补齐。

    create_all() 只会创建不存在的表，不会给已有表自动新增字段。
    这里仅使用 ADD COLUMN IF NOT EXISTS，避免改写或删除已有数据。
    """
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE tradings ADD COLUMN IF NOT EXISTS exchange_main_order_id VARCHAR(64)"))
        connection.execute(text("ALTER TABLE tradings ADD COLUMN IF NOT EXISTS exchange_take_profit_order_id VARCHAR(64)"))
        connection.execute(text("ALTER TABLE tradings ADD COLUMN IF NOT EXISTS exchange_stop_loss_order_id VARCHAR(64)"))


@contextmanager
def get_session():
    """
    返回一个新的 session 实例，线程安全。
    engine 和 sessionmaker 只初始化一次，使用 scoped_session 为每个线程生成独立 session。
    """
    try:
        # 初始化 engine 和 sessionmaker（线程安全缓存）
        if not hasattr(get_session, "_SessionLocal"):
            engine = create_database_engine()

            #
            from entities.analysis_candidates import AnalysisCandidates  # noqa: F401
            from entities.analysis_jobs import AnalysisJobs  # noqa: F401
            from entities.tradings import Tradings  # noqa: F401
            from entities.trading_orders import TradingOrders  # noqa: F401
            from entities.trading_status_logs import TradingStatusLogs  # noqa: F401

            # tables = mapper_registry.metadata.tables.keys()
            # print("database tables:")
            # print(tables)  # 这里应该包含 'analysis_results'
            mapper_registry.metadata.create_all(bind=engine)
            ensure_runtime_schema_compatibility(engine=engine)

            # 使用 scoped_session 确保每个线程独立 session
            get_session._SessionLocal = create_session_provider(engine)

        # 获取线程独立 session
        session = get_session._SessionLocal()
        try:
            yield session
            #   此时程序会交给调用者执行，配合 with，例如：
            #   with get_session() as session:
            #   当 with 块执行完，无论该块内是否有异常，最终都会继续执行 finally 里的代码
        finally:
            session.close()  # 关闭 session，释放连接
            get_session._SessionLocal.remove()  # 移除线程本地 session

    except SQLAlchemyError as e:
        DNextsLogUtil.exception("get_session :: failed to create session.")
        raise RuntimeError("get_session :: failed to create session.") from e


@contextmanager
def pg_advisory_lock(lock_key: int):
    """
    PostgreSQL session-level advisory lock.

    注意：这里必须使用独立 connection，不能用 get_session()。
    get_session() 底层是 scoped_session，外层锁内再调用其他 service 方法时，
    可能复用并关闭同一个 Session，导致锁提前释放。
    """
    if not DNextsTypeUtil.is_int(lock_key) or lock_key <= 0:
        raise ValueError(f"invalid lock_key={lock_key}")

    engine = create_database_engine()
    with engine.connect() as conn:
        conn.execute(text("SELECT pg_advisory_lock(:lock_key)"), {"lock_key": int(lock_key)})
        try:
            yield
        finally:
            conn.execute(text("SELECT pg_advisory_unlock(:lock_key)"), {"lock_key": int(lock_key)})


#
#   pandas 从数据库读取数据
#   df = query_with_pandas("SELECT * FROM your_table WHERE pair = %(pair)s", {'pair': 'BTCUSDT'})
#   print(df.head())
#
def query_with_pandas(sql: str, params: dict) -> pd.DataFrame:

    with get_session() as session:
        try:
            #   获取底层 connection 并用 pandas 读取
            with session.connection() as connection:
                df = pd.read_sql(sql, connection, params=params)
                return df
        except SQLAlchemyError as e:
            DNextsLogUtil.exception("query_with_pandas :: database query exception : ", str(e))
        except Exception as e:
            DNextsLogUtil.exception("query_with_pandas :: other exception : ", str(e))
        # finally:
        #     if "session" in locals():
        #         session.close()


#
#   查询多条记录，返回 List
#
def query_all_with_sql(sql: str, params: dict) -> List[dict]:
    with get_session() as session:
        try:
            rows = session.execute(sql, params=params).fetchall()
            if rows:
                return rows
            else:
                #   如果没有查询到结果，rows 将会是一个空列表：[]
                return []
        except SQLAlchemyError as e:
            DNextsLogUtil.exception("query_all_with_sql :: database query exception : ", str(e))
        except Exception as e:
            DNextsLogUtil.exception("query_all_with_sql :: other exception : ", str(e))
        # finally:
        #     if "session" in locals():
        #         session.close()


#
#   查询一个记录，返回具体的记录
#
# @profile
def query_one_with_sql(sql: str, params: dict) -> Optional[dict]:
    with get_session() as session:
        try:
            row = session.execute(sql, params=params).fetchone()
            if row:
                return row
            else:
                #   如果没有查询到结果，row 为 None
                return None
        except SQLAlchemyError as e:
            DNextsLogUtil.exception("query_one_with_sql :: database query exception : ", str(e))
        except Exception as e:
            DNextsLogUtil.exception("query_one_with_sql :: other exception : ", str(e))
        # finally:
        #     if "session" in locals():
        #         session.close()
