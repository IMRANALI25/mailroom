"""My predictions for each kind of failure: its own plain message, no retry.

The 422 body has three fields (statusCode, name, message); Mailroom shows
the server's message. A 4xx is never retried — the request is wrong.
"""

import httpx
import pytest

from mailroom.sending import MailServer, SendError, email_status, no_connection_message, send_one

SERVER = MailServer(url="http://localhost:4000", key="re_practice")


def a_client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler), base_url=SERVER.url)


def test_a_422_shows_the_servers_message() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            422,
            json={
                "statusCode": 422,
                "name": "validation_error",
                "message": "Missing required field: subject",
            },
        )

    with pytest.raises(SendError) as raised:
        send_one(SERVER, a_client(handler), to="delivered@resend.dev", subject="", text="t")
    message = str(raised.value)
    assert "422" in message
    assert "Missing required field: subject" in message


def test_a_404_says_the_id_is_unknown() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            404, json={"statusCode": 404, "name": "not_found", "message": "Email not found"}
        )

    with pytest.raises(SendError) as raised:
        email_status(a_client(handler), "does-not-exist")
    message = str(raised.value)
    assert "404" in message
    assert "unknown" in message


def test_a_401_says_the_key_was_not_accepted() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            401,
            json={"statusCode": 401, "name": "unauthorized", "message": "Invalid API key"},
        )

    with pytest.raises(SendError) as raised:
        send_one(SERVER, a_client(handler), to="delivered@resend.dev", subject="s", text="t")
    message = str(raised.value)
    assert "401" in message
    assert "key" in message


def test_no_connection_names_the_server_and_the_start_hint() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    with pytest.raises(httpx.ConnectError):
        send_one(SERVER, a_client(handler), to="delivered@resend.dev", subject="s", text="t")
    hint = no_connection_message(SERVER.url)
    assert "http://localhost:4000" in hint
    assert "npx emulate@0.12.3 start --service resend" in hint
