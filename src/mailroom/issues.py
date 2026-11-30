"""An issue is a thing: its subject, its preview, its body, its links."""

import re
from dataclasses import dataclass


@dataclass
class Issue:
    text: str
    subject: str | None
    preview: str | None
    subject_line: int
    preview_line: int

    @property
    def links(self) -> list[str]:
        """Every link in the issue. A markdown link counts, and so does a bare
        address starting http:// or https://. A {{placeholder}} is not a link."""
        return links_in(self.text)

    def personalize(self, first_name: str) -> str:
        """The full text with {{first_name}} filled in for one reader.

        Other placeholders, like {{unsubscribe_url}}, stay as they are: they
        are filled later, by the plan.
        """
        return self.text.replace("{{first_name}}", first_name)


def parse_issue(text: str) -> Issue:
    subject, subject_line = header_value(text, "Subject:")
    preview, preview_line = header_value(text, "Preview:")
    return Issue(
        text=text,
        subject=subject,
        preview=preview,
        subject_line=subject_line,
        preview_line=preview_line,
    )


def header_value(text: str, header: str) -> tuple[str | None, int]:
    """The value of a header line like 'Subject:' and its 1-based line number."""
    for number, line in enumerate(text.splitlines(), start=1):
        if line.startswith(header):
            return line[len(header) :].strip(), number
    return None, 1


def line_of(text: str, needle: str) -> int:
    """The 1-based line number where needle first appears, or 0."""
    for number, line in enumerate(text.splitlines(), start=1):
        if needle in line:
            return number
    return 0


def last_line_number(text: str) -> int:
    """The 1-based number of the last non-empty line, or 0."""
    numbers = [i for i, line in enumerate(text.splitlines(), start=1) if line.strip()]
    return numbers[-1] if numbers else 0


def links_in(text: str) -> list[str]:
    """Every link in the text: markdown links and bare http(s) addresses."""
    markdown = re.findall(r"\[[^\]]*\]\((https?://[^)\s]+)\)", text)
    without_markdown = re.sub(r"\[[^\]]*\]\([^)]*\)", " ", text)
    bare = re.findall(r"https?://[^\s)\]]+", without_markdown)
    return markdown + bare
