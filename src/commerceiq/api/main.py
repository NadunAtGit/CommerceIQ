"""Start the web service with the real parts."""

from functools import partial

from fastapi import FastAPI

from commerceiq.api.app import Services, create_app
from commerceiq.api.sessions import Sessions
from commerceiq.config.settings import Settings
from commerceiq.database.connection import connect_for_login
from commerceiq.database.login import check_login, sign_up
from commerceiq.memory.conversation import connect_to_redis
from commerceiq.orchestration.factory import FrontDeskFactory


def build_app() -> FastAPI:
    settings = Settings()
    login_database = connect_for_login(settings)
    services = Services(
        sessions=Sessions(connect_to_redis(settings.redis_url)),
        check_login=partial(check_login, login_database),
        sign_up=partial(sign_up, login_database),
        make_desk=FrontDeskFactory(settings).make,
        secure_cookie=settings.app_env != "development",
    )
    return create_app(services)
