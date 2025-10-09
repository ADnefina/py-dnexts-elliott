from dependency_injector import containers, providers

from .pg_price_service import PgPriceService


class Container(containers.DeclarativeContainer):

    #   数据库操作不需要 Factory 模式
    # pg_price_service = providers.Singleton(PgPriceService)
    pg_price_service = providers.Factory(PgPriceService)
