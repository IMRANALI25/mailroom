"""Dates: turning text into dates, the 30-day window, and the next send."""

import datetime as dt


def parse_date(text: str) -> dt.date:
    """Turn ISO text like 2026-11-20 into a date."""
    return dt.date.fromisoformat(text)


def joined_in_last_days(
    rows: list[dict[str, str]], days: int, run_date: dt.date
) -> list[dict[str, str]]:
    """The subscribers who joined in the last `days` days before the run date.

    The edge is inclusive: the day exactly `days` back counts.
    """
    start = run_date - dt.timedelta(days=days)
    return [row for row in rows if parse_date(row["joined_on"]) >= start]


def joined_since(rows: list[dict[str, str]], since: dt.date) -> list[dict[str, str]]:
    """The subscribers who joined on or after `since`."""
    return [row for row in rows if parse_date(row["joined_on"]) >= since]


def next_send(run_date: dt.date) -> dt.date:
    """The first Monday of the month after the run date's month."""
    year, month = run_date.year, run_date.month
    if month == 12:
        year, month = year + 1, 1
    else:
        month += 1
    first = dt.date(year, month, 1)
    return first + dt.timedelta(days=(7 - first.weekday()) % 7)
