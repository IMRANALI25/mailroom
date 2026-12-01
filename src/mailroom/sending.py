"""Sending one email to the practice mail server. Guards before requests."""

import asyncio
import hashlib
import os
import time
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel, Field

from mailroom.plan import PlanEntry

FROM_ADDRESS = "onboarding@resend.dev"
OUR_DOMAINS = ("example.com", "resend.dev")

# The retry: at most 3 tries, waits growing 0.5 s then 1.0 s.
DEFAULT_WAITS = (0.5, 1.0)
RETRYABLE_EXCEPTIONS = (httpx.ConnectError, httpx.TimeoutException)


class Refused(Exception):
    """A guard refused this send before any request was made."""


class SendError(Exception):
    """The server said no. Each status gets its own plain message."""


def no_connection_message(url: str) -> str:
    """What to tell the user when nothing answers on the port."""
    return (
        f"the practice server is not running at {url} - "
        "start it with: npx emulate@0.12.3 start --service resend"
    )


def server_said(response: httpx.Response) -> SendError:
    """The message for each status, on purpose. A 4xx is never retried."""
    body = response.json()
    server_message = body.get("message", response.text)
    if response.status_code == 422:
        return SendError(f"the server refused the email (422): {server_message}")
    if response.status_code == 401:
        return SendError(
            f"the server did not accept the key (401): {server_message} - check RESEND_API_KEY"
        )
    if response.status_code == 404:
        return SendError(f"that id is unknown to the server (404): {server_message}")
    return SendError(f"the server answered {response.status_code}: {server_message}")


@dataclass
class MailServer:
    """Where emails go, and the key that opens the door."""

    url: str
    key: str

    @classmethod
    def from_env(cls) -> "MailServer":
        """The key and the address come from the environment, never from code."""
        return cls(
            url=os.environ.get("RESEND_API_URL", "http://localhost:4000"),
            key=os.environ.get("RESEND_API_KEY", "re_practice"),
        )


def require_localhost(url: str) -> None:
    """Sending works only against localhost."""
    host = urlparse(url).hostname
    if host not in ("localhost", "127.0.0.1", "::1"):
        raise Refused(f"{url} is not localhost - sending works only against localhost")


def require_our_recipient(to: str) -> None:
    """Never a real person's email: @example.com and @resend.dev only."""
    domain = to.rsplit("@", 1)[1] if "@" in to else ""
    if domain not in OUR_DOMAINS:
        raise Refused(f"{to} is not ours - recipients must be @example.com or @resend.dev")


# The guard a Claude Code hook calls (step 25). One copy of the rule: ours.

GUARD_TOOLS = ("send-email", "send-batch-emails")
GUARD_FIELDS = ("to", "cc", "bcc")


class GuardCall(BaseModel):
    """One tool call from a hook, read as JSON from standard input."""

    tool_name: str = ""
    tool_input: dict[str, object] = Field(default_factory=dict)


