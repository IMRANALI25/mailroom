"""A subscriber is a thing. An issue is a thing."""

import datetime as dt
from pathlib import Path

from mailroom import Issue, Subscriber, parse_issue

ISSUE_01 = (Path(__file__).resolve().parents[1] / "issues" / "issue-01.md").read_text(
    encoding="utf-8"
)


def a_subscriber() -> Subscriber:
    return Subscriber(
        first_name="Ayesha",
        last_name="Khan",
        email="ayesha.khan@example.com",
        group="steep-club",
        joined_on=dt.date(2026, 3, 2),
        consent="yes",
    )


def test_issue_01_has_exactly_the_kettlebird_link() -> None:
    issue = parse_issue(ISSUE_01)
    assert issue.links == ["https://kettlebird.example/steep-club"]


def test_personalize_puts_the_first_name_in() -> None:
    issue = parse_issue(ISSUE_01)
    text = issue.personalize("Ayesha")
    assert "Hi Ayesha," in text
    assert "{{first_name}}" not in text


def test_personalize_leaves_the_unsubscribe_placeholder_alone() -> None:
    issue = parse_issue(ISSUE_01)
    assert "{{unsubscribe_url}}" in issue.personalize("Ayesha")


def test_full_name_is_first_then_last() -> None:
    assert a_subscriber().full_name == "Ayesha Khan"


def test_print_subscriber_shows_the_fields() -> None:
    line = str(a_subscriber())
    assert "first_name='Ayesha'" in line
    assert "joined_on=datetime.date(2026, 3, 2)" in line
