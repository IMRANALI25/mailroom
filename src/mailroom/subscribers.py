"""Reading and counting the subscribers. A subscriber is a thing, not a row."""

import csv
import datetime as dt
from dataclasses import dataclass
from pathlib import Path

from mailroom import dates

DATA_FILE = Path("data/subscribers.csv")
GROUPS = ("steep-club", "waitlist", "gift-buyers")


@dataclass
class Subscriber:
    first_name: str
    last_name: str
    email: str
    group: str
    joined_on: dt.date
    consent: str

    @classmethod
    def from_row(cls, row: dict[str, str]) -> "Subscriber":
        return cls(
            first_name=row["first_name"],
            last_name=row["last_name"],
            email=row["email"],
            group=row["group"],
            joined_on=dates.parse_date(row["joined_on"]),
            consent=row["consent"],
        )

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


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
