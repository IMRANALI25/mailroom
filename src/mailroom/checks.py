"""The five rules in docs/email-rules.md, as checks."""

from mailroom import issues

MAX_SUBJECT = 50
MAX_PREVIEW = 90
GREETING = "Hi {{first_name}},"


def check_subject(text: str) -> list[str]:
    """Rule 1: a subject of 50 characters or fewer."""
    subject, _number = issues.header_value(text, "Subject:")
    if subject is None:
        return ["subject: missing"]
    if subject == "":
        return ["subject: empty"]
    if len(subject) > MAX_SUBJECT:
        return [f"subject: too long ({len(subject)} > {MAX_SUBJECT})"]
    return []


def check_preview(text: str) -> list[str]:
    """Rule 2: a preview of 90 characters or fewer."""
    preview, number = issues.header_value(text, "Preview:")
    if preview is None:
        return ["preview (line 1): missing"]
    if preview == "":
        return [f"preview (line {number}): empty"]
    if len(preview) > MAX_PREVIEW:
        return [f"preview (line {number}): too long ({len(preview)} > {MAX_PREVIEW})"]
    return []


def check_greeting(text: str) -> list[str]:
    """Rule 3: the body greets the reader with Hi {{first_name}},"""
    number = issues.line_of(text, GREETING)
    if number == 0:
        return ["greeting (line 1): missing the 'Hi {{first_name}},' greeting"]
    return []


def check_links(text: str) -> list[str]:
    """Rule 4: exactly one link. http:// still counts; {{placeholders}} do not."""
    links = issues.links_in(text)
    if len(links) == 1:
        return []
    number = issues.line_of(text, "http") or 1
    if len(links) == 0:
        return [f"link (line {number}): no link, expected exactly one"]
    return [f"link (line {number}): {len(links)} links, expected exactly one"]


def check_footer(text: str) -> list[str]:
    """Rule 5: the last non-empty line is the footer and contains Unsubscribe:."""
    number = issues.last_line_number(text)
    lines = text.splitlines()
    footer = lines[number - 1] if number else ""
    if "Unsubscribe:" not in footer:
        return [f"footer (line {number}): missing, the last line must contain Unsubscribe:"]
    return []


def check_issue(text: str) -> list[str]:
    """Every rule in docs/email-rules.md, each problem with its line number."""
    return (
        check_subject(text)
        + check_preview(text)
        + check_greeting(text)
        + check_links(text)
        + check_footer(text)
    )
