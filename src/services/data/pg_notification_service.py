# -*- coding: utf-8 -*-
"""
PgNotification: 一个使用 PostgreSQL LISTEN/NOTIFY 的轻量级通知类

依赖:
    pip install psycopg2-binary

用法范例（多进程、单线程，主循环里阻塞等待通知 -> 处理业务 -> 选择性发布通知）:
    from time import sleep

    DSN = "postgresql://user:password@127.0.0.1:5432/mydb"

    # 使用上下文管理器，确保生命周期结束时自动清理连接与句柄
    with PgNotificationService(dsn=DSN, channel="jobs") as pg:
        while True:
            notify = pg.wait_for_notifications()  # 阻塞直到收到一条通知（收到即返回）
            # 这里写你的业务逻辑，例如处理一批 Job
            print(f"收到通知: pid={notify['pid']}, channel={notify['channel']}, payload={notify['payload']}")

            # 在合适的时机，通知其他 worker 开始干活（可选）
            pg.publish_notification(payload="go")

            # 小憩一下（可选）
            # sleep(0.1)
"""

import select  # 用于跨平台的 I/O 事件等待（在此用来阻塞等待数据库套接字有可读事件）
import sys
import threading
import time
import traceback
from typing import Optional, Dict

import psycopg2  # PostgreSQL 驱动（libpq 封装）
import psycopg2.extensions  # 访问连接/游标的高级属性
from psycopg2 import sql

from utils.log_util import LogUtil
from utils.sys_util import SysUtil
from utils.yml_config_util import YmlConfigUtil


