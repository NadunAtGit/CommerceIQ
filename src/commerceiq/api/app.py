"""The addresses of the web service: sign up, sign in, chat and sign out."""

import logging
from collections.abc import Callable
from typing import Annotated, NamedTuple

from fastapi import Cookie, Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from groq import APIError
from langsmith import tracing_context
from pydantic import BaseModel, Field, SecretStr
from redis import RedisError
from sqlalchemy.exc import SQLAlchemyError

from commerceiq.api.sessions import SIGNED_IN_FOR, Sessions, Visitor
from commerceiq.generation.answerer import AnswerError
from commerceiq.orchestration.front_desk import FrontDesk
from commerceiq.security.gate import HOTLINE

logger = logging.getLogger(__name__)

COOKIE = "commerceiq_session"
NOT_NOW = f"I can't answer at the moment. If it is urgent, call {HOTLINE}."


class Login(BaseModel):
    email: str = Field(max_length=200)
    password: SecretStr = Field(max_length=200)


class SignUp(BaseModel):
    name: str = Field(max_length=100, pattern=r"\S")  # not only spaces
    email: str = Field(max_length=200, pattern=r"^\s*[^@\s]+@[^@\s]+\.[^@\s]+\s*$")
    password: SecretStr = Field(min_length=12, max_length=200)


class Question(BaseModel):
    text: str = Field(min_length=1, max_length=5000)


class Source(BaseModel):
    number: int
    title: str


class Reply(BaseModel):
    text: str
    understood_as: str
    sources: list[Source]


class Services(NamedTuple):
    """Everything the web service needs. Tests give it fakes."""

    sessions: Sessions
    check_login: Callable[[str, str], int | None]
    sign_up: Callable[[str, str, str], int | None]
    make_desk: Callable[[int, str], FrontDesk]
    secure_cookie: bool


def create_app(services: Services) -> FastAPI:
    app = FastAPI(title="CommerceIQ")

    def signed_in(token: Annotated[str, Cookie(alias=COOKIE)] = "") -> Visitor:
        """Find out who is asking. Only the cookie decides, never the question."""
        visitor = services.sessions.find(token)
        if visitor is None:
            raise HTTPException(401, "Please sign in.")
        return visitor

    def give_cookie(response: Response, customer_id: int) -> None:
        response.set_cookie(
            COOKIE,
            services.sessions.start(customer_id),
            max_age=SIGNED_IN_FOR,
            httponly=True,  # JavaScript cannot read it
            samesite="strict",  # other websites cannot use it
            secure=services.secure_cookie,  # only over https
        )

    @app.exception_handler(AnswerError)
    @app.exception_handler(APIError)
    @app.exception_handler(RedisError)
    @app.exception_handler(SQLAlchemyError)
    def not_now(request: Request, error: Exception) -> JSONResponse:
        # Only the name: the details may contain a customer's data.
        logger.error("%s failed: %s", request.url.path, type(error).__name__)
        return JSONResponse({"detail": NOT_NOW}, status_code=503)

    @app.exception_handler(RequestValidationError)
    def not_valid(request: Request, error: Exception) -> JSONResponse:
        # FastAPI's own answer repeats the input, and that may be a password.
        return JSONResponse({"detail": "This request is not valid."}, status_code=422)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/sign-up", status_code=204)
    def sign_up(form: SignUp, response: Response) -> None:
        if not services.sessions.may_sign_up():
            raise HTTPException(429, "Too many new accounts. Try again in an hour.")
        customer_id = services.sign_up(
            form.name, form.email, form.password.get_secret_value()
        )
        if customer_id is None:
            raise HTTPException(409, "This email already has an account.")
        give_cookie(response, customer_id)

    @app.post("/login", status_code=204)
    def login(form: Login, response: Response) -> None:
        if not services.sessions.may_try(form.email):
            raise HTTPException(429, "Too many attempts. Try again in 15 minutes.")
        customer_id = services.check_login(form.email, form.password.get_secret_value())
        if customer_id is None:
            raise HTTPException(401, "The email or the password is wrong.")
        services.sessions.forget_attempts(form.email)
        give_cookie(response, customer_id)

    @app.post("/logout", status_code=204)
    def logout(
        response: Response, token: Annotated[str, Cookie(alias=COOKIE)] = ""
    ) -> None:
        services.sessions.end(token)
        response.delete_cookie(COOKIE)

    @app.post("/chat")
    def chat(
        question: Question, visitor: Annotated[Visitor, Depends(signed_in)]
    ) -> Reply:
        desk = services.make_desk(visitor.customer_id, visitor.conversation_id)
        with tracing_context(enabled=False):  # order details stay out of LangSmith
            result = desk.answer(question.text)
        return Reply(
            text=result["text"],
            understood_as=result["question"],
            sources=[
                Source(number=number, title=chunk.search_text.splitlines()[0])
                for number, chunk in result.get("citations", {}).items()
            ],
        )

    return app
