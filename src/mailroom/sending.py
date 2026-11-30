"""Sending one email to the practice mail server. Guards before requests."""

import asyncio
import os
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx

from mailroom.plan import PlanEntry

FROM_ADDRESS = "onboarding@resend.dev"
OUR_DOMAINS = ("example.com", "resend.dev")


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


async def send_one_async(
    server: MailServer,
    client: httpx.AsyncClient,
    to: str,
    subject: str,
    text: str,
    latency: float = 0.0,
) -> tuple[int, str]:
    """POST one email, after a wait that stands in for the internet."""
    require_localhost(str(client.base_url) or server.url)
    require_our_recipient(to)
    if latency > 0:
        await asyncio.sleep(latency)
    response = await client.post(
        "/emails",
        json={"from": FROM_ADDRESS, "to": to, "subject": subject, "text": text},
        headers={"Authorization": f"Bearer {server.key}"},
    )
    if response.status_code >= 400:
        raise server_said(response)
    return response.status_code, response.json().get("id", "")


async def send_plan(
    server: MailServer,
    client: httpx.AsyncClient,
    entries: list[PlanEntry],
    latency: float = 0.0,
    at_once: int = 0,
) -> list[str]:
    """Send every entry, one by one or at most `at_once` at a time.

    The results come back in the plan's order, whoever finishes first.
    """

    async def one(entry: PlanEntry) -> str:
        _status, email_id = await send_one_async(
            server, client, entry.to, entry.subject, entry.text, latency
        )
        return email_id

    if at_once <= 0:
        return [await one(entry) for entry in entries]
    semaphore = asyncio.Semaphore(at_once)

    async def limited(entry: PlanEntry) -> str:
        async with semaphore:
            return await one(entry)

    return list(await asyncio.gather(*(limited(entry) for entry in entries)))
