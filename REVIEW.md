# REVIEW.md — what a reviewer checks in Mailroom

Taken from AGENTS.md. The rules a test **cannot** catch come first; a
reviewer (human or Claude) reads the pull request against these.

## Rules no test can catch

1. **The learner's decisions, not the tool's.** The test cases and their
   answers come from me (AGENTS.md: "Tests"). Check `notes/predictions.md`
   history: the expected answers must be committed **before** the code that
   satisfies them. A test whose answer changed after the code is a red flag.
2. **Nothing beyond what the learner has studied.** New Python features
   must be named and agreed first ("How I learn"). If a pull request
   introduces an unfamiliar construct, stop and ask, don't assume.
3. **Process kept: commit and push after every step.** Check the history
   granularity — one step is a handful of commits (prediction, red, green),
   not one giant drop.
4. **No real person's email, anywhere.** The domain rule is tested, but a
   real person's *name* in an address at example.com is not machine-
   checkable. Read new fixtures and docs for real-looking identities.
5. **Dates are passed in, never read inside logic.** A grep finds
   `date.today`, but deciding whether a read is legitimate (only the
   command line) is judgment. New date reads must sit at the edge.
6. **Objects over raw rows.** Pyright checks types, not intent: new
   functions should take `Subscriber`/`Issue`, not dicts or strings, and
   printing stays in `commands.py` only.

## Rules a check already catches (the reviewer confirms they ran)

7. Every test passes and pyright is clean — the `checks` workflow proves
   it on GitHub; pasted evidence is compared against a fresh run.
8. Issue rules 1–6 of `docs/email-rules.md` hold for every issue in
   `issues/` — `mailroom check` runs in CI.
9. No retry of a 4xx; retries only for connection, timeout, 429, 5xx, at
   most 3 tries, with an idempotency key on every send. Tests cover it —
   the reviewer asks *what the new code would retry*, not whether the
   suite is green.

## What a reviewer adds that a check cannot

A check measures the code that is there. A reviewer reads the change the
person meant to make: is the answer still mine, is the new feature in
reach of what I have learned, and is the risk (sending code!) matched by
the approval it got.
