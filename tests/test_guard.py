"""My cases for the guard (step 25). The answers are mine.

The hook payload is data from outside, so it goes through the model first.
"""

from mailroom.sending import GuardCall, guard_tool_call


def test_gmail_recipient_is_refused_with_a_reason() -> None:
    call = GuardCall.model_validate(
        {"tool_name": "send-email", "tool_input": {"to": "sara.ali@gmail.com"}}
    )
    problems = guard_tool_call(call)
    assert len(problems) == 1
    assert "sara.ali@gmail.com" in problems[0]
    assert "not ours" in problems[0]


def test_practice_recipient_passes() -> None:
    call = GuardCall.model_validate(
        {"tool_name": "send-email", "tool_input": {"to": "delivered@resend.dev"}}
    )
    assert guard_tool_call(call) == []


def test_a_tool_the_guard_does_not_know_passes() -> None:
    call = GuardCall.model_validate(
        {"tool_name": "Write", "tool_input": {"file_path": "note.md"}}
    )
    assert guard_tool_call(call) == []


def test_cc_and_bcc_are_checked_too() -> None:
    call = GuardCall.model_validate(
        {
            "tool_name": "send-batch-emails",
            "tool_input": {
                "to": "delivered@resend.dev",
                "cc": "sara.ali@gmail.com",
                "bcc": ["ok@example.com", "bad@example.org"],
            },
        }
    )
    problems = guard_tool_call(call)
    assert len(problems) == 2
    assert any("sara.ali@gmail.com" in problem for problem in problems)
    assert any("bad@example.org" in problem for problem in problems)
