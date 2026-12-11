"""Write the migrated file, the rejects file and the report."""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

from .pipeline import MigrationResult


def write_outputs(result: MigrationResult, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {"project": result.project, "folders": result.folders, "test_cases": result.cases}
    (out_dir / "migrated_test_cases.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    fields = ["row_no", "legacy_id", "reason"] + result.source_header
    with open(out_dir / "rejects.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for r in result.rejects:
            writer.writerow({"row_no": r["row_no"], "legacy_id": r["legacy_id"], "reason": r["reason"], **r["raw"]})


def render_report(result: MigrationResult, problems: list[str] | None = None, dry_run: bool = False) -> str:
    warnings = [i for i in result.issues if i.level == "warning"]
    steps = sum(len(c["steps"]) for c in result.cases)
    lines = [
        "# Migration report", "",
        f"- **Target project:** {result.project}" + ("  (dry run, nothing written)" if dry_run else ""),
        f"- **Source records:** {result.source_rows}",
        f"- **Migrated:** {len(result.cases)} test cases, {steps} steps, {len(result.folders)} folders",
        f"- **Rejected:** {len(result.rejects)} (see `rejects.csv`)",
        f"- **Warnings:** {len(warnings)} on {len({w.row_no for w in warnings})} rows", "",
    ]
    if result.rejects:
        lines += ["## Rejected rows (fix in the source and re-run)", "",
                  "| Row | Legacy ID | Reason |", "|---|---|---|"]
        lines += [f"| {r['row_no']} | {r['legacy_id'] or '(none)'} | {r['reason']} |" for r in result.rejects]
        lines.append("")
    if warnings:
        by_code: dict[str, list] = defaultdict(list)
        for w in warnings:
            by_code[w.code].append(w)
        lines += ["## Warnings (migrated, but worth a look)", ""]
        for code in sorted(by_code):
            items = by_code[code]
            lines.append(f"### {code}: {len(items)} row(s)")
            lines += [f"- row {w.row_no} ({w.legacy_id}): {w.message}" for w in items]
            lines.append("")
    lines += ["## Folders", ""] + [f"- `{f['id']}` {f['path']}" for f in result.folders] + [""]
    if problems is not None:
        lines += ["## Verification", ""]
        lines += ["All checks passed: every source row is accounted for, counts reconcile, step counts match the source."
                  if not problems else "**Verification FAILED:**"]
        lines += [f"- {p}" for p in problems] + [""]
    return "\n".join(lines)
