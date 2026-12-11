from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

REQUIRED_COLUMN_KEYS = ("id", "title", "steps")


@dataclass
class Config:
    columns: dict[str, str]
    folder_separators: list[str] = field(default_factory=lambda: [">", "/", "\\"])
    priority_map: dict[str, str] = field(default_factory=dict)
    type_map: dict[str, str] = field(default_factory=dict)
    default_priority: str = "medium"
    default_type: str = "functional"
    max_title_length: int = 100
    require_steps: bool = True
    target_project: str = "Target project"


def load_config(path: Path) -> Config:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED_COLUMN_KEYS if k not in raw.get("columns", {})]
    if missing:
        raise ValueError(f"config.columns is missing: {', '.join(missing)}")
    return Config(
        columns=raw["columns"],
        folder_separators=raw.get("folder_separators", [">", "/", "\\"]),
        priority_map={k.lower(): v for k, v in raw.get("priority_map", {}).items()},
        type_map={k.lower(): v for k, v in raw.get("type_map", {}).items()},
        default_priority=raw.get("default_priority", "medium"),
        default_type=raw.get("default_type", "functional"),
        max_title_length=int(raw.get("max_title_length", 100)),
        require_steps=bool(raw.get("require_steps", True)),
        target_project=raw.get("target_project", "Target project"),
    )
