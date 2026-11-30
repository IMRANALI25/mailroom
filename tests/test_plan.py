"""My predictions for the dry run: a plan of one entry per subscriber."""

import datetime as dt
import json
from pathlib import Path

from mailroom.plan import Plan, make_plan, read_plan
from mailroom import read_subscribers

ISSUE_01 = (Path(__file__).resolve().parents[1] / "issues" / "issue-01.md").read_text(
    encoding="utf-8"
)
SUBSCRIBERS = read_subscribers()
RUN_DATE = dt.date(2026, 12, 7)

BAD_SUBJECT = (
    "Subject: " + "x" * 51 + "\n"
    "Preview: a short preview\n"
    "\n"
    "Hi {{first_name}},\n"
    "[a](https://kettlebird.example/a)\n"
    "Unsubscribe: {{unsubscribe_url}}\n"
)


def a_plan() -> Plan:
    plan, _problems = make_plan(ISSUE_01, SUBSCRIBERS, RUN_DATE)
    assert plan is not None
    return plan


def test_one_entry_per_subscriber() -> None:
    plan = a_plan()
    assert len(plan.entries) == 24


def test_the_first_entry_goes_to_ayesha_with_her_name() -> None:
    plan = a_plan()
    first = plan.entries[0]
    assert first.to == "ayesha.khan@example.com"
    assert "Hi Ayesha," in first.text
    assert first.subject == "The Steep Club opens Monday"


def test_no_placeholder_is_left_unfilled() -> None:
    plan = a_plan()
    for entry in plan.entries:
        assert "{{" not in entry.text
        assert "{{" not in entry.subject
        assert "12 Leaf Lane, Portland, OR 97201" in entry.text
        assert "https://kettlebird.example/unsubscribe" in entry.text


def test_an_issue_that_fails_the_check_writes_no_plan() -> None:
    plan, problems = make_plan(BAD_SUBJECT, SUBSCRIBERS, RUN_DATE)
    assert plan is None
    assert len(problems) == 1
    assert "too long" in problems[0]


def test_the_plan_round_trips_through_the_model(tmp_path: Path) -> None:
    plan = a_plan()
    path = tmp_path / "plan.json"
    path.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    read_back, problems = read_plan(path)
    assert problems == []
    assert read_back is not None
    assert read_back.run_date == RUN_DATE
    assert len(read_back.entries) == 24


def test_an_edited_subject_is_caught_on_the_way_back(tmp_path: Path) -> None:
    plan = a_plan()
    plan.entries[3].subject = "y" * 60
    path = tmp_path / "plan.json"
    path.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    _read_back, problems = read_plan(path)
    assert len(problems) == 1
    assert "too long" in problems[0]
    assert "60 > 50" in problems[0]