class PgNotificationService:
    """
    一个最小可用的 LISTEN/NOTIFY 封装，面向多进程、单线程使用场景。
    - 初始化时建立两个独立连接：一个专门用于 LISTEN（阻塞等待），一个专门用于 NOTIFY（发布）。
    - wait_for_notifications(): 监听指定频道并阻塞，直到收到一条通知后立刻返回。
    - publish_notification(): 向频道发布一条通知（可携带可选 payload）。
    - 支持上下文管理协议，with 块退出时自动清理资源。
    """

    def __init__(self, dsn: str, channel: str = "jobs") -> None:
        """
        初始化函数

        参数:
            dsn     : PostgreSQL 连接字符串，例如:
                      "postgresql://user:password@host:port/dbname"
            channel : 要监听/发布的频道名，默认 "jobs"
        """
        # 保存 DSN（连接字符串），以便创建两个独立连接
        self._dsn = dsn

        # 保存频道名（字符串），供后续 LISTEN/NOTIFY 使用
        self._channel = channel

        self._listen_conn: Optional[psycopg2.extensions.connection] = None
        self._publish_conn: Optional[psycopg2.extensions.connection] = None
        self._listen_cur = None
        self._is_listening = False
        self._connect()

    #   connection (re)establishment consolidated
    def _connect(self):
        self._close()  # in case of reconnect

        # 创建一个专用于接收通知的连接（listen_conn）
        # 之所以单独创建，是为了在阻塞等待时不影响发布连接的可用性
        self._listen_conn = psycopg2.connect(self._dsn)

        # 将接收连接设置为自动提交模式（autocommit = True）
        # 原因：
        #   1) LISTEN 命令本身不需要事务包裹；
        #   2) autocommit 能避免开启长事务而带来的副作用（例如快照/锁等）。
        self._listen_conn.set_isolation_level(psycopg2.extensions.ISOLATION_LEVEL_AUTOCOMMIT)

        # 创建一个专用于发布通知的连接（publish_conn）
        # 发送 NOTIFY 时需要在事务提交后才会真正向监听者送达，所以也设为 autocommit
        self._publish_conn = psycopg2.connect(self._dsn)
        self._publish_conn.set_isolation_level(psycopg2.extensions.ISOLATION_LEVEL_AUTOCOMMIT)

        # 在接收连接上创建游标（cursor）来执行 LISTEN 命令
        self._listen_cur = self._listen_conn.cursor()

        # 执行 LISTEN <channel>，把当前连接注册为该频道的监听者
        # 此处用 psycopg2.sql 安全拼接标识符，避免频道名中含有特殊字符时引发 SQL 注入或语法问题
        self._listen_cur.execute(sql.SQL("LISTEN {}").format(sql.Identifier(self._channel)))

        # 一个小标记：确认我们已成功执行 LISTEN
        self._is_listening = True
        LogUtil.info(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: LISTEN on channel={self._channel}")

        # 解释：
        # PostgreSQL 的频道不需要“创建”。上面这句 LISTEN 已经完成了“把我加入监听某频道”的动作。
        # 只要有别的连接对该频道执行 NOTIFY 并提交事务，我们就能在 wait_for_notifications 中收到通知。

    def _close(self):
        # best-effort close
        try:
            # 如果仍在监听，优雅地 UNLISTEN（不是必须，但能让服务器侧的状态更干净）
            if self._is_listening and self._listen_cur is not None:
                try:
                    self._listen_cur.execute(sql.SQL("UNLISTEN {} ").format(sql.Identifier(self._channel)))
                except Exception:
                    pass
        finally:
            self._is_listening = False
            try:
                # 依次关闭游标与连接（存在且未关闭才处理）
                if self._listen_cur is not None:
                    self._listen_cur.close()
            finally:
                self._listen_cur = None

            try:
                # 关闭接收连接
                if self._listen_conn is not None:
                    self._listen_conn.close()
            finally:
                self._listen_conn = None

            try:
                # 关闭发布连接
                if self._publish_conn is not None:
                    self._publish_conn.close()
            finally:
                self._publish_conn = None

    #
    #   阻塞等待通知
    #
    def wait_for_notifications(self, timeout: Optional[float] = None) -> Dict[str, Optional[str]]:
        """
        阻塞等待直到收到一条来自频道的通知，收到即返回该通知的基本信息。

        参数:
            timeout : 可选的超时时间（秒）。None 表示无限等待。
                      如果设置了超时并且在时限内没有任何通知，将会抛出 TimeoutError。

        返回:
            一个 dict，包含:
                {
                    "pid":     触发 NOTIFY 的后端进程 ID（int）
                    "channel": 频道名（str）
                    "payload": 负载（str 或 None）
                }

        说明:
            - 本方法只要**接收到第一条**新通知就立即返回，不会把所有累积通知一并消费。
              如果你想逐条处理，可在 while True 循环中反复调用本方法。
            - 内部使用 select.select 监听数据库连接的 socket，当其可读时再 poll() 拉取通知。
        """
        # 安全起见，确保我们确实处于监听状态（一般在 __init__ 已完成）
        if not self._is_listening:
            self._connect()  # OPTIMIZED: auto-reconnect

        try:
            # psycopg2 的连接对象实现了 fileno()，可以被 select.select 监控可读事件
            # read_list = [self._listen_conn] 表示我们只关心“接收连接”的可读性（是否有数据到达）
            # write_list = [] 和 error_list = [] 表示不关心写事件和异常事件
            # timeout = None 表示无限等待；否则为指定秒数
            rlist, _, _ = select.select([self._listen_conn], [], [], timeout)

            # 如果在超时时间内没有任何“可读”事件发生，说明没有通知到达 -> 抛出 TimeoutError
            if not rlist:
                raise TimeoutError(
                    f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: wait_for_notifications(timeout={timeout}) exceeded without any notifications."
                )

            # 一旦 socket 可读，我们调用 poll() 让 libpq 读取底层缓冲并填充 notifies 队列
            self._listen_conn.poll()

            # psycopg2 会把收到的通知（可能有多条）累积在 connection.notifies 列表里
            # 我们只取第一条并立刻返回，满足“有新通知就马上返回”的语义
            if self._listen_conn.notifies:
                # 从队列头部弹出一条通知（这是 psycopg2.extensions.Notify 实例）
                n = self._listen_conn.notifies.pop(0)

                # 为了让上层更容易序列化/打印，这里转成 dict 返回
                return {
                    "pid": n.pid,  # 发送 NOTIFY 的服务器后端进程 ID
                    "channel": n.channel,  # 频道名
                    "payload": n.payload,  # 随通知附带的 payload 字符串（可能为 None）
                }

            # 理论上只要有可读事件，poll() 后应该会产生至少一条通知；若没有，可能是“可读但无 NOTIFY”的边缘情形
            # 为了语义明确，这里返回一个空通知结构（也可以选择抛异常，视团队编码规范而定）
            return {"pid": None, "channel": self._channel, "payload": None}

        except (psycopg2.OperationalError, OSError) as e:
            LogUtil.exception(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: LISTEN connection error; reconnecting",
                str(e),
            )
            self._connect()
            return {"pid": None, "channel": self._channel, "payload": None}

    #
    #   发布新消息
    #
    def publish_notification(self, payload: Optional[str] = None, channel: Optional[str] = None, retries: int = 3) -> None:
        """
        向指定频道发布一条通知（NOTIFY），可带可选 payload。
        注意：NOTIFY 真正送达监听者需要“提交事务”，因此我们在 __init__ 中已将发布连接设为 autocommit。

        参数:
            payload : 附带的字符串（可选），用于在通知中传递少量信息（例如任务 ID、批次号等）。
                      如果为 None，则发送不带 payload 的 NOTIFY。
            channel : 要发布到的频道名。默认使用初始化传入的频道（self._channel）。

        返回:
            None（若需要可根据业务扩展为返回受影响行数/时间戳等）
        """
        # 若未显式传入频道，则使用初始化时设定的默认频道
        target_channel = channel or self._channel

        attempt = 0
        while True:  # OPTIMIZED: retry with backoff
            attempt += 1
            try:
                if self._publish_conn is None:
                    self._connect()

                # 通过发布连接创建一个短暂游标，执行 NOTIFY 语句
                with self._publish_conn.cursor() as cur:
                    if payload is None:
                        # 发送不带 payload 的 NOTIFY
                        # 注意频道名用 Identifier 安全拼接，避免潜在注入/语法问题
                        cur.execute(sql.SQL("NOTIFY {}").format(sql.Identifier(target_channel)))
                    else:
                        # 发送带 payload 的 NOTIFY。payload 作为参数绑定，避免 SQL 注入
                        cur.execute(sql.SQL("NOTIFY {}, %s").format(sql.Identifier(target_channel)), (payload,))
                return
            except (psycopg2.OperationalError, OSError) as e:
                LogUtil.exception(
                    f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: NOTIFY attempt {attempt} failed", str(e)
                )
                if attempt >= retries:
                    #   把当前捕获到的异常重新抛出，让外层调用者去处理，而不是在这里“吞掉”异常
                    raise
                time.sleep(min(2**attempt, 5))

    #
    #   为了让资源管理更可靠，我们实现上下文管理协议：
    #   with PgNotification(...) as pg: ... 在退出 with 块时会自动清理连接
    #
    def __enter__(self) -> "PgNotificationService":
        """进入 with 上下文时返回自身，便于 `as pg` 赋值使用。"""
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        """离开 with 上下文时，自动关闭资源。"""
        self.close()

    def close(self) -> None:
        """
        主动关闭内部资源：取消监听、关闭游标与连接。
        建议在不使用时显式调用；或使用 with 上下文自动清理。
        """
        self._close()
        # # 如果仍在监听，优雅地 UNLISTEN（不是必须，但能让服务器侧的状态更干净）
        # if getattr(self, "_is_listening", False):
        #     try:
        #         self._listen_cur.execute(sql.SQL("UNLISTEN {}").format(sql.Identifier(self._channel)))
        #     except Exception:
        #         # 如果连接已断或游标已关闭，忽略清理错误
        #         pass
        #     finally:
        #         self._is_listening = False

        # # 依次关闭游标与连接（存在且未关闭才处理）
        # try:
        #     if getattr(self, "_listen_cur", None) is not None:
        #         try:
        #             self._listen_cur.close()
        #         finally:
        #             self._listen_cur = None
        # finally:
        #     # 关闭接收连接
        #     if getattr(self, "_listen_conn", None) is not None:
        #         try:
        #             self._listen_conn.close()
        #         finally:
        #             self._listen_conn = None

        # # 关闭发布连接
        # if getattr(self, "_publish_conn", None) is not None:
        #     try:
        #         self._publish_conn.close()
        #     finally:
        #         self._publish_conn = None


############################################################
#   demo
############################################################
if __name__ == "__main__":

    def _thread_excepthook(args: threading.ExceptHookArgs):
        print("\n" + "=" * 80)
        print(f"[threading.excepthook] Uncaught exception in thread: {args.thread.name!r}")
        traceback.print_exception(args.exc_type, args.exc_value, args.exc_traceback, file=sys.stderr)
        print("=" * 80 + "\n")

    threading.excepthook = _thread_excepthook

    #
    DSN = YmlConfigUtil.load_string("database.dsn", "")

    def thread_send_notification():
        with PgNotificationService(dsn=DSN, channel="jobs") as pg_sender:
            # 在合适的时机，通知其他 worker 开始干活（可选）
            pg_sender.publish_notification(payload='{"name":"go"}')
            print("⭐️ 已发送通知")

    # 使用上下文管理器，确保生命周期结束时自动清理连接与句柄
    with PgNotificationService(dsn=DSN, channel="jobs") as pg:
        # 设置3秒后执行
        print("💚 等待 5 秒")
        timer = threading.Timer(5, thread_send_notification)
        timer.start()

        notify = pg.wait_for_notifications()  # 阻塞直到收到一条通知（收到即返回）
        # 这里写你的业务逻辑，例如处理一批 Job
        print(f"✅ 收到通知: pid={notify['pid']}, channel={notify['channel']}, payload={notify['payload']}")

    import threading

    print("🧵 当前线程：", [t.name for t in threading.enumerate()])
    LogUtil.stop()
