"""Mailroom: a small command-line tool for Kettlebird Tea's Steep Club."""

from mailroom.checks import check_issue, check_parsed_issue, check_subject
from mailroom.dates import next_send, parse_date
from mailroom.issues import Issue, parse_issue
from mailroom.subscribers import (
    Subscriber,
    count_by_group,
    count_consent,
    joined_in_last_days,
    joined_since,
    read_subscribers,
    total,
)

__all__ = [
    "Issue",
    "Subscriber",
    "check_issue",
    "check_parsed_issue",
    "check_subject",
    "count_by_group",
    "count_consent",
    "joined_in_last_days",
    "joined_since",
    "next_send",
    "parse_date",
    "parse_issue",
    "read_subscribers",
    "total",
]
