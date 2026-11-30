"""One test per behavior, named for the behavior."""

import datetime as dt
from pathlib import Path

import mailroom

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "subscribers.csv"
RUN_DATE = dt.date(2026, 11, 20)


def test_total_subscribers_is_24() -> None:
    assert mailroom.total(mailroom.read_subscribers(DATA_FILE)) == 24


def test_each_group_has_8() -> None:
    counts = mailroom.count_by_group(mailroom.read_subscribers(DATA_FILE))
    assert counts == {"steep-club": 8, "waitlist": 8, "gift-buyers": 8}


def test_consent_count_is_19() -> None:
    assert mailroom.count_consent(mailroom.read_subscribers(DATA_FILE)) == 19


def test_joined_in_last_30_days_is_7() -> None:
    rows = mailroom.joined_in_last_days(
        mailroom.read_subscribers(DATA_FILE), days=30, run_date=RUN_DATE
    )
    assert len(rows) == 7


def test_the_30_day_edge_is_inclusive() -> None:
    """Someone who joined on 2026-10-21, exactly 30 days back, counts."""
    rows = mailroom.joined_in_last_days(
        mailroom.read_subscribers(DATA_FILE), days=30, run_date=RUN_DATE
    )
    assert "2026-10-21" in [row["joined_on"] for row in rows]


def test_joined_since_an_exact_date() -> None:
    rows = mailroom.joined_since(mailroom.read_subscribers(DATA_FILE), dt.date(2026, 10, 1))
    assert len(rows) == 8
