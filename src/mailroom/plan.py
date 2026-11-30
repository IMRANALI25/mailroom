"""The send plan: one entry per subscriber, checked on the way in and out."""

import datetime as dt
import json
from pathlib import Path

from pydantic import BaseModel, EmailStr, ValidationError

from mailroom.checks import MAX_SUBJECT, check_parsed_issue
from mailroom.issues import Issue, parse_issue
from mailroom.subscribers import StopError, Subscriber

COMPANY_ADDRESS = "12 Leaf Lane, Portland, OR 97201"
UNSUBSCRIBE_URL = "https://kettlebird.example/unsubscribe"
PLAN_FILE = Path("outbox/plan.json")


class PlanEntry(BaseModel):
    """One email exactly as it will go out."""

    to: EmailStr
    subject: str
    text: str


class Plan(BaseModel):
    """Everything a send needs, for one date. Dates travel as ISO text."""

    run_date: dt.date
    entries: list[PlanEntry]


def _entry_text(issue: Issue, first_name: str) -> str:
    """The issue text with every placeholder filled, Subject line removed."""
    filled = issue.personalize(first_name)
    filled = filled.replace("{{company_address}}", COMPANY_ADDRESS)
    filled = filled.replace("{{unsubscribe_url}}", UNSUBSCRIBE_URL)
    body_lines = [line for line in filled.splitlines() if not line.startswith("Subject:")]
    return "\n".join(body_lines).strip("\n")


def make_plan(
    issue_text: str, subscribers: list[Subscriber], run_date: dt.date
) -> tuple[Plan | None, list[str]]:
    """The plan for one send. The check runs first; problems mean no plan."""
    issue = parse_issue(issue_text)
    problems = check_parsed_issue(issue)
    if problems:
        return None, problems
    entries = [
        PlanEntry(to=sub.email, subject=issue.subject or "", text=_entry_text(issue, sub.first_name))
        for sub in subscribers
    ]
    return Plan(run_date=run_date, entries=entries), []


def _entry_problems(number: int, entry: PlanEntry) -> list[str]:
    """The subject rule, checked again on the way back in."""
    problems: list[str] = []
    subject = entry.subject.strip()
    if not subject:
        problems.append(f"entry {number} (to {entry.to}): subject: empty")
    elif len(entry.subject) > MAX_SUBJECT:
        problems.append(
            f"entry {number} (to {entry.to}): subject: too long "
            f"({len(entry.subject)} > {MAX_SUBJECT})"
        )
    return problems


def read_plan(path: Path) -> tuple[Plan | None, list[str]]:
    """Read the plan back. JSON from a file is outside data: model first, rules again."""
    if not path.exists():
        raise StopError(f"{path} does not exist")
    try:
        plan = Plan.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except ValidationError as error:
        return None, [
            f"plan: {one['msg']} (field {one['loc'][0] if one['loc'] else 'row'})"
            for one in error.errors()
        ]
    problems: list[str] = []
    for number, entry in enumerate(plan.entries, start=1):
        problems.extend(_entry_problems(number, entry))
    if problems:
        return None, problems
    return plan, []
