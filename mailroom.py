"""Mailroom: counts the subscribers of Kettlebird Tea's Steep Club."""

import argparse
import csv
import datetime as dt
from pathlib import Path

DATA_FILE = Path("data/subscribers.csv")
GROUPS = ("steep-club", "waitlist", "gift-buyers")
MAX_SUBJECT = 50


def check_subject(text: str) -> list[str]:
    """Rule 1 of docs/email-rules.md: a subject of 50 characters or fewer."""
    subject = None
    for line in text.splitlines():
        if line.startswith("Subject:"):
            subject = line[len("Subject:") :].strip()
            break
    if subject is None:
        return ["subject: missing"]
    if subject == "":
        return ["subject: empty"]
    if len(subject) > MAX_SUBJECT:
        return [f"subject: too long ({len(subject)} > {MAX_SUBJECT})"]
    return []


def read_subscribers(path: Path = DATA_FILE) -> list[dict[str, str]]:
    """Read the subscriber CSV. The file is small, so we keep every row."""
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def total(rows: list[dict[str, str]]) -> int:
    return len(rows)


def count_by_group(rows: list[dict[str, str]]) -> dict[str, int]:
    counts = {group: 0 for group in GROUPS}
    for row in rows:
        counts[row["group"]] = counts.get(row["group"], 0) + 1
    return counts


def count_consent(rows: list[dict[str, str]]) -> int:
    """How many subscribers gave consent."""
    return sum(1 for row in rows if row["consent"] == "yes")


def parse_date(text: str) -> dt.date:
    """Turn ISO text like 2026-11-20 into a date."""
    return dt.date.fromisoformat(text)


def joined_in_last_days(
    rows: list[dict[str, str]], days: int, run_date: dt.date
) -> list[dict[str, str]]:
    """The subscribers who joined in the last `days` days before the run date.

    The edge is inclusive: the day exactly `days` back counts.
    """
    start = run_date - dt.timedelta(days=days)
    return [row for row in rows if parse_date(row["joined_on"]) >= start]


def joined_since(rows: list[dict[str, str]], since: dt.date) -> list[dict[str, str]]:
    """The subscribers who joined on or after `since`."""
    return [row for row in rows if parse_date(row["joined_on"]) >= since]


def next_send(run_date: dt.date) -> dt.date:
    """The first Monday of the month after the run date's month."""
    year, month = run_date.year, run_date.month
    if month == 12:
        year, month = year + 1, 1
    else:
        month += 1
    first = dt.date(year, month, 1)
    return first + dt.timedelta(days=(7 - first.weekday()) % 7)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Mailroom: Kettlebird Tea's Steep Club newsletter tool."
    )
    parser.add_argument("command", choices=["subscribers", "next-send"])
    parser.add_argument("--since-days", type=int, default=None)
    parser.add_argument("--since", type=str, default=None, help="an exact date, e.g. 2026-10-01")
    parser.add_argument(
        "--run-date",
        type=str,
        default=None,
        help="the date this run happens, e.g. 2026-11-20. Default: today.",
    )
    args = parser.parse_args()

    # Only the command line reads today's date.
    if args.run_date is None:
        run_date = dt.date.today()
    else:
        run_date = parse_date(args.run_date)

    if args.command == "subscribers":
        rows = read_subscribers()
        print(f"Total subscribers: {total(rows)}")
        for group, count in count_by_group(rows).items():
            print(f"{group}: {count}")
        if args.since_days is not None:
            start = run_date - dt.timedelta(days=args.since_days)
            new = joined_in_last_days(rows, args.since_days, run_date)
            print(f"Joined in the last {args.since_days} days (since {start}): {len(new)}")
        if args.since is not None:
            new = joined_since(rows, parse_date(args.since))
            print(f"Joined since {args.since}: {len(new)}")
    elif args.command == "next-send":
        print(f"Next send: {next_send(run_date)}")


if __name__ == "__main__":
    main()
