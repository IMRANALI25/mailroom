"""Reading and counting the subscribers. The model checks each field's shape."""

import csv
import datetime as dt
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, ValidationError

from mailroom import dates

DATA_FILE = Path("data/subscribers.csv")
GROUPS = ("steep-club", "waitlist", "gift-buyers")
OUR_DOMAINS = ("example.com", "resend.dev")
COLUMNS = ("first_name", "last_name", "email", "group", "joined_on", "consent")


class StopError(Exception):
    """A mistake that stops everything: one plain sentence, exit 2."""


@dataclass
class RowProblem:
    """One row the model refused: where it is, which field, why."""

    row: int
    field: str
    reason: str


class Subscriber(BaseModel):
    """A subscriber. The model checks the shape of every field."""

    first_name: str
    last_name: str
    email: EmailStr
    group: Literal["steep-club", "waitlist", "gift-buyers"]
    joined_on: dt.date
    consent: str = Field(min_length=1)

    @classmethod
    def from_row(cls, row: dict[str, str]) -> "Subscriber":
        return cls.model_validate(row)

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


def meaning_problems(subscriber: Subscriber, run_date: dt.date) -> list[RowProblem]:
    """Our own rules. The model checks the shape; these check the meaning."""
    problems: list[RowProblem] = []
    domain = subscriber.email.rsplit("@", 1)[1]
    if domain not in OUR_DOMAINS:
        problems.append(
            RowProblem(0, "email", f"email domain {domain} is not ours (only {', '.join(OUR_DOMAINS)})")
        )
    if subscriber.joined_on > run_date:
        problems.append(
            RowProblem(0, "joined_on", f"joined_on {subscriber.joined_on} is after the run date {run_date}")
        )
    return problems


def review_rows(
    path: Path, run_date: dt.date | None = None, strict: bool = False
) -> tuple[list[Subscriber], list[RowProblem]]:
    """Read a signup file through the model, then through our own rules.

    Row numbers count data rows — the first row under the header is row 1.
    Without a run date only the model's shape check runs; with one, the
    meaning rules run too (the run date is passed in, never read here).
    A missing file or wrong columns stops everything; strict stops at the
    first row problem.
    """
    if not path.exists():
        raise StopError(f"{path} does not exist")
    accepted: list[Subscriber] = []
    problems: list[RowProblem] = []
    with open(path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        missing = [column for column in COLUMNS if column not in (reader.fieldnames or [])]
        if missing:
            raise StopError(
                f"expected the columns {', '.join(COLUMNS)}, but {', '.join(missing)} is missing"
            )
        for number, row in enumerate(reader, start=1):
            try:
                subscriber = Subscriber.from_row(row)
            except ValidationError as error:
                for one in error.errors():
                    field = one["loc"][0] if one["loc"] else "row"
                    problems.append(RowProblem(number, str(field), one["msg"]))
                if strict:
                    break
                continue
            row_problems = (
                meaning_problems(subscriber, run_date) if run_date is not None else []
            )
            for problem in row_problems:
                problems.append(RowProblem(number, problem.field, problem.reason))
            if strict and row_problems:
                break
            if not row_problems:
                accepted.append(subscriber)
    return accepted, problems


def read_subscribers(path: Path = DATA_FILE) -> list[Subscriber]:
    """Read the subscriber CSV. The file is small, so we keep every row."""
    with open(path, encoding="utf-8", newline="") as file:
        return [Subscriber.from_row(row) for row in csv.DictReader(file)]


def total(subscribers: list[Subscriber]) -> int:
    return len(subscribers)


def count_by_group(subscribers: list[Subscriber]) -> dict[str, int]:
    counts = {group: 0 for group in GROUPS}
    for subscriber in subscribers:
        counts[subscriber.group] = counts.get(subscriber.group, 0) + 1
    return counts


def count_consent(subscribers: list[Subscriber]) -> int:
    """How many subscribers gave consent."""
    return sum(1 for subscriber in subscribers if subscriber.consent == "yes")


def joined_in_last_days(
    subscribers: list[Subscriber], days: int, run_date: dt.date
) -> list[Subscriber]:
    """The subscribers who joined in the last `days` days before the run date.

    The edge is inclusive: the day exactly `days` back counts.
    """
    return [sub for sub in subscribers if dates.in_last_days(sub.joined_on, days, run_date)]


def joined_since(subscribers: list[Subscriber], since: dt.date) -> list[Subscriber]:
    """The subscribers who joined on or after `since`."""
    return [sub for sub in subscribers if sub.joined_on >= since]
