"""Finding things in an issue's text: headers, lines, links."""

import re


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
    """Every link in the text. A markdown link counts, and so does a bare
    address starting http:// or https://. A {{placeholder}} is not a link."""
    markdown = re.findall(r"\[[^\]]*\]\((https?://[^)\s]+)\)", text)
    without_markdown = re.sub(r"\[[^\]]*\]\([^)]*\)", " ", text)
    bare = re.findall(r"https?://[^\s)\]]+", without_markdown)
    return markdown + bare
