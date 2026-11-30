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
