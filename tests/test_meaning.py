"""My predictions for our own meaning rules: ours-only domain, no future joins.

The model checks the shape. Our own rules check the meaning.
"""

import datetime as dt
from pathlib import Path

from mailroom.subscribers import review_rows

NEW_SIGNUPS = Path(__file__).resolve().parents[1] / "data" / "new-signups.csv"
RUN_DATE = dt.date(2026, 11, 20)


def test_only_maria_and_ines_pass_the_meaning_rules() -> None:
    accepted, _problems = review_rows(NEW_SIGNUPS, run_date=RUN_DATE)
    assert [subscriber.email for subscriber in accepted] == [
        "maria.ortiz@example.com",
        "ines.carvalho@example.com",
    ]


def test_sara_is_rejected_for_a_domain_that_is_not_ours() -> None:
    _accepted, problems = review_rows(NEW_SIGNUPS, run_date=RUN_DATE)
    sara = [problem for problem in problems if problem.row == 2]
    assert len(sara) == 1
    assert sara[0].field == "email"
    assert "not ours" in sara[0].reason


def test_tom_is_rejected_for_joining_after_the_run_date() -> None:
    _accepted, problems = review_rows(NEW_SIGNUPS, run_date=RUN_DATE)
    tom = [problem for problem in problems if problem.row == 3]
    assert len(tom) == 1
    assert tom[0].field == "joined_on"
    assert "after the run date" in tom[0].reason
