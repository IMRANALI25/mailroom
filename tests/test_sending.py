"""My predictions for sending: 200 and an id, guards before any request.

The tests run against httpx.MockTransport — the server is never needed.
"""

import httpx
import pytest

from mailroom.sending import MailServer, Refused, email_status, send_one

SERVER = MailServer(url="http://localhost:4000", key="re_practice")


def a_client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler), base_url=SERVER.url)


def test_a_good_email_is_posted_with_from_to_subject_and_text() -> None:
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["method"] = request.method
        seen["path"] = request.url.path
        seen["auth"] = request.headers.get("Authorization")
        seen["body"] = request.read()
        return httpx.Response(200, json={"id": "email-1"})

    status, email_id = send_one(
        SERVER,
        a_client(handler),
        to="delivered@resend.dev",
        subject="The Steep Club opens Monday",
        text="Hi there,",
    )
    assert (status, email_id) == (200, "email-1")
    assert seen["method"] == "POST"
    assert seen["path"] == "/emails"
    assert seen["auth"] == "Bearer re_practice"
    assert b'"from":"onboarding@resend.dev"' in seen["body"]
    assert b'"to":"delivered@resend.dev"' in seen["body"]


def test_the_email_is_fetched_back_with_its_status() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/emails/email-1"
        return httpx.Response(200, json={"id": "email-1", "status": "sent"})

    status, email_status_text = email_status(a_client(handler), "email-1")
    assert status == 200
    assert email_status_text == "sent"


def test_a_gmail_recipient_is_refused_before_any_request() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("a request was made, but the guard should have stopped it")

    with pytest.raises(Refused) as raised:
        send_one(
            SERVER,
            a_client(handler),
            to="sara.ali@gmail.com",
            subject="s",
            text="t",
        )
    assert "not ours" in str(raised.value)


def test_a_real_service_address_is_refused() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("a request was made, but the guard should have stopped it")

    client = httpx.Client(
        transport=httpx.MockTransport(handler), base_url="https://api.resend.com"
    )
    with pytest.raises(Refused) as raised:
        send_one(SERVER, client, to="delivered@resend.dev", subject="s", text="t")
    assert "only against localhost" in str(raised.value)


def test_the_server_settings_come_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RESEND_API_URL", "http://localhost:5000")
    monkeypatch.setenv("RESEND_API_KEY", "re_test_key")
    server = MailServer.from_env()
    assert server.url == "http://localhost:5000"
    assert server.key == "re_test_key"

    monkeypatch.delenv("RESEND_API_URL", raising=False)
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    defaults = MailServer.from_env()
    assert defaults.url == "http://localhost:4000"
    assert defaults.key == "re_practice"
