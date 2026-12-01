"""The preview must not repeat the subject.

The tests catch an exact repeat. The type checker catches nothing (both
fields are text). Only a person can catch a paraphrase — that is REVIEW.md's
job, not this rule's.
"""

from mailroom import check_parsed_issue, parse_issue

A_GOOD_ISSUE = (
    "Subject: The Steep Club opens Monday\n"
    "Preview: Your monthly tea box, chosen by our blenders.\n"
    "\n"
    "Hi {{first_name}},\n"
    "[Join](https://kettlebird.example/steep-club)\n"
    "Unsubscribe: {{unsubscribe_url}}\n"
)

A_REPEATING_ISSUE = (
    "Subject: The Steep Club opens Monday\n"
    "Preview: The Steep Club opens Monday\n"
    "\n"
    "Hi {{first_name}},\n"
    "[Join](https://kettlebird.example/steep-club)\n"
    "Unsubscribe: {{unsubscribe_url}}\n"
)


def test_a_preview_that_equals_the_subject_is_a_problem() -> None:
    problems = check_parsed_issue(parse_issue(A_REPEATING_ISSUE))
    repeats = [one for one in problems if "repeats the subject" in one]
    assert len(repeats) == 1


def test_a_preview_that_says_something_else_is_fine() -> None:
    assert check_parsed_issue(parse_issue(A_GOOD_ISSUE)) == []
