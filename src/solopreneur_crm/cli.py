from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .config import CRMConfig
from .privacy import compile_patterns, scan_path
from .reminders import (
    apply_plan,
    build_candidates,
    build_plan,
    completed_generated_reminders,
    load_existing_generated_reminders,
)
from .workbook import (
    append_completed_interactions,
    create_template,
    refresh_dashboard,
    validate_workbook,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="solopreneur-crm")
    subparsers = parser.add_subparsers(dest="command", required=True)

    template_parser = subparsers.add_parser("create-template", help="Create a synthetic workbook")
    template_parser.add_argument("--output", required=True, help="Output .xlsx path")

    scan_parser = subparsers.add_parser("scan", help="Scan files for common private data")
    scan_parser.add_argument("path", nargs="?", default=".")
    scan_parser.add_argument("--config", default="config.example.json")

    reminders_parser = subparsers.add_parser("reminders", help="Plan or apply reminder sync")
    reminders_parser.add_argument("--config", default="config.example.json")
    reminders_parser.add_argument("--workbook", default=None)
    reminders_parser.add_argument("--apply", action="store_true")
    reminders_parser.add_argument("--replace-existing", action="store_true")
    reminders_parser.add_argument("--delete-obsolete", action="store_true")
    reminders_parser.add_argument("--record-completed", action="store_true")

    dashboard_parser = subparsers.add_parser("dashboard-refresh", help="Refresh dashboard formulas")
    dashboard_parser.add_argument("--config", default="config.example.json")
    dashboard_parser.add_argument("--workbook", default=None)

    validate_parser = subparsers.add_parser("validate-workbook", help="Validate workbook structure")
    validate_parser.add_argument("--config", default="config.example.json")
    validate_parser.add_argument("--workbook", default=None)

    args = parser.parse_args(argv)

    if args.command == "create-template":
        output = create_template(args.output)
        print(f"Created synthetic workbook: {output}")
        return 0

    if args.command == "scan":
        config = CRMConfig.from_file(args.config)
        findings = scan_path(Path(args.path), compile_patterns(config.sensitive_text_patterns))
        if findings:
            for finding in findings:
                print(
                    f"{finding.path}:{finding.line_number}: "
                    f"matched {finding.pattern!r}: {finding.excerpt}"
                )
            print(f"Found {len(findings)} possible sensitive value(s).", file=sys.stderr)
            return 1
        print("No sensitive text patterns found.")
        return 0

    if args.command == "reminders":
        config = CRMConfig.from_file(args.config)
        workbook_path = Path(args.workbook).resolve() if args.workbook else config.workbook_path
        candidates = build_candidates(str(workbook_path), config)
        existing = load_existing_generated_reminders(config, allow_unavailable=not args.apply)
        plan = build_plan(
            candidates,
            existing=existing,
            replace_existing=args.replace_existing,
            delete_obsolete=args.delete_obsolete,
        )
        _print_plan(plan)
        if args.record_completed:
            completions = completed_generated_reminders(config)
            count = append_completed_interactions(workbook_path, completions)
            print(f"Recorded completed generated reminders: {count}")
        if args.apply:
            apply_plan(plan, config)
            print("Applied reminder plan.")
        else:
            print("Dry run only. Re-run with --apply to write Apple Reminders.")
        return 0

    if args.command == "dashboard-refresh":
        config = CRMConfig.from_file(args.config)
        workbook_path = Path(args.workbook).resolve() if args.workbook else config.workbook_path
        refresh_dashboard(workbook_path, config)
        print(f"Refreshed dashboard: {workbook_path}")
        return 0

    if args.command == "validate-workbook":
        config = CRMConfig.from_file(args.config)
        workbook_path = Path(args.workbook).resolve() if args.workbook else config.workbook_path
        findings = validate_workbook(workbook_path, config)
        if findings:
            print(f"Workbook validation failed: {workbook_path}", file=sys.stderr)
            for finding in findings:
                print(f"  - {finding}", file=sys.stderr)
            return 1
        print(f"Workbook validation passed: {workbook_path}")
        return 0

    parser.error("unknown command")
    return 2


def _print_plan(plan) -> None:
    print("Reminder plan")
    print(f"  create: {len(plan.create)}")
    for candidate in plan.create:
        print(f"    + {candidate.due_at:%Y-%m-%d %H:%M} {candidate.title}")
    print(f"  replace: {len(plan.replace)}")
    for candidate in plan.replace:
        print(f"    ~ {candidate.due_at:%Y-%m-%d %H:%M} {candidate.title}")
    print(f"  delete obsolete: {len(plan.delete_obsolete)}")
    for key in plan.delete_obsolete:
        print(f"    - {key}")
    print(f"  skip: {len(plan.skip)}")
    for reason in plan.skip:
        print(f"    = {reason}")


if __name__ == "__main__":
    raise SystemExit(main())
