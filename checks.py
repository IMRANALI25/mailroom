"""The expected answers, written before the code. Run: uv run python checks.py"""

import mailroom

rows = mailroom.read_subscribers()

assert mailroom.total(rows) == 24, "total subscribers"
counts = mailroom.count_by_group(rows)
assert counts["steep-club"] == 8, "steep-club count"
assert counts["waitlist"] == 8, "waitlist count"
assert counts["gift-buyers"] == 8, "gift-buyers count"
assert mailroom.count_consent(rows) == 19, "subscribers who gave consent"

print("all checks passed")
