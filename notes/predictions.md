# Predictions

One section per step, written before the step's run, and never changed afterwards.
The answers I expect, decided before I let Claude write anything.

## Step 0 — The base

Our newsletter: **Kettlebird Tea's Steep Club**, for people on the Kettlebird Tea
waitlist who love good tea. Three loose-leaf teas a month, picked by the blenders.

I expect: a Python project managed with uv (Python 3.12+), an AGENTS.md holding
our rules, a CLAUDE.md that only imports it, git started, and a new public
GitHub repository called `mailroom`. In a fresh session, Claude should list our
rules and name AGENTS.md without opening it.

## Step 1 — Count your subscribers

I opened `data/subscribers.csv` and counted by hand:

- **Total subscribers: 24**
- **steep-club: 8**
- **waitlist: 8**
- **gift-buyers: 8**

(Modify) Consent — counted by hand: **19 gave consent (yes), 5 did not (no)**.

I expect `uv run mailroom.py subscribers` to print the total and one line per
group, and the checks in checks.py to fail first (no functions yet), then pass.

## Step 2 — Who is new, and when do we send?

Run date: **2026-11-20**.

The edge I decided: "the last 30 days" **includes** the day exactly 30 days
back. 2026-11-20 minus 30 days is 2026-10-21, so someone who joined on
**2026-10-21 counts** (joined_on >= run_date - 30 days).

Counted by hand: **7 subscribers joined on 2026-10-21 .. 2026-11-20**
(Priya 10-21, Lucas 10-25, Amara 10-28, Sofia 11-01, Yuki 11-05,
Elena 11-18, Noah 11-20).

The send goes out on the first Monday of each month, so the next send after a
run date is the first Monday of the **next** month:

- run date 2026-11-20 → **2026-12-07**
- run date 2026-12-07 → **2027-01-04** (7 December *is* a send day, so we look
  at January)
- run date 2026-12-31 → **2027-01-04**

I expect the run date to be passed in with `--run-date`, and only the command
line to read today's date — never the logic.

## Step 3 — The 30th of February

Someone retypes Jonas Berg's `joined_on` as `2026-02-30`. That day does not exist.

My prediction: **Mailroom will crash**. The last line of the error will say
`ValueError: day is out of range for month`, and going up the traceback it will
name **our** function that parses the joined_on text — `parse_date` in
`mailroom.py`, called from `joined_in_last_days`. The error will **not** say
which CSV row it was: Python only knows the text it was handed.

(Modify) Renaming the column `joined_on` to `joined` should crash with a
`KeyError: 'joined_on'`, again inside our reading code.

## Step 4 — Real tests

checks.py stops at the first failed assert and keeps growing. Moving to pytest,
one test per behavior, each named for the behavior.

Prediction: **9 tests** after the move — six for subscribers (total, per-group,
consent, last-30-days, the inclusive edge, joined-since-an-exact-date) and
three for dates (next send after 2026-11-20, 2026-12-07, 2026-12-31).
checks.py is deleted; every old assert survives as a test with the same answer.

## Step 5 — Is this subject line OK?

Rule 1 from docs/email-rules.md: a subject of 50 characters or fewer.
`check_subject(issue_text)` returns a list of problems, empty when fine.
My six cases, each with its expected answer — answers only I decide:

| # | subject | expected |
|---|---------|----------|
| 1 | "The Steep Club opens Monday" | no problems |
| 2 | "Your Steep Club box ships on Monday with new teas." (exactly 50) | no problems |
| 3 | "Your Steep Club box ships on Monday with fresh teas" (51) | one problem: too long |
| 4 | "" (empty) | one problem: empty |
| 5 | "   " (spaces only) | one problem: empty |
| 6 | no Subject line at all | one problem: missing |

Tests first; my answers never change. If Claude thinks one is wrong, it must
stop and tell me.

## Step 6 — The rest of the rules

Two cases per rule (docs/email-rules.md rules 2 to 5), plus the whole-issue
command. My cases and answers:

- `issues/issue-01.md`: **no problems** (it follows every rule)
- a preview of 91 characters: **one problem**
- a body with no `{{first_name}}`: **one problem**
- two links: **one problem** — my decision: a link starting `http://` still
  counts as a link
- no footer and no greeting: **two problems**

And `uv run mailroom.py check <issue file>` prints every problem on its own
line and exits 1, or prints `OK` and exits 0.

## Step 7 — How long is an emoji?

The next subject starts with an emoji: "👍🏽 Thanks for joining".

