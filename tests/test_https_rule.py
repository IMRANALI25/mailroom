"""Rule 7 (step 24, v1.0.1): every link must be https://.

Written after the bad merge and its revert: the test that would have
caught issue-02 before it ever merged. The reverted file is gone from
main, so its exact text lives here.
"""

from pathlib import Path

from mailroom import check_issue

ISSUE_01 = (Path(__file__).resolve().parents[1] / "issues" / "issue-01.md").read_text(
    encoding="utf-8"
)

# What the reverted issue-02 said: issue-01 with the join link on http://.
ISSUE_02_AS_IT_WAS = (
    "Subject: The Steep Club opens Monday\n"
    "Preview: Your monthly tea box, chosen by our blenders. Founding members get the first box free.\n"
    "\n"
    "Hi {{first_name}},\n"
    "\n"
    "You joined our waitlist because you love good tea. On Monday, The Steep Club opens: a box of three loose-leaf teas each month, picked by our blenders and sent to your door.\n"
    "\n"
    "As a founding member, your first box is on us. Pick your teas, skip a month whenever you like, and cancel in two clicks.\n"
    "\n"
    "[Join The Steep Club](http://kettlebird.example/steep-club)\n"
    "\n"
    "Steep well,\n"
    "The Kettlebird Tea team\n"
    "\n"
    "You're getting this because you joined the Kettlebird Tea waitlist.\n"
    "Kettlebird Tea, {{company_address}} · Unsubscribe: {{unsubscribe_url}}\n"
)


def test_an_http_link_is_a_problem_of_its_own() -> None:
    text = (
        "Subject: hi\nPreview: p\n\nHi {{first_name}},\n\n"
        "[join](http://kettlebird.example/steep-club)\n\nUnsubscribe: x\n"
    )
    problems = check_issue(text)
    assert len(problems) == 1
    assert "not https" in problems[0]


def test_an_https_link_is_still_fine() -> None:
    text = (
        "Subject: hi\nPreview: p\n\nHi {{first_name}},\n\n"
        "[join](https://kettlebird.example/steep-club)\n\nUnsubscribe: x\n"
    )
    assert check_issue(text) == []


def test_issue_01_passes_and_the_reverted_issue_02_would_fail() -> None:
    assert check_issue(ISSUE_01) == []
    problems = check_issue(ISSUE_02_AS_IT_WAS)
    assert len(problems) == 1
    assert "not https" in problems[0]
