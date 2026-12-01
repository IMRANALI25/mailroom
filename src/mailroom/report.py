"""The send report: who got the issue, and who did not."""

import json
from pathlib import Path

from pydantic import BaseModel, EmailStr, ValidationError

from mailroom.subscribers import GROUPS, StopError, Subscriber

SENT_FILE = Path("outbox/sent.json")


class SentEmail(BaseModel):
    """One email that went out, as the server reported it."""

    id: str
    to: EmailStr
    status: str


def read_sent(path: Path, strict: bool = True) -> tuple[list[SentEmail], list[str]]:
    """Read sent.json through the model; strict means one bad row stops everything."""
    data = json.loads(path.read_text(encoding="utf-8"))
    sent: list[SentEmail] = []
    problems: list[str] = []
    for number, entry in enumerate(data, start=1):
        try:
            sent.append(SentEmail.model_validate(entry))
        except ValidationError as error:
            one = error.errors()[0]
            field = one["loc"][0] if one["loc"] else "row"
            message = f"entry {number}: {field}: {one['msg']}"
            if strict:
                raise StopError(message)
            problems.append(message)
    return sent, problems


def report_from(
    sent: list[SentEmail], subscribers: list[Subscriber]
) -> tuple[dict[str, int], list[str]]:
    """How many each group got, and any failure with its recipient."""
    group_of = {sub.email: sub.group for sub in subscribers}
    counts = {group: 0 for group in GROUPS}
    failures: list[str] = []
    for email in sent:
        if email.status != "delivered":
            failures.append(f"{email.to} (status {email.status}, id {email.id})")
            continue
        group = group_of.get(email.to)
        if group is not None:
            counts[group] += 1
    return counts, failures
