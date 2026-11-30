"""Mailroom: counts the subscribers of Kettlebird Tea's Steep Club."""

import argparse
import csv
from pathlib import Path

DATA_FILE = Path("data/subscribers.csv")
GROUPS = ("steep-club", "waitlist", "gift-buyers")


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


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Mailroom: Kettlebird Tea's Steep Club newsletter tool."
    )
    parser.add_argument("command", choices=["subscribers"], help="what to do")
    args = parser.parse_args()

    rows = read_subscribers()
    if args.command == "subscribers":
        print(f"Total subscribers: {total(rows)}")
        for group, count in count_by_group(rows).items():
            print(f"{group}: {count}")


if __name__ == "__main__":
    main()