def _addresses(value: object) -> list[str]:
    """to, cc and bcc each hold one address, or a list of them."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, str)]
    return []


def guard_tool_call(call: GuardCall) -> list[str]:
    """Every recipient in the call goes through the recipient rule.

    A tool the guard does not know passes: it carries no recipients.
    """
    if call.tool_name not in GUARD_TOOLS:
        return []
    problems: list[str] = []
    for field in GUARD_FIELDS:
        for address in _addresses(call.tool_input.get(field)):
            try:
                require_our_recipient(address)
            except Refused as error:
                problems.append(str(error))
    return problems


def send_one(
    server: MailServer, client: httpx.Client, to: str, subject: str, text: str
) -> tuple[int, str]:
    """POST one email. The guards run before any request. Returns (status, id)."""
    require_localhost(str(client.base_url) or server.url)
    require_our_recipient(to)
    response = client.post(
        "/emails",
        json={"from": FROM_ADDRESS, "to": to, "subject": subject, "text": text},
        headers={"Authorization": f"Bearer {server.key}"},
    )
    if response.status_code >= 400:
        raise server_said(response)
    body = response.json()
    return response.status_code, body.get("id", "")


def email_status(client: httpx.Client, email_id: str) -> tuple[int, str]:
    """GET the email back and read its status field."""
    response = client.get(f"/emails/{email_id}")
    if response.status_code >= 400:
        raise server_said(response)
    body = response.json()
    return response.status_code, body.get("status", "")


def idempotency_key(issue_subject: str, to: str) -> str:
    """The same email maps to the same key, so a retry cannot send twice."""
    digest = hashlib.sha256(f"{issue_subject}|{to}".encode("utf-8")).hexdigest()
    return digest[:32]


def _retryable(response: httpx.Response) -> bool:
    """Only what can succeed later: a 429 or a 5xx. Never a 4xx."""
    return response.status_code == 429 or response.status_code >= 500


def _log_retry(log, attempt: int, waits: tuple[float, ...]) -> None:
    if log is not None:
        log((attempt + 1, waits[attempt]))


def send_one_with_retry(
    server: MailServer,
    client: httpx.Client,
    to: str,
    subject: str,
    text: str,
    key: str,
    waits: tuple[float, ...] = DEFAULT_WAITS,
    log=None,
) -> tuple[int, str]:
    """POST one email. A 4xx fails at once; the retryable kinds get 3 tries."""
    for attempt in range(len(waits) + 1):
        try:
            response = client.post(
                "/emails",
                json={"from": FROM_ADDRESS, "to": to, "subject": subject, "text": text},
                headers={
                    "Authorization": f"Bearer {server.key}",
                    "Idempotency-Key": key,
                },
            )
        except RETRYABLE_EXCEPTIONS:
            if attempt == len(waits):
                raise
            _log_retry(log, attempt, waits)
            time.sleep(waits[attempt])
            continue
        if response.status_code >= 400:
            if not _retryable(response) or attempt == len(waits):
                raise server_said(response)
            _log_retry(log, attempt, waits)
            time.sleep(waits[attempt])
            continue
        return response.status_code, response.json().get("id", "")
    raise SendError("the server never answered")  # pragma: no cover - loop always returns


async def send_one_async(
    server: MailServer,
    client: httpx.AsyncClient,
    to: str,
    subject: str,
    text: str,
    latency: float = 0.0,
    key: str | None = None,
    waits: tuple[float, ...] = DEFAULT_WAITS,
    log=None,
) -> tuple[int, str]:
    """POST one email, after a wait that stands in for the internet.

    Same retry as the sync send: a 4xx fails at once, the retryable kinds
    get at most 3 tries with growing waits.
    """
    require_localhost(str(client.base_url) or server.url)
    require_our_recipient(to)
    headers = {
        "Authorization": f"Bearer {server.key}",
        "Idempotency-Key": key or idempotency_key(subject, to),
    }
    if latency > 0:
        await asyncio.sleep(latency)
    for attempt in range(len(waits) + 1):
        try:
            response = await client.post(
                "/emails",
                json={"from": FROM_ADDRESS, "to": to, "subject": subject, "text": text},
                headers=headers,
            )
        except RETRYABLE_EXCEPTIONS:
            if attempt == len(waits):
                raise
            _log_retry(log, attempt, waits)
            await asyncio.sleep(waits[attempt])
            continue
        if response.status_code >= 400:
            if not _retryable(response) or attempt == len(waits):
                raise server_said(response)
            _log_retry(log, attempt, waits)
            await asyncio.sleep(waits[attempt])
            continue
        return response.status_code, response.json().get("id", "")
    raise SendError("the server never answered")  # pragma: no cover - loop always returns


async def email_status_async(client: httpx.AsyncClient, email_id: str) -> str:
    """GET the email back and read its status field (async twin)."""
    response = await client.get(f"/emails/{email_id}")
    if response.status_code >= 400:
        raise server_said(response)
    return response.json().get("status", "")


async def send_plan(
    server: MailServer,
    client: httpx.AsyncClient,
    entries: list[PlanEntry],
    latency: float = 0.0,
    at_once: int = 0,
    waits: tuple[float, ...] = DEFAULT_WAITS,
    log=None,
) -> list[str]:
    """Send every entry, one by one or at most `at_once` at a time.

    Every entry goes with its own idempotency key. The results come back
    in the plan's order, whoever finishes first.
    """

    async def one(entry: PlanEntry) -> str:
        _status, email_id = await send_one_async(
            server,
            client,
            entry.to,
            entry.subject,
            entry.text,
            latency,
            key=idempotency_key(entry.subject, entry.to),
            waits=waits,
            log=log,
        )
        return email_id

    if at_once <= 0:
        return [await one(entry) for entry in entries]
    semaphore = asyncio.Semaphore(at_once)

    async def limited(entry: PlanEntry) -> str:
        async with semaphore:
            return await one(entry)

    return list(await asyncio.gather(*(limited(entry) for entry in entries)))
