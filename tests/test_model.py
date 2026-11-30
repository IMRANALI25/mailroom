"""My predictions for data/new-signups.csv, as tests. Answers are mine."""

from pathlib import Path

from mailroom.subscribers import review_rows

NEW_SIGNUPS = Path(__file__).resolve().parents[1] / "data" / "new-signups.csv"


def accepted_emails() -> list[str]:
    accepted, _problems = review_rows(NEW_SIGNUPS)
    return [subscriber.email for subscriber in accepted]


def test_the_model_accepts_maria_sara_tom_and_ines() -> None:
    assert accepted_emails() == [
        "maria.ortiz@example.com",
        "sara.ali@gmail.com",
        "tom.doyle@example.com",
        "ines.carvalho@example.com",
    ]


def test_omar_is_rejected_for_his_email() -> None:
    _accepted, problems = review_rows(NEW_SIGNUPS)
    omar = [problem for problem in problems if problem.row == 5]
    assert len(omar) == 1
    assert omar[0].field == "email"


def test_lena_is_rejected_for_her_group() -> None:
    _accepted, problems = review_rows(NEW_SIGNUPS)
    lena = [problem for problem in problems if problem.row == 6]
    assert len(lena) == 1
    assert lena[0].field == "group"


def test_kofi_is_rejected_for_his_date() -> None:
    _accepted, problems = review_rows(NEW_SIGNUPS)
    kofi = [problem for problem in problems if problem.row == 7]
    assert len(kofi) == 1
    assert kofi[0].field == "joined_on"


def test_hana_is_rejected_for_her_empty_consent() -> None:
    _accepted, problems = review_rows(NEW_SIGNUPS)
    hana = [problem for problem in problems if problem.row == 8]
    assert len(hana) == 1
    assert hana[0].field == "consent"
