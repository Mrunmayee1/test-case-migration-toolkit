"""Map one legacy row to the target shape, collecting issues instead of failing silently."""
from __future__ import annotations

from dataclasses import dataclass

from .config import Config
from .normalize import clean_text, parse_steps, split_folder, split_list


@dataclass
class Issue:
    row_no: int
    legacy_id: str
    level: str  # error (row rejected) | warning (row migrated, needs a look)
    code: str
    message: str


def _get(row: dict, config: Config, key: str) -> str:
    col = config.columns.get(key)
    return (row.get(col) or "") if col else ""


def map_row(row_no: int, row: dict, config: Config) -> tuple[dict | None, list[str], list[Issue]]:
    """Return (test case or None, folder path, issues)."""
    issues: list[Issue] = []
    legacy_id = _get(row, config, "id").strip()

    def issue(level: str, code: str, message: str) -> None:
        issues.append(Issue(row_no, legacy_id, level, code, message))

    title, _ = clean_text(_get(row, config, "title"))
    title = " ".join(title.split())
    if not legacy_id:
        issue("error", "E101", "missing legacy ID")
    if not title:
        issue("error", "E102", "missing title")

    steps_text, steps_html = clean_text(_get(row, config, "steps"))
    expected_text, expected_html = clean_text(_get(row, config, "expected"))
    if steps_html or expected_html:
        issue("warning", "W201", "HTML was stripped from steps or expected result")
    steps = parse_steps(steps_text)
    expected = parse_steps(expected_text)
    if not steps and config.require_steps:
        issue("error", "E103", "no steps")

    if any(i.level == "error" for i in issues):
        return None, [], issues

    if len(title) > config.max_title_length:
        title = title[: config.max_title_length - 3].rstrip() + "..."
        issue("warning", "W202", f"title truncated to {config.max_title_length} characters")

    paired: list[dict] = []
    if steps:
        if len(expected) == len(steps):
            exp = expected
        elif len(expected) == 1:
            exp = [""] * (len(steps) - 1) + expected  # one overall result: attach to the last step
            issue("warning", "W203", "single expected result attached to the last step")
        elif not expected:
            exp = [""] * len(steps)
            issue("warning", "W204", "no expected results")
        elif len(expected) > len(steps):
            # never drop text: fold the extra expected results into the last step
            exp = expected[: len(steps) - 1] + ["\n".join(expected[len(steps) - 1:])]
            issue("warning", "W205", f"{len(steps)} steps but {len(expected)} expected results; "
                  f"extras merged into the last step")
        else:
            exp = expected + [""] * (len(steps) - len(expected))
            issue("warning", "W205", f"{len(steps)} steps but {len(expected)} expected results; paired by position")
        paired = [{"index": n, "action": a, "expected": e} for n, (a, e) in enumerate(zip(steps, exp), 1)]

    raw_priority = _get(row, config, "priority").strip()
    priority = config.priority_map.get(raw_priority.lower())
    if priority is None:
        priority = config.default_priority
        issue("warning", "W207", f"priority '{raw_priority}' not mapped, used '{priority}'" if raw_priority
              else f"no priority, used '{priority}'")

    raw_type = _get(row, config, "type").strip()
    ttype = config.type_map.get(raw_type.lower())
    if ttype is None:
        ttype = config.default_type
        issue("warning", "W208", f"type '{raw_type}' not mapped, used '{ttype}'" if raw_type
              else f"no type, used '{ttype}'")

    pre, _ = clean_text(_get(row, config, "preconditions"))
    case = {
        "external_key": legacy_id,
        "name": title,
        "priority": priority,
        "type": ttype,
        "preconditions": pre,
        "steps": paired,
        "refs": split_list(_get(row, config, "refs")),
        "custom": {"legacy_created_by": _get(row, config, "created_by").strip()},
    }
    folder = split_folder(_get(row, config, "section"), config.folder_separators)
    if not folder:
        issue("warning", "W209", "no section, placed in 'Unsorted'")
        folder = ["Unsorted"]
    return case, folder, issues
