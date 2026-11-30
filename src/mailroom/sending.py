"""Sending one email to the practice mail server. Guards before requests."""

import os
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx

FROM_ADDRESS = "onboarding@resend.dev"
OUR_DOMAINS = ("example.com", "resend.dev")


class Refused(Exception):
    """A guard refused this send before any request was made."""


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
    body = response.json()
    return response.status_code, body.get("id", "")


def email_status(client: httpx.Client, email_id: str) -> tuple[int, str]:
    """GET the email back and read its status field."""
    response = client.get(f"/emails/{email_id}")
    body = response.json()
    return response.status_code, body.get("status", "")
