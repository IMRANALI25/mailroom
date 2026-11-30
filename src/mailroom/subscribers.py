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


def review_rows(path: Path) -> tuple[list[Subscriber], list[RowProblem]]:
    """Read a signup file through the model: accepted subscribers and problems.

    Row numbers count data rows — the first row under the header is row 1.
    """
    accepted: list[Subscriber] = []
    problems: list[RowProblem] = []
    with open(path, encoding="utf-8", newline="") as file:
        for number, row in enumerate(csv.DictReader(file), start=1):
            try:
                accepted.append(Subscriber.from_row(row))
            except ValidationError as error:
                for one in error.errors():
                    field = one["loc"][0] if one["loc"] else "row"
                    problems.append(RowProblem(number, str(field), one["msg"]))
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
