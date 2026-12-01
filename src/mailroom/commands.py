"""The mailroom command line. The only module that prints."""

import argparse
import asyncio
import datetime as dt
import json
import sys
import time
from pathlib import Path

import httpx
from pydantic import ValidationError

from mailroom import checks, dates, issues, plan, report, sending, subscribers


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="mailroom",
        description="Mailroom: Kettlebird Tea's Steep Club newsletter tool.",
    )
    parser.add_argument(
        "command",
        choices=[
            "subscribers",
            "next-send",
            "check",
            "import",
            "send",
            "send-one",
            "report",
            "guard",
        ],
    )
    parser.add_argument(
        "file", nargs="?", default=None, help="the file to read: an issue for check, signups for import"
    )
    parser.add_argument("--strict", action="store_true", help="stop at the first row problem")
    parser.add_argument("--dry-run", action="store_true", help="write the plan, send nothing")
    parser.add_argument(
        "--from-plan", action="store_true", help="check outbox/plan.json instead of sending"
    )
    parser.add_argument(
        "--to", type=str, default=None, help="recipient for send-one, e.g. delivered@resend.dev"
    )
    parser.add_argument(
        "--latency", type=float, default=None, help="a wait before each request, in seconds"
    )
    parser.add_argument(
        "--at-once", type=int, default=None, help="send at most this many at a time"
    )
    parser.add_argument("--since-days", type=int, default=None)
    parser.add_argument(
        "--subscribers",
        type=str,
        default=None,
        help="path to the subscriber CSV (default: data/subscribers.csv)",
    )
    parser.add_argument("--since", type=str, default=None, help="an exact date, e.g. 2026-10-01")
    parser.add_argument(
        "--run-date",
        type=str,
        default=None,
        help="the date this run happens, e.g. 2026-11-20. Default: today.",
    )
    args = parser.parse_args()

    # Only the command line reads today's date.
    if args.run_date is None:
        run_date = dt.date.today()
    else:
        run_date = dates.parse_date(args.run_date)

    # Every command that reads the roster can be pointed at another file.
    roster = Path(args.subscribers) if args.subscribers else subscribers.DATA_FILE

    if args.command == "subscribers":
        subscribers_list = subscribers.read_subscribers(roster)
        print(f"Total subscribers: {subscribers.total(subscribers_list)}")
        for group, count in subscribers.count_by_group(subscribers_list).items():
            print(f"{group}: {count}")
        if args.since_days is not None:
            start = run_date - dt.timedelta(days=args.since_days)
            new = subscribers.joined_in_last_days(subscribers_list, args.since_days, run_date)
            print(f"Joined in the last {args.since_days} days (since {start}): {len(new)}")
        if args.since is not None:
            new = subscribers.joined_since(subscribers_list, dates.parse_date(args.since))
            print(f"Joined since {args.since}: {len(new)}")
    elif args.command == "next-send":
        print(f"Next send: {dates.next_send(run_date)}")
    elif args.command == "check":
        if args.file is None:
            parser.error("check needs an issue file")
        problems = checks.check_issue(Path(args.file).read_text(encoding="utf-8"))
        if problems:
            for problem in problems:
                print(problem)
            sys.exit(1)
        print("OK")
        sys.exit(0)
    elif args.command == "import":
        if args.file is None:
            parser.error("import needs a signup file")
        try:
            accepted, problems = subscribers.review_rows(
                Path(args.file), run_date=run_date, strict=args.strict
            )
        except subscribers.StopError as error:
            print(error)
            sys.exit(2)
        for subscriber in accepted:
            print(f"accepted - {subscriber.full_name} <{subscriber.email}>")
        for problem in problems:
            print(f"rejected - row {problem.row}, {problem.field}: {problem.reason}")
        print(f"{len(accepted)} accepted, {len(problems)} rejected")
        sys.exit(1 if problems else 0)
    elif args.command == "send":
        if args.from_plan:
            send_plan, plan_problems = plan.read_plan(plan.PLAN_FILE)
            if send_plan is None:
                for problem in plan_problems:
                    print(problem)
                sys.exit(1)
            print(f"Plan OK: {len(send_plan.entries)} entries for {send_plan.run_date}")
            sys.exit(0)
        if args.file is None:
            parser.error("send needs an issue file")
        issue_text = Path(args.file).read_text(encoding="utf-8")
        send_plan, plan_problems = plan.make_plan(
            issue_text, subscribers.read_subscribers(roster), run_date
        )
        if send_plan is None:
            for problem in plan_problems:
                print(problem)
            sys.exit(1)
        if args.dry_run:
            plan.PLAN_FILE.parent.mkdir(parents=True, exist_ok=True)
            plan.PLAN_FILE.write_text(
                send_plan.model_dump_json(indent=2) + "\n", encoding="utf-8"
            )
            print(
                f"Plan written to {plan.PLAN_FILE}: {len(send_plan.entries)} entries "
                f"for {send_plan.run_date}"
            )
            sys.exit(0)
        server = sending.MailServer.from_env()
        started = time.monotonic()

        async def run() -> list[dict]:
            async with httpx.AsyncClient(base_url=server.url) as client:
                email_ids = await sending.send_plan(
                    server,
                    client,
                    send_plan.entries,
                    latency=args.latency or 0.0,
                    at_once=args.at_once or 0,
                    log=lambda entry: print(f"retry {entry[0]}: waiting {entry[1]}s"),
                )
                statuses = [
                    await sending.email_status_async(client, email_id)
                    for email_id in email_ids
                ]
                return [
                    {"id": email_id, "to": entry.to, "status": status}
                    for email_id, entry, status in zip(
                        email_ids, send_plan.entries, statuses
                    )
                ]

        try:
            records = asyncio.run(run())
        except sending.Refused as error:
            print(error)
            sys.exit(2)
        except httpx.ConnectError:
            print(sending.no_connection_message(server.url))
            sys.exit(2)
        except sending.SendError as error:
            print(error)
            sys.exit(1)
        took = time.monotonic() - started
        report.SENT_FILE.parent.mkdir(parents=True, exist_ok=True)
        report.SENT_FILE.write_text(
            json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print(f"sent {len(records)} emails in {took:.1f}s, receipt in {report.SENT_FILE}")
        sys.exit(0)
    elif args.command == "report":
        try:
            sent, _problems = report.read_sent(report.SENT_FILE)
        except subscribers.StopError as error:
            print(error)
            sys.exit(2)
        except FileNotFoundError:
            print(f"{report.SENT_FILE} does not exist - run a send first")
            sys.exit(2)
        counts, failures = report.report_from(sent, subscribers.read_subscribers(roster))
        for group, count in counts.items():
            print(f"{group}: {count}")
        for failure in failures:
            print(f"failed: {failure}")
        if not failures:
            print("no failures")
        sys.exit(0)
    elif args.command == "send-one":
        if args.file is None:
            parser.error("send-one needs an issue file")
        if args.to is None:
            parser.error("send-one needs --to, e.g. --to delivered@resend.dev")
        issue = issues.parse_issue(Path(args.file).read_text(encoding="utf-8"))
        problems = checks.check_parsed_issue(issue)
        if problems:
            for problem in problems:
                print(problem)
            sys.exit(1)
        server = sending.MailServer.from_env()
        first_name = args.to.split("@")[0]
        text = plan.entry_text(issue, first_name)
        with httpx.Client(base_url=server.url) as client:
            try:
                status, email_id = sending.send_one_with_retry(
                    server,
                    client,
                    args.to,
                    issue.subject or "",
                    text,
                    key=sending.idempotency_key(issue.subject or "", args.to),
                    log=lambda entry: print(f"retry {entry[0]}: waiting {entry[1]}s"),
                )
            except sending.Refused as error:
                print(error)
                sys.exit(2)
            except httpx.ConnectError:
                print(sending.no_connection_message(server.url))
                sys.exit(2)
            except sending.SendError as error:
                print(error)
                sys.exit(1)
            print(f"status {status}, id {email_id}")
            if status == 200:
                print("the server created the email")
            try:
                _code, email_status_text = sending.email_status(client, email_id)
            except httpx.ConnectError:
                print(sending.no_connection_message(server.url))
                sys.exit(2)
            except sending.SendError as error:
                print(error)
                sys.exit(1)
            print(f"server status: {email_status_text}")
        sys.exit(0)
    elif args.command == "guard":
        raw = sys.stdin.read()
        try:
            call = sending.GuardCall.model_validate_json(raw)
        except ValidationError:
            print("the hook payload is not JSON the guard can read", file=sys.stderr)
            sys.exit(2)
        problems = sending.guard_tool_call(call)
        for problem in problems:
            print(problem, file=sys.stderr)
        sys.exit(2 if problems else 0)


if __name__ == "__main__":
    main()
