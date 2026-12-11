"""Independent post-migration checks, run against the files that were written, not in-memory results."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from .config import Config
from .normalize import clean_text, parse_steps
from .pipeline import read_rows


def verify(input_path: Path, config: Config, out_dir: Path) -> list[str]:
    problems: list[str] = []
    _, rows = read_rows(input_path)
    data = json.loads((out_dir / "migrated_test_cases.json").read_text(encoding="utf-8"))
    with open(out_dir / "rejects.csv", newline="", encoding="utf-8") as fh:
        rejected_rows = {int(r["row_no"]) for r in csv.DictReader(fh)}
    cases = data["test_cases"]
    folder_ids = {f["id"] for f in data["folders"]}

    if len(rows) != len(cases) + len(rejected_rows):
        problems.append(f"count mismatch: {len(rows)} source rows vs {len(cases)} migrated + {len(rejected_rows)} rejected")

    keys = [c["external_key"] for c in cases]
    for key in {k for k in keys if keys.count(k) > 1}:
        problems.append(f"{key} appears more than once in the output")

    by_key = {c["external_key"]: c for c in cases}
    id_col, steps_col = config.columns["id"], config.columns["steps"]
    claimed: set[str] = set()
    for row_no, row in enumerate(rows, start=2):
        legacy_id = (row.get(id_col) or "").strip()
        if row_no in rejected_rows:
            continue
        if legacy_id not in by_key:
            problems.append(f"row {row_no} ({legacy_id or 'no ID'}) is neither migrated nor rejected")
            continue
        claimed.add(legacy_id)
        expected_steps = len(parse_steps(clean_text(row.get(steps_col))[0]))
        actual = len(by_key[legacy_id]["steps"])
        if expected_steps != actual:
            problems.append(f"{legacy_id}: source has {expected_steps} steps, output has {actual}")
    for key in set(by_key) - claimed:
        problems.append(f"{key} is in the output but not traceable to a source row")

    allowed_priorities = set(config.priority_map.values()) | {config.default_priority}
    allowed_types = set(config.type_map.values()) | {config.default_type}
    for c in cases:
        if c["folder_id"] not in folder_ids:
            problems.append(f"{c['external_key']}: unknown folder {c['folder_id']}")
        if c["priority"] not in allowed_priorities:
            problems.append(f"{c['external_key']}: priority '{c['priority']}' not in the mapping")
        if c["type"] not in allowed_types:
            problems.append(f"{c['external_key']}: type '{c['type']}' not in the mapping")
    return problems
