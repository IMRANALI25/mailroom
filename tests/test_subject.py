"""My six subject cases, with the answers I decided. Tests first."""

from mailroom import check_subject, parse_issue

GOOD_SUBJECT = "Subject: The Steep Club opens Monday"
FIFTY_CHARS = "Subject: Your Steep Club box ships on Monday with new teas."
FIFTY_ONE_CHARS = "Subject: Your Steep Club box ships on Monday with fresh teas"


def test_a_good_subject_has_no_problems() -> None:
    assert check_subject(parse_issue(GOOD_SUBJECT)) == []


def test_a_50_character_subject_is_fine() -> None:
    assert len(FIFTY_CHARS) - len("Subject: ") == 50
    assert check_subject(parse_issue(FIFTY_CHARS)) == []


def test_a_51_character_subject_is_too_long() -> None:
    assert len(FIFTY_ONE_CHARS) - len("Subject: ") == 51
    problems = check_subject(parse_issue(FIFTY_ONE_CHARS))
    assert len(problems) == 1
    assert "too long" in problems[0]


def test_an_empty_subject_is_a_problem() -> None:
    problems = check_subject(parse_issue("Subject: "))
    assert len(problems) == 1
    assert "empty" in problems[0]


def test_a_subject_of_only_spaces_is_empty() -> None:
    problems = check_subject(parse_issue("Subject:    "))
    assert len(problems) == 1
    assert "empty" in problems[0]


def test_an_issue_without_a_subject_line_is_missing() -> None:
    problems = check_subject(parse_issue("Preview: nothing here\n\nHi {{first_name}},"))
    assert len(problems) == 1
    assert "missing" in problems[0]
