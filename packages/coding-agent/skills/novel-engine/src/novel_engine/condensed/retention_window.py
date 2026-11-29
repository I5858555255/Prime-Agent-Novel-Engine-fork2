"""Retention-window data plane (Q4=b): a design-side, human-authored early-hook
density window overlay for `story_arc.check_arc`.

Distinct from the OQ1 reader-analytics plane (`retention_feed_20.json`,
consumed by `viral_loop`): this file is the *design* side — a fixed golden
opening window that tightens `hook_density`'s `ratio` over ch1–10 (0.4 -> 0.5)
without touching `arc_constraints.json`. Loader mirrors `story_arc.load_arc`
discipline: a missing/empty/malformed file returns `None` (an explicit
"no window" signal — never fabricated, never raises on absence).

No LLM, no network. Fully deterministic: same file -> same result.
"""
from __future__ import annotations

import json
from pathlib import Path

# Path resolution mirrors `satisfaction.arc_path()` (source-relative config
# dir, module-location based — no cwd dependence, no hardcoded absolute path).
# The window file lives in the planning config tree next to the other
# human-authored planning data (volumes.json, mid_outline_*.json).
_CONFIG = Path(__file__).resolve().parent.parent / "config" / "planning" / "retention_window.json"

_UNSET = object()


def retention_window_path() -> Path:
    """Location of retention_window.json (source-relative, like arc_path())."""
    return _CONFIG


def load_retention_window(path=None) -> dict | None:
    """Load the retention-window file. Missing/empty/non-object/corrupt file
    -> None (explicit no-window; NEVER a fabricated window, never a raise on
    absence). A valid file is a JSON object carrying `windows`; unrecognized
    keys are ignored (forward compat)."""
    p = Path(path) if path is not None else _CONFIG
    if not p.exists():
        return None
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    if not isinstance(raw, dict):
        return None
    return raw


def hook_threshold(chapter: int, window_doc=_UNSET, path=None) -> tuple[int, float, int] | None:
    """For `chapter`, the window override (min_hooks, ratio, window) or None.

    - `window_doc` omitted -> the shipped file is loaded (the production path,
      what `story_arc.check_arc` calls). Passing `window_doc` explicitly
      (including `None`, the tests' "no window" case) bypasses the file
      entirely.
    - Missing file / no windows / chapter outside every `range` -> None
      (caller falls back to the arc-global hook_density).
    - On a hit, `hook_min` maps onto the arc `min_hooks` semantic; `window`
      defaults to the arc-global sliding-window size (5) when absent; `ratio`
      is the window's tightened density. Deterministic.
    """
    doc = load_retention_window(path) if window_doc is _UNSET else window_doc
    if not isinstance(doc, dict):
        return None
    for win in doc.get("windows", []) or []:
        if not isinstance(win, dict):
            continue
        rng = win.get("range")
        if not (isinstance(rng, list) and len(rng) == 2
                and isinstance(rng[0], int) and isinstance(rng[1], int)
                and rng[0] <= chapter <= rng[1]):
            continue
        min_hooks = win.get("hook_min")
        if not isinstance(min_hooks, int) or isinstance(min_hooks, bool):
            min_hooks = 4  # arc-global min_hooks default (HOO_MIN_DEFAULT)
        ratio = win.get("ratio", 0.5)
        if not isinstance(ratio, (int, float)) or isinstance(ratio, bool) or not 0.0 <= ratio <= 1.0:
            ratio = 0.5
        window = win.get("window")
        if not isinstance(window, int) or isinstance(window, bool) or window <= 0:
            window = 5  # arc-global sliding-window size (arc_constraints window=5)
        return (min_hooks, float(ratio), window)
    return None
