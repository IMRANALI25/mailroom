"""My predictions for the retry: only what can succeed later, at most 3 tries.

Every send carries an idempotency key. The waits are injected so the tests
stay fast; the recorded waits are the real ones the command will sleep.
"""

import httpx
import pytest

from mailroom.sending import (
    DEFAULT_WAITS,
    MailServer,
    SendError,
    idempotency_key,
    send_one_with_retry,
)

SERVER = MailServer(url="http://localhost:4000", key="re_practice")


def a_client(responses: list, seen: list) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if seen_index(seen) <= len(responses):
            answer = responses[len(seen) - 1]
        else:
            answer = responses[-1]
        if isinstance(answer, Exception):
            raise answer
        return answer

    return httpx.Client(transport=httpx.MockTransport(handler), base_url=SERVER.url)


def seen_index(seen: list) -> int:
    return len(seen)


def send(client: httpx.Client, log: list, key: str = "key-1") -> tuple:
    return send_one_with_retry(
        SERVER,
        client,
        to="delivered@resend.dev",
        subject="s",
        text="t",
        idempotency_key=key,
        waits=(0.001, 0.002),
        log=log.append,
    )


def test_a_5xx_is_retried_and_then_succeeds() -> None:
    seen: list = []
    log: list = []
    status, email_id = send(a_client([httpx.Response(500, json={}), httpx.Response(200, json={"id": "ok-1"})], seen), log)
    assert (status, email_id) == (200, "ok-1")
    assert len(seen) == 2


def test_a_429_is_retried_and_then_succeeds() -> None:
    seen: list = []
    status, email_id = send(a_client([httpx.Response(429, json={}), httpx.Response(200, json={"id": "ok-2"})], seen), [])
    assert email_id == "ok-2"
    assert len(seen) == 2


def test_a_4xx_is_never_retried() -> None:
    seen: list = []
    with pytest.raises(SendError) as raised:
        send(a_client([httpx.Response(422, json={"message": "Missing required field: subject"})], seen), [])
    assert len(seen) == 1
    assert "422" in str(raised.value)


def test_no_connection_is_retried() -> None:
    seen: list = []
    status, email_id = send(
        a_client([httpx.ConnectError("connection refused"), httpx.Response(200, json={"id": "ok-3"})], seen),
        [],
    )
    assert email_id == "ok-3"
    assert len(seen) == 2


def test_at_most_three_tries_with_growing_waits() -> None:
    seen: list = []
    log: list = []
    with pytest.raises(SendError) as raised:
        send(a_client([httpx.Response(500, json={}), httpx.Response(500, json={}), httpx.Response(500, json={})], seen), log)
    assert len(seen) == 3
    assert str(raised.value).startswith("the server answered 500")
    assert [(number, wait) for number, wait in log] == [(1, 0.001), (2, 0.002)]
    assert DEFAULT_WAITS == (0.5, 1.0)  # the real waits grow


def test_every_send_carries_an_idempotency_key_from_issue_and_recipient() -> None:
    seen: list = []
    send(a_client([httpx.Response(200, json={"id": "ok-4"})], seen), [], key="abc-123")
    assert seen[0].headers.get("Idempotency-Key") == "abc-123"
    a = idempotency_key("The Steep Club opens Monday", "ayesha.khan@example.com")
    b = idempotency_key("The Steep Club opens Monday", "ayesha.khan@example.com")
    c = idempotency_key("The Steep Club opens Monday", "jonas.berg@example.com")
    assert a == b  # stable: the same email maps to the same key
    assert a != c  # the recipient changes the key
