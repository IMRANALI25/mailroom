"""Mailroom: counts the subscribers of Kettlebird Tea's Steep Club."""

import argparse
import csv
import datetime as dt
import re
from pathlib import Path

DATA_FILE = Path("data/subscribers.csv")
GROUPS = ("steep-club", "waitlist", "gift-buyers")
MAX_SUBJECT = 50
MAX_PREVIEW = 90
GREETING = "Hi {{first_name}},"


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


def _header_value(text: str, header: str) -> tuple[str | None, int]:
    """The value of a header line like 'Subject:' and its 1-based line number."""
    for number, line in enumerate(text.splitlines(), start=1):
        if line.startswith(header):
            return line[len(header) :].strip(), number
    return None, 1


def _line_of(text: str, needle: str) -> int:
    """The 1-based line number where needle first appears, or 0."""
    for number, line in enumerate(text.splitlines(), start=1):
        if needle in line:
            return number
    return 0


def _last_line_number(text: str) -> int:
    numbers = [i for i, line in enumerate(text.splitlines(), start=1) if line.strip()]
    return numbers[-1] if numbers else 0


def check_preview(text: str) -> list[str]:
    """Rule 2: a preview of 90 characters or fewer."""
    preview, number = _header_value(text, "Preview:")
    if preview is None:
        return [f"preview (line 1): missing"]
    if preview == "":
        return [f"preview (line {number}): empty"]
    if len(preview) > MAX_PREVIEW:
        return [f"preview (line {number}): too long ({len(preview)} > {MAX_PREVIEW})"]
    return []


def check_greeting(text: str) -> list[str]:
    """Rule 3: the body greets the reader with Hi {{first_name}},"""
    number = _line_of(text, GREETING)
    if number == 0:
        return ["greeting (line 1): missing the 'Hi {{first_name}},' greeting"]
    return []


def check_links(text: str) -> list[str]:
    """Rule 4: exactly one link. http:// still counts; {{placeholders}} do not."""
    markdown = re.findall(r"\[[^\]]*\]\((https?://[^)\s]+)\)", text)
    without_markdown = re.sub(r"\[[^\]]*\]\([^)]*\)", " ", text)
    bare = re.findall(r"https?://[^\s)\]]+", without_markdown)
    links = markdown + bare
    if len(links) == 1:
        return []
    number = _line_of(text, "http://") or _line_of(text, "https://") or 1
    if len(links) == 0:
        return [f"link (line {number}): no link, expected exactly one"]
    return [f"link (line {number}): {len(links)} links, expected exactly one"]


def check_footer(text: str) -> list[str]:
    """Rule 5: the last non-empty line is the footer and contains Unsubscribe:."""
    number = _last_line_number(text)
    lines = text.splitlines()
    footer = lines[number - 1] if number else ""
    if "Unsubscribe:" not in footer:
        return [f"footer (line {number}): missing, the last line must contain Unsubscribe:"]
    return []


def check_issue(text: str) -> list[str]:
    """Every rule in docs/email-rules.md, each problem with its line number."""
    return check_subject(text) + check_preview(text) + check_greeting(text) + check_links(text) + check_footer(text)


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
    parser.add_argument("command", choices=["subscribers", "next-send", "check"])
    parser.add_argument("file", nargs="?", default=None, help="the issue file, for check")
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
    elif args.command == "check":
        if args.file is None:
            parser.error("check needs an issue file")
        problems = check_issue(Path(args.file).read_text(encoding="utf-8"))
        if problems:
            for problem in problems:
                print(problem)
            raise SystemExit(1)
        print("OK")
        raise SystemExit(0)


if __name__ == "__main__":
    main()
