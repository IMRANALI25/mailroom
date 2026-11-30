"""The text-for-a-date mistake, caught before the code runs."""

import datetime as dt

from mailroom import Subscriber, joined_in_last_days


def test_a_text_run_date_is_refused_before_running() -> None:
    """Pyright refuses this call, so the mistake never reaches the line.

    The teammate's call was: joined_in_last_days(subscribers, days=30,
    run_date="2026-11-20"). The fix is the call, not the hint: hand over a
    real date, parsed once at the edge (the command line).
    """
    subscribers = [Subscriber(
        first_name="Maya",
        last_name="Lund",
        email="maya.lund@example.com",
        group="waitlist",
        joined_on=dt.date(2026, 11, 1),
        consent="yes",
    )]
    run_date = dt.date.fromisoformat("2026-11-20")
    new = joined_in_last_days(subscribers, days=30, run_date=run_date)
    assert len(new) == 1