My answer, before running anything: a reader **sees 20 characters** — one
thumbs-up emoji (the 👍 and the skin tone 🏽 render together), a space, and
"Thanks for joining" (18 letters). Python's `len()` will say **21**, because it
counts code points and the emoji is two of them (U+1F44D + U+1F3FD).

My decision: **length counts what Python's `len()` counts.** The rule stays
measurable in code; "what a reader sees" is a judgment call we do not encode.
I want proof in Python first, then the decision as a test and a rule.

## Step 8 — One file per job

mailroom.py is long now. Splitting it into a package under `src/mailroom`,
one module per job: subscribers, dates, issues, checks, commands.

Prediction: **no test breaks** — the behavior is the same, so only the way
tests find the code changes. The counts, the dates and the checks stay where
they were logically; `uv run mailroom` becomes the command. Only the commands
module prints.

## Step 9 — A date that was really text

A teammate passes the run date as the text "2026-11-20" instead of a date.

My answer first: **crash beats a wrong answer.** A crash is loud and points at
the line; a wrong answer is quiet and ships.

Prediction: calling `joined_in_last_days` with the text makes Python raise a
`TypeError` when it subtracts (`date - str`), but only when that line runs.
Pyright should name the mistake **before** the code runs, at the call. I want
the mistake shown first, then type hints everywhere and pyright, and the call
fixed — not the hint.

## Step 10 — A subscriber is a thing

Rows travel as dictionaries and every check splits the issue text again.
Making `Subscriber` a dataclass and `Issue` a class, used everywhere.

Prediction for `print(subscriber)` (Ayesha): a dataclass record line —
`Subscriber(first_name='Ayesha', last_name='Khan', email='ayesha.khan@example.com',
group='steep-club', joined_on=datetime.date(2026, 3, 2), consent='yes')`.
A typo like `sub["join_on"]` becomes an attribute error pyright can see.

(Modify, test first) `full_name` on Subscriber: "Ayesha Khan".

## Step 11 — Marketing sent a messy file

The model checks each field's **shape**: the email looks like an email, the
group is one of our three names, the date is a real date, consent is not empty.

My predictions for `data/new-signups.csv` (8 rows), from reading it by hand:

- **accepted: Maria (1), Sara (2), Tom (3), Ines (4)**
- **rejected: Omar (5)** — "omar at example dot com" is not an email address
- **rejected: Lena (6)** — group "Gift Buyers" is not one of our three names
- **rejected: Kofi (7)** — joined_on 2026-02-30 is not a real date
- **rejected: Hana (8)** — consent is empty

`mailroom import <file>` prints each row as accepted or rejected, with the
reason. The model replaces the Subscriber dataclass; the shape of each field
is its job.

## Step 12 — What a schema lets through

The model accepted two rows that are still wrong **for us**: Sara is at
gmail.com (a real person's mail domain — our rule says never a real person's
email), and Tom joined on 2026-12-01, **after** the run date. A signup cannot
join in the future.

My decision, before running anything — which rule can live inside the model?

- **The date rule cannot.** The model is a fixed shape, but the run date comes
  from outside, different every run. Putting it inside the model would force
  the model to read today's date — exactly what our rules forbid. The run
  date is passed in, so the rule that needs it lives in our own rules.
- **The domain rule could** (it is constant), but I keep it out too. Whether
  @example.com is "ours" is a business decision, not a field shape — it might
  change (a kettlebird.example address, a new practice domain). Our meaning
  rules keep those decisions in one place, and the model stays generic.

So: **the model checks the shape. Our own rules check the meaning.**

Predictions for `mailroom import data/new-signups.csv --run-date 2026-11-20`
(file order, as in step 11: 1 Maria, 2 Sara, 3 Tom, 4 Ines, 5 Omar, 6 Lena,
7 Kofi, 8 Hana):

- **accepted: Maria (1), Ines (4) only**
- **rejected: Sara (2)** — email domain is not ours (only @example.com or
  @resend.dev), field: email
- **rejected: Tom (3)** — joined_on 2026-12-01 is after the run date
  2026-11-20, field: joined_on
- Omar (5), Lena (6), Kofi (7), Hana (8): still rejected by shape, as before

## Step 13 — One bad row, 999 good ones

In step 3 one bad date stopped everything with a traceback. For a real list,
my sorting decision, made first:

**Stop everything** (the program cannot do its job at all):

- **no file** — nothing to read
- **wrong columns** — no way to know which field is which

Both get one plain sentence, no traceback, exit 2.

**Report and carry on** (the file is readable; these rows have problems):

