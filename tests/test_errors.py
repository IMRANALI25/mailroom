"""My predictions for the error design: report rows, stop for a broken file."""

import datetime as dt
from pathlib import Path

import pytest

from mailroom.subscribers import StopError, review_rows

NEW_SIGNUPS = Path(__file__).resolve().parents[1] / "data" / "new-signups.csv"
SUBSCRIBERS = Path(__file__).resolve().parents[1] / "data" / "subscribers.csv"
RUN_DATE = dt.date(2026, 11, 20)


def test_new_signups_gives_two_good_subscribers_and_six_problems() -> None:
    accepted, problems = review_rows(NEW_SIGNUPS, run_date=RUN_DATE)
    assert len(accepted) == 2
    assert len(problems) == 6


def test_every_problem_names_its_row_and_field() -> None:
    _accepted, problems = review_rows(NEW_SIGNUPS, run_date=RUN_DATE)
    for problem in problems:
        assert problem.row >= 2
        assert problem.field != ""


def test_the_master_list_reviews_clean() -> None:
    accepted, problems = review_rows(SUBSCRIBERS, run_date=RUN_DATE)
    assert len(accepted) == 24
    assert problems == []


def test_a_missing_file_stops_everything_with_one_sentence() -> None:
    with pytest.raises(StopError) as raised:
        review_rows(Path("data/nope.csv"), run_date=RUN_DATE)
    message = str(raised.value)
    assert "does not exist" in message
    assert "\n" not in message


def test_wrong_columns_stop_everything(tmp_path: Path) -> None:
    bad = tmp_path / "bad-columns.csv"
    bad.write_text(
        "name,mail,group,joined,consent\n"
        "Maya,Lund,maya.lund@example.com,waitlist,2026-11-01,yes\n",
        encoding="utf-8",
    )
    with pytest.raises(StopError) as raised:
        review_rows(bad, run_date=RUN_DATE)
    message = str(raised.value)
    assert "first_name" in message
    assert "\n" not in message


def test_strict_stops_at_the_first_problem() -> None:
    accepted, problems = review_rows(NEW_SIGNUPS, run_date=RUN_DATE, strict=True)
    assert [subscriber.email for subscriber in accepted] == ["maria.ortiz@example.com"]
    assert len(problems) == 1
    assert problems[0].row == 2
