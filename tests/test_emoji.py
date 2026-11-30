"""My decision from step 7: length counts what Python's len() counts."""

from mailroom import check_subject, parse_issue

EMOJI_SUBJECT = "Subject: 👍🏽 Thanks for joining"


def test_the_emoji_subject_is_21_characters_for_len() -> None:
    subject = EMOJI_SUBJECT.removeprefix("Subject: ")
    assert len(subject) == 21


def test_the_21_character_emoji_subject_has_no_problems() -> None:
    assert check_subject(parse_issue(EMOJI_SUBJECT)) == []


def test_a_51_len_emoji_subject_is_still_too_long() -> None:
    long = "Subject: 👍🏽" + " T" * 24 + "!"
    assert len(long.removeprefix("Subject: ")) == 51
    problems = check_subject(parse_issue(long))
    assert len(problems) == 1
    assert "too long" in problems[0]
