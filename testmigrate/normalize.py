"""Clean up text that legacy tools export: HTML fragments, entities, odd whitespace, numbered steps."""
from __future__ import annotations

import html
import re

_BREAK_RE = re.compile(r"<\s*(br\s*/?|/p|/li|/div)\s*>", re.I)
_TAG_RE = re.compile(r"<[^>]+>")
_STEP_RE = re.compile(r"^\s*(\d+)[.)]\s*(.*)$")


def clean_text(value: str | None) -> tuple[str, bool]:
    """Return (clean text, html_was_present). Keeps line breaks, collapses other whitespace."""
    if not value:
        return "", False
    had_html = bool(_TAG_RE.search(value))
    text = _BREAK_RE.sub("\n", value)
    text = _TAG_RE.sub("", text)
    text = html.unescape(text)
    text = text.replace("\u00a0", " ").replace("\u200b", "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.split("\n")]
    return "\n".join(ln for ln in lines if ln), had_html


def parse_steps(text: str) -> list[str]:
    """Split a cell into steps. Numbered lines start a step; other lines continue the previous one."""
    steps: list[str] = []
    for line in text.split("\n"):
        if not line.strip():
            continue
        m = _STEP_RE.match(line)
        if m:
            steps.append(m.group(2).strip())
        elif steps and any(_STEP_RE.match(s) for s in text.split("\n")):
            steps[-1] += " " + line.strip()
        else:
            steps.append(line.strip())
    return steps


def split_folder(section: str, separators: list[str]) -> list[str]:
    """'Checkout > Promo codes' and 'Checkout/Promo codes' give the same folder path."""
    parts = [section]
    for sep in separators:
        parts = [p for chunk in parts for p in chunk.split(sep)]
    return [re.sub(r"\s+", " ", p).strip() for p in parts if p.strip()]


def split_list(value: str) -> list[str]:
    return [p.strip() for p in re.split(r"[,;]", value) if p.strip()]
