"""The next send is the first Monday of the next month."""

import datetime as dt

from mailroom import next_send


def test_next_send_after_2026_11_20() -> None:
    assert next_send(dt.date(2026, 11, 20)) == dt.date(2026, 12, 7)


def test_next_send_after_2026_12_07() -> None:
    assert next_send(dt.date(2026, 12, 7)) == dt.date(2027, 1, 4)


def test_next_send_after_2026_12_31() -> None:
    assert next_send(dt.date(2026, 12, 31)) == dt.date(2027, 1, 4)
