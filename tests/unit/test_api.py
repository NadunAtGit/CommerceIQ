"""Check the web service with fakes instead of databases and models."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from redis import ConnectionError as NoRedis

from commerceiq.api.app import COOKIE, NOT_NOW, Services, create_app
from commerceiq.api.sessions import Visitor
from commerceiq.generation.answerer import AnswerError

LOGIN = {"email": "a@example.com", "password": "right"}
SIGN_UP = {"name": "Nila", "email": "nila@example.com", "password": "a long password"}


class FakeSessions:
    def __init__(self) -> None:
        self.visitors = {}
        self.attempts_left = 5
        self.sign_ups_left = 2

    def start(self, customer_id):
        self.visitors["token"] = Visitor(customer_id, "talk")
        return "token"

    def find(self, token):
        return self.visitors.get(token)

    def end(self, token):
        self.visitors.pop(token, None)

    def may_try(self, email):
        self.attempts_left -= 1
        return self.attempts_left >= 0

    def may_sign_up(self):
        self.sign_ups_left -= 1
        return self.sign_ups_left >= 0

    def forget_attempts(self, email):
        self.attempts_left = 5


class FakeDesk:
    """Remember for whom it was made, and what was asked."""

    def __init__(self) -> None:
        self.made_for = []
        self.error = None

    def make(self, customer_id, conversation_id):
        self.made_for.append((customer_id, conversation_id))
        return self

    def answer(self, question):
        if self.error:
            raise self.error
        chunk = SimpleNamespace(search_text="Return Policy > 2. Time\n30 days")
        return {"question": question, "text": "30 days [1].", "citations": {1: chunk}}


@pytest.fixture
def desk():
    return FakeDesk()


@pytest.fixture
def client(desk):
    services = Services(
        sessions=FakeSessions(),
        check_login=lambda email, password: 4 if password == "right" else None,
        sign_up=lambda name, email, password: None if "taken" in email else 11,
        make_desk=desk.make,
        secure_cookie=False,
    )
    return TestClient(create_app(services))


def test_a_customer_can_sign_in_chat_and_sign_out(client, desk):
    reply = client.post("/login", json=LOGIN)
    assert reply.status_code == 204
    cookie = reply.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie

    assert client.post("/chat", json={"text": "How long?"}).json() == {
        "text": "30 days [1].",
        "understood_as": "How long?",
        "sources": [{"number": 1, "title": "Return Policy > 2. Time"}],
    }
    assert desk.made_for == [(4, "talk")]

    client.post("/logout")
    client.cookies.set(COOKIE, "token")  # an old copy of the cookie
    assert client.post("/chat", json={"text": "Hi"}).status_code == 401


def test_without_a_login_nobody_can_chat(client, desk):
    assert client.post("/chat", json={"text": "Hi"}).status_code == 401
    assert desk.made_for == []


def test_the_customer_cannot_choose_another_customer(client, desk):
    client.post("/login", json=LOGIN)
    client.post("/chat?customer_id=9", json={"text": "Hi", "customer_id": 9})
    assert desk.made_for == [(4, "talk")]


def test_passwords_cannot_be_guessed_forever(client):
    wrong = LOGIN | {"password": "wrong"}
    replies = [client.post("/login", json=wrong).status_code for _ in range(6)]
    assert replies == [401] * 5 + [429]


@pytest.mark.parametrize("error", [AnswerError("secret detail"), NoRedis("host")])
def test_an_error_gives_a_friendly_answer_without_details(client, desk, error):
    client.post("/login", json=LOGIN)
    desk.error = error
    reply = client.post("/chat", json={"text": "Hi"})
    assert (reply.status_code, reply.json()) == (503, {"detail": NOT_NOW})


def test_a_password_is_never_repeated_in_an_error(client):
    reply = client.post("/login", json={"password": "my-secret" * 50})
    assert reply.status_code == 422
    assert "my-secret" not in reply.text


def test_a_new_customer_is_signed_in_at_once(client, desk):
    assert client.post("/sign-up", json=SIGN_UP).status_code == 204
    client.post("/chat", json={"text": "Hi"})
    assert desk.made_for == [(11, "talk")]


def test_an_email_can_have_only_one_account(client):
    reply = client.post("/sign-up", json=SIGN_UP | {"email": "taken@example.com"})
    assert reply.status_code == 409
    assert "set-cookie" not in reply.headers


@pytest.mark.parametrize(
    "wrong", [{"password": "too short"}, {"email": "no-at-sign"}, {"name": "  "}]
)
def test_a_wrong_sign_up_form_is_refused(client, wrong):
    reply = client.post("/sign-up", json=SIGN_UP | wrong)
    assert (reply.status_code, "too short" in reply.text) == (422, False)


def test_a_script_cannot_create_accounts_forever(client):
    replies = [client.post("/sign-up", json=SIGN_UP).status_code for _ in range(3)]
    assert replies == [204, 204, 429]
