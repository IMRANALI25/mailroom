"""Break it: what happens when the run date arrives as text?"""

import datetime as dt

from mailroom import joined_in_last_days


def test_run_date_as_text() -> None:
    rows = [{"joined_on": "2026-11-01"}]
    # A teammate passes the date as text. Run it and see what happens.
    new = joined_in_last_days(rows, days=30, run_date="2026-11-20")
    assert len(new) == 1
    assert dt.date.fromisoformat("2026-11-20")
