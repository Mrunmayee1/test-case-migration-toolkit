from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Callable

from .config import load_config
from .output import render_report, write_outputs
from .pipeline import migrate
from .verify import verify


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="testmigrate", description="Migrate legacy test cases to a target import file.")
    sub = p.add_subparsers(dest="command", required=True)
    for name, help_ in (("migrate", "Map, validate and write the migrated file"),
                        ("verify", "Re-check written output against the source")):
        s = sub.add_parser(name, help=help_)
        s.add_argument("--input", type=Path, required=True, help="Legacy CSV export")
        s.add_argument("--config", type=Path, default=Path("config/mapping.json"))
        s.add_argument("--out", type=Path, default=Path("out"))
        if name == "migrate":
            s.add_argument("--dry-run", action="store_true", help="Report only; write no files")
            s.add_argument("--strict", action="store_true", help="Exit 1 if any row was rejected")
    return p


def main(argv: list[str] | None = None, out: Callable[[str], None] = print) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = load_config(args.config)
        if args.command == "verify":
            problems = verify(args.input, config, args.out)
            out("Verification passed." if not problems else "Verification FAILED:\n" + "\n".join(f"- {p}" for p in problems))
            return 1 if problems else 0

        result = migrate(args.input, config)
        if args.dry_run:
            out(render_report(result, None, dry_run=True))
            return 1 if args.strict and result.rejects else 0
        write_outputs(result, args.out)
        problems = verify(args.input, config, args.out)
        report = render_report(result, problems)
        (args.out / "migration_report.md").write_text(report, encoding="utf-8")
        out(report)
        out(f"Files written to {args.out}/ (migrated_test_cases.json, rejects.csv, migration_report.md)")
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if problems:
        return 1
    return 1 if args.strict and result.rejects else 0
