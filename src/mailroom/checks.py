"""The rules in docs/email-rules.md, as checks. They read an Issue."""

from mailroom import issues
from mailroom.issues import Issue

MAX_SUBJECT = 50
MAX_PREVIEW = 90
GREETING = "Hi {{first_name}},"


def check_subject(issue: Issue) -> list[str]:
    """Rule 1: a subject of 50 characters or fewer."""
    subject = issue.subject
    if subject is None:
        return [f"subject (line {issue.subject_line}): missing"]
    if subject == "":
        return [f"subject (line {issue.subject_line}): empty"]
    if len(subject) > MAX_SUBJECT:
        return [f"subject (line {issue.subject_line}): too long ({len(subject)} > {MAX_SUBJECT})"]
    return []


def check_preview(issue: Issue) -> list[str]:
    """Rule 2: a preview of 90 characters or fewer, and never the subject again.

    Rule 6: the preview must not repeat the subject. The tests catch an
    exact repeat; only a person can catch a paraphrase.
    """
    preview = issue.preview
    if preview is None:
        return ["preview (line 1): missing"]
    if preview == "":
        return [f"preview (line {issue.preview_line}): empty"]
    if len(preview) > MAX_PREVIEW:
        return [f"preview (line {issue.preview_line}): too long ({len(preview)} > {MAX_PREVIEW})"]
    if issue.subject is not None and preview == issue.subject:
        return [f"preview (line {issue.preview_line}): repeats the subject"]
    return []


def check_greeting(issue: Issue) -> list[str]:
    """Rule 3: the body greets the reader with Hi {{first_name}},"""
    number = issues.line_of(issue.text, GREETING)
    if number == 0:
        return ["greeting (line 1): missing the 'Hi {{first_name}},' greeting"]
    return []


def check_links(issue: Issue) -> list[str]:
    """Rule 4: exactly one link. Rule 7 (step 24): every link is https://.

    An http link is a problem of its own, even when the count is fine.
    A {{placeholder}} is not a link.
    """
    links = issue.links
    number = issues.line_of(issue.text, "http") or 1
    if len(links) == 0:
        return [f"link (line {number}): no link, expected exactly one"]
    problems = (
        []
        if len(links) == 1
        else [f"link (line {number}): {len(links)} links, expected exactly one"]
    )
    for url in links:
        if not url.startswith("https://"):
            problems.append(f"link (line {number}): not https: {url}")
    return problems


def check_footer(issue: Issue) -> list[str]:
    """Rule 5: the last non-empty line is the footer and contains Unsubscribe:."""
    number = issues.last_line_number(issue.text)
    lines = issue.text.splitlines()
    footer = lines[number - 1] if number else ""
    if "Unsubscribe:" not in footer:
        return [f"footer (line {number}): missing, the last line must contain Unsubscribe:"]
    return []


def check_parsed_issue(issue: Issue) -> list[str]:
    """Every rule in docs/email-rules.md, each problem with its line number."""
    return (
        check_subject(issue)
        + check_preview(issue)
        + check_greeting(issue)
        + check_links(issue)
        + check_footer(issue)
    )


def check_issue(text: str) -> list[str]:
    """Parse once, then check. The text is split one time only."""
    return check_parsed_issue(issues.parse_issue(text))