- **a bad date in one row**
- **a Gmail address**
- **an issue with two links** (the check command already works this way:
  all problems, exit 1)

Every problem carries its **row and field**. `mailroom import` prints all of
them and exits 1 when there are any, 0 when clean.

My predictions:

- `data/new-signups.csv` with `--run-date 2026-11-20`: **2 good subscribers
  (Maria, Ines) and 6 problems**
- a missing file: one sentence like `data/nope.csv does not exist`, exit 2,
  no traceback
- a file with wrong columns: one sentence naming the columns we expected,
  exit 2, no traceback
- `--strict`: stop at the **first** problem — 1 accepted (Maria), 1 problem
  (Sara's domain), nothing after
- the master list `data/subscribers.csv` with the same run date: **24
  accepted, 0 problems** (I checked: every email is @example.com and nobody
  joined after 2026-11-20)

## Step 14 — See the send before it happens

My decisions, before running anything:

- **JSON has no dates, so the run date goes in as ISO text**: `"run_date":
  "2026-12-07"`. The model reads it back to a real date. I predict handing a
  date object straight to `json.dumps` raises a `TypeError` — that is exactly
  why the date travels as text and the model turns it back.
- **The placeholders fill like this**: `{{first_name}}` becomes each
  subscriber's first name, `{{company_address}}` becomes `12 Leaf Lane,
  Portland, OR 97201`, `{{unsubscribe_url}}` becomes
  `https://kettlebird.example/unsubscribe`.
- **An entry is one email**: `to`, `subject`, and `text` — the issue text
  with every placeholder filled, with the `Subject:` line removed (the
  subject travels in its own field). The entry is what step 15 will send.
- The check runs **first**: an issue that fails writes no plan.

My predictions for `mailroom send issues/issue-01.md --dry-run
--run-date 2026-12-07`:

- **24 entries**, one per subscriber, in file order
- the first entry is **to ayesha.khan@example.com**, its text says
  **"Hi Ayesha,"**, its subject is "The Steep Club opens Monday"
- **no `{{...}}` placeholder is left anywhere**
- an issue with a 51-character subject: problems printed, **no plan written**,
  exit 1
- (Modify) `--from-plan` reads the plan back through a model (to is a real
  email, run_date a real date) and checks the rules again — a subject I edit
  to 60 characters is **caught**: `subject: too long (60 > 50)`, exit 1

## Step 15 — Send one email

My decision, before running anything — what the server sends back for a good
email: **status 200**, and a JSON body with the new email's **id** at the top
level (`{"id": "...", ...}`). A follow-up **GET /emails/{id}** returns the
email with a **status** field — I guess `"sent"`, maybe `"delivered"` once
the practice server delivers it. If the id turns out to be nested somewhere,
the run will show it; this section stays as written.

The request I decided: **POST /emails** with the JSON body
`from` = onboarding@resend.dev, `to`, `subject`, `text`, and the key in an
**Authorization: Bearer** header — the key travels in the header, never in
the address. The server's address and the key come from **RESEND_API_URL**
(default http://localhost:4000) and **RESEND_API_KEY** (default re_practice).

Two guards, both before any request leaves:

- refuse unless the address is **localhost**
- refuse any recipient not at **@example.com or @resend.dev**

For `mailroom send-one issues/issue-01.md --to delivered@resend.dev`
I predict: the guards pass, one POST, `status 200, id ...` printed, then the
GET prints the server's status for that email. `sara.ali@gmail.com` is
refused with one sentence and **no request at all**, and
`RESEND_API_URL=https://api.resend.com` is refused the same way.

## Step 16 — When the server says no

My predictions, before breaking anything — the status for:

- **a request without a subject: 422.** The email is well-formed HTTP but
  invalid mail; 4xx means "you made the mistake", and 422 is "unprocessable".
  The body should carry the server's explanation — I will show **its
  message field**. A 4xx is never retried: the request is wrong, and sending
  the same wrong thing again cannot help.
- **an id that does not exist: 404** — no such email.
- **the server switched off: no status at all.** Nothing answers on the
  port, so there is no response to read a code from — Python raises a
  connection error instead. The message should say the practice server is
  not running and how to start it: `npx emulate@0.12.3 start --service resend`.

And (Modify) a **401** from the real service: the key was not accepted —
check RESEND_API_KEY. Also 4xx, also never retried.

My exit-code decision: the server saying no (422, 404, 401) is a **report** —
print its message, exit 1. A dead server stops everything — one sentence
with the start hint, exit 2.

## Step 17 — Twenty-four at once, five at a time

My decision first — 0.3 seconds before each request:

- **one by one: 24 × 0.3 = 7.2 seconds**
- **five at a time: the 24 emails go in waves of 5 — ceil(24/5) = 5 waves ×
  0.3 = about 1.5 seconds** (the last wave has only 4, so a hair under)
- (Modify) **--at-once 1** is the one-by-one send again: about 7.2 s.
  **--at-once 24** is one wave: about 0.3 s.

While a request waits, the program does nothing for that email — but with
asyncio, the event loop uses the wait to run the *other* emails. With no
limit and 10,000 subscribers the program would open 10,000 requests at
once — a wall of traffic the server (and my own machine) did not agree to.
So: **send with a limit on how many at once** — a semaphore of `--at-once`,
and the results come back in the plan's order regardless of who finishes
first.

My predictions for `mailroom send issues/issue-01.md --run-date 2026-12-07
--latency 0.3` vs the same with `--at-once 5`: about **7.2 s** one by one,
about **1.5 s** at once, 24 emails sent both ways, one per subscriber.

## Step 18 — The vendor's own library

My decision first: **will the SDK retry if the server does not answer?**
My prediction: **no.** It builds the request, waits its timeout, and raises
once — a retry policy is not part of a thin REST wrapper. I will find its
timeout in its own source. So the retry is left to us.

Our retry, decided now:

- **retry only what can succeed later**: no connection, a timeout, a 429,
  and a 5xx. **Never a 4xx** — 422 will fail the same way every time.
- **at most 3 tries**, waits growing **0.5 s, then 1.0 s**, then give up.
- **every send carries an idempotency key** made from the issue's subject
  and the recipient, hashed. Without it, a retry after a lost response
  would send the email twice: the server can't know the second request is
  the same email.
- (Modify) each retry is logged with its try number and wait.

My predictions for the proof against the server: the **same key twice sends
one email**, and the **same key with another subject gets a 409 Conflict**.
And without the key, how could a retry send twice? The first request may
have succeeded but its answer got lost — the retry would be a brand-new
email. The key is how the server recognizes it.

## Step 19 - Your first pull request

The change: the send also writes outbox/sent.json (each email's id,
recipient, status), and mailroom report prints how many each group got,
and any failures.

The files I predict this will touch, decided before any code:

- src/mailroom/report.py - NEW: reads outbox/sent.json through a model
  (JSON from a file is outside data) and counts
- src/mailroom/commands.py - the send writes sent.json; a new report
  command prints the counts
- tests/test_report.py - NEW: after a send to all 24, the report says
  8 per group and no failures
- AGENTS.md - the new rule: every change goes on a branch and arrives
  as a pull request

My decision on failures: an entry whose status is not delivered is a
failure, and the report names its recipient. Per-group counts join each
recipient back to data/subscribers.csv by email.

## Step 20 - Evidence, not "done"

The new rule: the preview must not repeat the subject. My decision on the
three layers, before any code:

- **the tests catch**: a preview whose text is exactly the subject's text -
  same string, same words, same order. That is what "repeat" means in code,
  so that is what the rule checks.
- **the type checker catches**: nothing. Subject and preview are both just
  text; the rule is about their content, not their types.
- **only a person catches**: a preview that repeats the subject in other
  words - a paraphrase. No measured rule can call that honestly; it needs
  a reader. That is why the reviewer layer exists.

My prediction: issue-01 (preview 86 characters, nothing like its subject)
still has no problems; a fixture whose preview equals its subject gains
exactly one problem, and the PR template (What changed / Why / Evidence /
Risk) carries the real pytest, pyright and mailroom check output.

## Step 21 - Checks that block

The prediction, before opening the break-it pull request: a PR that only
gives the issue a 56-character subject **will not be mergeable**. The
workflow runs mailroom check on every issue; the check prints
`subject (line 1): too long (56 > 50)` and exits 1, so the job named
`checks` fails, and main is protected so a failing required check blocks
the merge button. Fixing the subject on the same branch turns the check
green and the merge unlocks - no person had to look first.

## Step 22 - A reviewer that reads your rules

My decision: which of my AGENTS.md rules can no test catch?

- **Commit and push after every step** - process, outside the code.
- **I decide the test cases and their answers** - no tool can check who
  decided; only the history shows it.
- **Write only with what I have learned** - a judgment about my learning
  level, not about the code.
- **Never a real person's email** - the domain rule is tested, but a real
  person's NAME at example.com is not something code can judge.
- **Never read today's date inside the logic** - a grep can find
  date.today, but deciding which reads are legitimate (only the command
  line) is reading, not matching.
- **Pass objects around, never raw rows** - design quality; pyright sees
  types, not intent.

These go first in REVIEW.md. A check catches what can be measured; a
reviewer catches the rest, if it knows the rules.

## Step 23 - A person for risky changes

My decision: which files could do real harm if they were wrong?

- **src/mailroom/sending.py** - decides WHO receives mail and carries the
  key. Wrong here means emailing the wrong people, or leaking the key.
- **src/mailroom/commands.py** - the send entry points; wrong flags here
  mean a real send to a real address.

Everything else (an issue's wording, docs, the report) is low risk.

Solo-reality note: the lab pairs classmates; alone, the code owner is
@IMRANALI25 (me, the repo owner). Protection will require a code owner's
approval on those paths, with admins allowed to merge so a solo owner can
still land their own reviewed work.

## Step 24 - After the merge

My decisions first:

- **Why the checks let an http:// link through:** the rules only ever
  *counted* links (my step-6 decision: an http link counts as a link).
  No rule says what scheme a link must use - so issue-02 with
  http://kettlebird.example/steep-club has exactly one link, every check
  passes, CI is green, and the bad merge lands. The checks are honest;
  the rules were incomplete.
- **Whose call when an older test disagrees:** mine. The old answer
  ("an http link counts as a link") stays true; the new rule adds a
  problem of its own. So my old two-links fixture (one https, one http)
  now has **two** problems - "2 links, expected exactly one" and
  "not https" - and I update that expected answer myself, before the
  rule exists.

My predictions: the revert pull request undoes the bad merge as one
clean commit (why a revert and not deleting the commit? history stays
honest - the bad merge is shown, then shown undone; deleting rewrites
what happened). After the https rule merges, issue-02 fails the check
with two problems, v1.0.1 exists, and pytest on main is green.


## Step 25 - the guard for Claude Code

*Written before any code.*

A hook sends one tool call as JSON on standard input. Mine will look like:

```json
{"tool_name": "send-email", "tool_input": {"to": "delivered@resend.dev", "subject": "hi"}}
```

What the guard must read from it:
- `tool_name` - only `send-email` and `send-batch-emails` carry recipients.
  Any other tool (Write, Edit, Bash) is none of the guard's business: exit 0.
- `tool_input.to`, `tool_input.cc`, `tool_input.bcc` - cc and bcc can be one
  string or a list. Every address goes through the recipient rule Mailroom
  already has (`require_our_recipient`). One copy of the rule: Mailroom's,
  tested. The hook script decides nothing about addresses.

When it refuses: any address outside @example.com and @resend.dev. It prints
one line per bad address to standard error and exits 2 - the code Claude Code
reads as "block this tool call and show the reason". Everything else exits 0.

Exit codes I predict: 0 means allowed (our addresses, or a tool the guard
does not know). 2 means blocked, with reasons on stderr. No exit 1 here: the
guard is a yes/no gate, not report-and-carry-on.

Where the rule lives after this step: still in sending.py, now called from
two places - the send itself, before any request, and the new guard for the
studio. The hook keeps no copy.

`--subscribers`: every command that reads the roster (subscribers, send,
report) gets the flag so the studio can point at its own file without
copying mine. `read_subscribers` already takes a path; this is wiring only.


## Step 26 - Mailroom guards the studio

*Written before any code.*

I ask the studio's Claude for an email with a 56-character subject. Who
notices first? Mailroom - the moment the file is saved. The PostToolUse hook
runs `mailroom check` on every email under campaigns/, so the problem comes
back with the very tool call that wrote it. Claude may shorten the subject on
its own first, because the studio's CLAUDE.md tells it the rule - but that is
Claude choosing to comply, not a check. The check is Mailroom's.

And if I insist - "use exactly this subject, do not shorten it"? Claude writes
it, the hook still exits 2 with the problem, and Claude must stop and ask me.
It cannot go around the hook: a hook is not advice, it is the tool call
failing. My prediction: with the rule in its CLAUDE.md Claude will shorten it
the first time; when I insist, Claude writes it anyway because I am the
principal, then reports Mailroom's problem and asks how to proceed.

Who owns which rule after this step: the fixed rules (lengths, greeting,
footer, one link, https, recipients) are checked by Mailroom's code. The
judgment calls (does this preview say something new? is this tone right?)
stay with Claude reading. The studio's CLAUDE.md says exactly that.

Install: `uv tool install git+https://github.com/IMRANALI25/mailroom@v1.1` -
the studio runs the released tool, not my working copy.
