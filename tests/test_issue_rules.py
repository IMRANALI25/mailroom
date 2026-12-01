"""My cases for rules 2 to 5 of docs/email-rules.md. Answers are mine."""

from pathlib import Path

from mailroom import check_issue

ISSUE_01 = (Path(__file__).resolve().parents[1] / "issues" / "issue-01.md").read_text(
    encoding="utf-8"
)

# A 91-character preview value, one character over the limit of 90.
LONG_PREVIEW = "Preview: " + "p" * 91


def test_issue_01_follows_every_rule() -> None:
    assert check_issue(ISSUE_01) == []


def test_a_91_character_preview_is_a_problem() -> None:
    text = "Subject: hi\n" + LONG_PREVIEW + "\n\nHi {{first_name}},\n\n[text](https://a.example)\n\nUnsubscribe: x\n"
    assert len(LONG_PREVIEW) - len("Preview: ") == 91
    problems = check_issue(text)
    assert len(problems) == 1
    assert "preview" in problems[0]


def test_a_body_without_the_first_name_placeholder_is_a_problem() -> None:
    text = (
        "Subject: hi\nPreview: p\n\nHello reader,\n\n[text](https://a.example)\n\nUnsubscribe: x\n"
    )
    problems = check_issue(text)
    assert len(problems) == 1
    assert "greeting" in problems[0]


def test_two_links_where_one_is_http_is_two_problems() -> None:
    """Rule 7 (step 24): an http link is a problem of its own.

    My call, not the tool's: the old answer ("an http link counts as a
    link") stays true, and the new rule adds its own problem.
    """
    text = (
        "Subject: hi\nPreview: p\n\nHi {{first_name}},\n\n"
        "[one](https://a.example) and [two](http://b.example)\n\nUnsubscribe: x\n"
    )
    problems = check_issue(text)
    assert len(problems) == 2
    assert any("2 links" in problem for problem in problems)
    assert any("not https" in problem for problem in problems)


def test_no_footer_and_no_greeting_is_two_problems() -> None:
    text = "Subject: hi\nPreview: p\n\nJust a body.\n\n[read](https://a.example)\n"
    problems = check_issue(text)
    assert len(problems) == 2
    assert any("greeting" in problem for problem in problems)
    assert any("footer" in problem for problem in problems)
