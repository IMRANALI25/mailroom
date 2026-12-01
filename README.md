# Mailroom

A small command-line tool for one newsletter: **Kettlebird Tea's Steep Club**.
It reads the subscribers, checks an issue before it goes out, and sends it to a
practice mail server on your own computer. No real emails are ever sent.

Built step by step with Claude Code for the Mailroom Lab
(Chapters 13 to 15 of [The AI Agent Factory](https://agentfactory.panaversity.org/building-ai-workers/programming-fundamentals/)).
Every decision was written down in `notes/predictions.md` **before** the run,
and never changed afterwards.

## Quick start

```bash
uv sync
uv run mailroom --help
```

## Commands

| Command | What it does | Exit codes |
| --- | --- | --- |
| `mailroom subscribers [file]` | Total, per-group counts, `--since-days` / `--since` joins | 0 |
| `mailroom next-send` | The next first-Monday send date | 0 |
| `mailroom check issues/issue-01.md` | The seven rules of `docs/email-rules.md`, one problem per line | 0 clean · 1 problems |
| `mailroom import data/new-signups.csv` | Shape through the model, meaning through our rules, row by row | 0 clean · 1 rejected rows · 2 stop (no file, wrong columns) |
| `mailroom send --dry-run issues/issue-01.md` | Write `outbox/plan.json`, send nothing | 0 · 1 problems |
| `mailroom send --from-plan` | Re-check the plan through the model and the rules | 0 · 1 problems |
| `mailroom send issues/issue-01.md` | Check first, then send to the practice server | 0 · 1 server said no · 2 refused / no connection |
| `mailroom send-one issues/issue-01.md --to delivered@resend.dev` | One email, with retry and an idempotency key | same as send |
| `mailroom report` | Who got the last send, per group, and which failed | 0 · 2 no receipt |
| `mailroom guard` | Read a Claude Code hook's tool call (JSON on stdin), check every `to`, `cc`, `bcc` with the recipient rule | 0 allowed · 2 blocked, reasons on stderr |

Shared flags: `--run-date` (never read today inside the logic), `--strict`,
`--subscribers` (point the roster commands at another CSV), `--latency`,
`--at-once` (send at most this many at a time).

## The rules

The seven email rules live in `docs/email-rules.md` and are enforced by
`mailroom check`. The shape of a subscriber row is enforced by a Pydantic
model; the meaning (whose domains, which dates) is enforced by our own rules.
Data from outside - CSV, the plan, the sent receipt, a hook's tool call -
always goes through a model before any code uses it.

## Sending, on purpose

- The key and the server address come from the environment
  (`RESEND_API_KEY`, `RESEND_API_URL`), never from code.
- Sending works only against localhost, and only to `@example.com` /
  `@resend.dev`. The guards run before any request.
- Every status is handled on purpose: 422, 401, 404 with their own messages;
  a 429 or 5xx (and only those) is retried, at most 3 tries, waiting
  0.5 s then 1.0 s. A 4xx is never retried.
- Every send carries an idempotency key, so a retry cannot send twice.
- `--at-once 5` sends five at a time over asyncio; the results come back in
  the plan's order.

Start the practice server like this:

```bash
npx emulate@0.12.3 start --service resend
```

## Why httpx and not the vendor SDK

We send with httpx, not the resend SDK. The SDK builds the request and maps
errors, and never retries; the retry, the guards and the limit are ours.
The comparison lives in `docs/sdk-vs-httpx.md`.

## How this repository is shaped

```
mailroom/
├── AGENTS.md               # rules for working on Mailroom (they grew, step by step)
├── docs/
│   ├── email-rules.md      # the seven rules
│   └── sdk-vs-httpx.md     # why we send with httpx
├── notes/
│   └── predictions.md      # my answers before every step, never changed after
├── data/                   # subscribers and sign-ups (practice addresses only)
├── issues/                 # the newsletter issues
├── src/mailroom/           # one module per job; only commands.py prints
│   ├── subscribers.py      # the model, the row rules
│   ├── dates.py            # next first Monday, date parsing
│   ├── issues.py           # the Issue object
│   ├── checks.py           # the seven rules as checks
│   ├── plan.py             # the dry-run plan, checked on the way back too
│   ├── sending.py          # guards, retry, limits, the hook guard
│   ├── report.py           # the sent receipt, per-group counts, failures
│   └── commands.py         # the command line; the only module that prints
├── tests/                  # behaviors first: every test was red before green
└── .github/                # CI (checks), pull request template, CODEOWNERS
```

## How it was built

Every step followed the same shape: predictions first, then tests failing,
then the code that makes them pass, committed in that order. Every change
after step 18 arrived as a pull request with evidence, and the `checks`
workflow had to be green before the merge. Three releases mark the route:

- **v1.0** - the tool works end to end: subscribers, checks, import, plan,
  send with retry and limits, report; protected main; reviewed PRs.
- **v1.0.1** - a bad merge (an issue with an `http://` link) went out, was
  reverted cleanly, and rule 7 (https only) now stops it forever.
- **v1.1** - `mailroom guard`: the same recipient rule your Email Studio's
  hook calls. One copy of the rule, tested here.

## Using Mailroom in an Email Studio

Install the released tool and let hooks run it - code enforces the fixed
rules, Claude handles the judgment:

```bash
uv tool install git+https://github.com/IMRANALI25/mailroom@v1.1
```

In the studio, a PostToolUse hook runs `mailroom check` on every email saved
under `campaigns/`, and the send-guard hook pipes each send tool call to
`mailroom guard`. The studio part of the lab lives in its own folder; what
matters here is that the rules have exactly one home: Mailroom's.
