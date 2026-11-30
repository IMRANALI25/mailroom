"""The expected answers, written before the code. Run: uv run python checks.py"""

import datetime as dt

import mailroom

rows = mailroom.read_subscribers()

assert mailroom.total(rows) == 24, "total subscribers"
counts = mailroom.count_by_group(rows)
assert counts["steep-club"] == 8, "steep-club count"
assert counts["waitlist"] == 8, "waitlist count"
assert counts["gift-buyers"] == 8, "gift-buyers count"
assert mailroom.count_consent(rows) == 19, "subscribers who gave consent"

run_date = dt.date(2026, 11, 20)

# Dates: the last 30 days include the day exactly 30 days back (2026-10-21).
new_rows = mailroom.joined_in_last_days(rows, days=30, run_date=run_date)
assert len(new_rows) == 7, "joined in the last 30 days"
joined = [row["joined_on"] for row in new_rows]
assert "2026-10-21" in joined, "the 30-day edge is inclusive"
assert len(mailroom.joined_since(rows, dt.date(2026, 10, 1))) == 8, "joined since 2026-10-01"

# The next send is the first Monday of the next month.
assert mailroom.next_send(run_date) == dt.date(2026, 12, 7), "next send after 2026-11-20"
assert mailroom.next_send(dt.date(2026, 12, 7)) == dt.date(2027, 1, 4), "next send after 2026-12-07"
assert mailroom.next_send(dt.date(2026, 12, 31)) == dt.date(2027, 1, 4), "next send after 2026-12-31"

print("all checks passed")
