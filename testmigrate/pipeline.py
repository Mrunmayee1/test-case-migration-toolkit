"""Read, map, de-duplicate and assemble the migrated output. Pure functions, no file writing."""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from pathlib import Path

from .config import Config
from .mapper import Issue, map_row


@dataclass
class MigrationResult:
    project: str
    folders: list[dict]
    cases: list[dict]
    rejects: list[dict]  # {"row_no", "legacy_id", "reason", "raw": {...}}
    issues: list[Issue]
    source_rows: int
    source_header: list[str] = field(default_factory=list)


def read_rows(path: Path) -> tuple[list[str], list[dict]]:
    text = Path(path).read_text(encoding="utf-8-sig")
    reader = csv.DictReader(io.StringIO(text, newline=""))
    return list(reader.fieldnames or []), list(reader)


def migrate(path: Path, config: Config) -> MigrationResult:
    header, rows = read_rows(path)
    missing = [col for key, col in config.columns.items() if key in ("id", "title", "steps") and col not in header]
    if missing:
        raise ValueError(f"input is missing required column(s): {', '.join(missing)}")

    cases: list[dict] = []
    case_folders: list[list[str]] = []
    rejects: list[dict] = []
    issues: list[Issue] = []
    seen: dict[str, int] = {}

    for row_no, row in enumerate(rows, start=2):  # record 1 is the header
        case, folder, row_issues = map_row(row_no, row, config)
        if case is not None and case["external_key"] in seen:
            row_issues.append(Issue(row_no, case["external_key"], "error", "E104",
                                    f"duplicate legacy ID (first seen on row {seen[case['external_key']]})"))
            case = None
        issues += row_issues
        if case is None:
            reasons = "; ".join(i.message for i in row_issues if i.level == "error")
            rejects.append({"row_no": row_no, "legacy_id": (row.get(config.columns["id"]) or "").strip(),
                            "reason": reasons, "raw": row})
            continue
        seen[case["external_key"]] = row_no
        cases.append(case)
        case_folders.append(folder)

    paths = sorted({"/".join(f) for f in case_folders})
    folder_ids = {p: f"F{n:03d}" for n, p in enumerate(paths, 1)}
    folders = [{"id": folder_ids[p], "path": p} for p in paths]
    for case, folder in zip(cases, case_folders):
        case["folder_id"] = folder_ids["/".join(folder)]

    by_folder_title: dict[tuple[str, str], str] = {}
    for case in cases:  # duplicate names in one folder are legal but confusing
        key = (case["folder_id"], case["name"].lower())
        if key in by_folder_title:
            issues.append(Issue(seen[case["external_key"]], case["external_key"], "warning", "W210",
                                f"same name as {by_folder_title[key]} in the same folder"))
        else:
            by_folder_title[key] = case["external_key"]

    return MigrationResult(config.target_project, folders, cases, rejects, issues, len(rows), header)
