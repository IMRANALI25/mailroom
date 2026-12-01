"""Mailroom: a small command-line tool for Kettlebird Tea's Steep Club."""

from mailroom.checks import check_issue, check_parsed_issue, check_subject
from mailroom.dates import next_send, parse_date
from mailroom.issues import Issue, parse_issue
from mailroom.sending import (
    DEFAULT_WAITS,
    GuardCall,
    MailServer,
    Refused,
    SendError,
    email_status,
    guard_tool_call,
    idempotency_key,
    no_connection_message,
    send_one,
    send_one_with_retry,
)
from mailroom.subscribers import (
    RowProblem,
    StopError,
    Subscriber,
    count_by_group,
    count_consent,
    joined_in_last_days,
    joined_since,
    read_subscribers,
    review_rows,
    total,
)

__all__ = [
    "DEFAULT_WAITS",
    "Issue",
    "MailServer",
    "Refused",
    "RowProblem",
    "SendError",
    "StopError",
    "Subscriber",
    "check_issue",
    "check_parsed_issue",
    "check_subject",
    "count_by_group",
    "count_consent",
    "email_status",
    "GuardCall",
    "guard_tool_call",
    "idempotency_key",
    "joined_in_last_days",
    "joined_since",
    "next_send",
    "no_connection_message",
    "parse_date",
    "parse_issue",
    "read_subscribers",
    "review_rows",
    "send_one",
    "send_one_with_retry",
    "total",
]
