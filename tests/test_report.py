"""My predictions for the report: 8 per group, no failures.

sent.json is JSON read from a file, so it goes through a model first.
"""

import datetime as dt
import json
from pathlib import Path

from mailroom.report import SentEmail, read_sent, report_from
from mailroom import read_subscribers

SUBSCRIBERS = read_subscribers()

AFTER_A_SEND_TO_ALL_24 = [
    {"id": f"e{number}", "to": subscriber.email, "status": "delivered"}
    for number, subscriber in enumerate(SUBSCRIBERS, start=1)
]


def test_a_send_to_all_24_reports_eight_per_group() -> None:
    sent = [SentEmail.model_validate(entry) for entry in AFTER_A_SEND_TO_ALL_24]
    counts, failures = report_from(sent, SUBSCRIBERS)
    assert counts == {"steep-club": 8, "waitlist": 8, "gift-buyers": 8}
    assert failures == []


def test_an_undelivered_email_is_a_failure_with_its_recipient() -> None:
    entries = [
        {"id": "e1", "to": "ayesha.khan@example.com", "status": "delivered"},
        {"id": "e2", "to": "jonas.berg@example.com", "status": "failed"},
    ]
    sent = [SentEmail.model_validate(entry) for entry in entries]
    _counts, failures = report_from(sent, SUBSCRIBERS)
    assert len(failures) == 1
    assert "jonas.berg@example.com" in failures[0]


def test_sent_json_from_a_file_goes_through_the_model(tmp_path: Path) -> None:
    path = tmp_path / "sent.json"
    path.write_text(json.dumps(AFTER_A_SEND_TO_ALL_24), encoding="utf-8")
    sent, _problems = read_sent(path)
    assert len(sent) == 24


def test_sent_json_with_a_bad_row_is_caught_by_the_model(tmp_path: Path) -> None:
    path = tmp_path / "sent.json"
    bad = [{"id": "e1", "to": "not-an-email", "status": "delivered"}]
    path.write_text(json.dumps(bad), encoding="utf-8")
    with_frame, problems = read_sent(path, strict=False)
    assert with_frame == []
    assert len(problems) == 1
    assert "to" in problems[0]
