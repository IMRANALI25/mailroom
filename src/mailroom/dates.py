"""Dates: turning text into dates, the 30-day window, and the next send."""

import datetime as dt


def parse_date(text: str) -> dt.date:
    """Turn ISO text like 2026-11-20 into a date."""
    return dt.date.fromisoformat(text)


def in_last_days(joined_on: dt.date, days: int, run_date: dt.date) -> bool:
    """Whether a join date falls in the last `days` days before the run date.

    The edge is inclusive: the day exactly `days` back counts.
    """
    return joined_on >= run_date - dt.timedelta(days=days)


def next_send(run_date: dt.date) -> dt.date:
    """The first Monday of the month after the run date's month."""
    year, month = run_date.year, run_date.month
    if month == 12:
        year, month = year + 1, 1
    else:
        month += 1
    first = dt.date(year, month, 1)
    return first + dt.timedelta(days=(7 - first.weekday()) % 7)
