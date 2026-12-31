"""P0 B4: 卷大纲 beat 树节点 schema 校验（validate_beats）。

`novel_engine/config/beat_schema.json` 定义 beat 节点字段：
beat_id / chapter / event / info_delta(必填非空) / promises / callbacks。
本模块只落 schema + 校验 + 单测，不接 expand_run（P-1 产卷大纲 beat 树时再接）。

`validate_beats(path)` 读入一个 beats 文件（JSON），逐条按 schema 校验：
- 缺任一必填字段、或 info_delta 空/缺失 → raise（`BeatSchemaError`，带具体定位）。
- 字段类型不符（chapter 非 int、promises/callbacks 非 list[str]）→ raise。
- 全部通过 → 返回规范化后的 beat 列表（供产卷大纲侧消费）。
纯确定性，零 LLM。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"
_SCHEMA_PATH = _CONFIG_DIR / "beat_schema.json"

_DEFAULT_REQUIRED = ["beat_id", "chapter", "event", "info_delta"]


class BeatSchemaError(ValueError):
    """A beat node violates beat_schema.json (missing/empty info_delta, type
    mismatch, or a required key absent). Raised by validate_beats."""


def load_beat_schema() -> dict:
    """Load beat_schema.json from config (fresh read each call: the schema is
    small and this keeps config edits live without a reload hook)."""
    return json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))


def _beats_as_list(data: Any) -> list[dict]:
    """Normalize a beats payload to a list of beat dicts.

    Accepts: a top-level list of beat dicts; a dict whose `beats` key is a
    list; or a dict mapping beat_id -> beat dict. Anything else is an error."""
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        if isinstance(data.get("beats"), list):
            items = data["beats"]
        else:
            # dict mapping beat_id -> beat dict; synthesize beat_id if absent.
            items = []
            for k, v in data.items():
                if isinstance(v, dict):
                    beat = dict(v)
                    beat.setdefault("beat_id", k)
                    items.append(beat)
                else:
                    raise BeatSchemaError(
                        f"beat mapping value for key {k!r} is not an object: {type(v).__name__}")
    else:
        raise BeatSchemaError(
            f"unsupported beats payload: expected a list of beat objects, "
            f"got {type(data).__name__}")
    return items


def _check_one(beat: dict, index: int, required: list[str],
               optional: dict) -> None:
    where = f"beat[{index}]"
    if not isinstance(beat, dict):
        raise BeatSchemaError(f"{where} is not an object: {type(beat).__name__}")
    bid = beat.get("beat_id")
    label = f"beat[{index}] (beat_id={bid!r})" if bid is not None else where
    for key in required:
        if key not in beat or beat[key] is None:
            raise BeatSchemaError(f"{label}: missing required field {key!r}")
    # info_delta is the P0 hard rule: required AND non-empty (whitespace-only
    # counts as empty — a bare space is not an information increment).
    info_delta = beat.get("info_delta")
    if not isinstance(info_delta, str) or not info_delta.strip():
        raise BeatSchemaError(
            f"{label}: 'info_delta' must be a non-empty string, "
            f"got {info_delta!r}")
    # chapter: positive int (bool is a subclass of int — reject it explicitly).
    ch = beat.get("chapter")
    if isinstance(ch, bool) or not isinstance(ch, int) or ch < 1:
        raise BeatSchemaError(
            f"{label}: 'chapter' must be a positive int, got {ch!r}")
    # beat_id / event: required already checked; ensure they are non-empty strings.
    for key in ("beat_id", "event"):
        val = beat.get(key)
        if not isinstance(val, str) or not val.strip():
            raise BeatSchemaError(f"{label}: {key!r} must be a non-empty string, got {val!r}")
    # optional lists: if present, must be list[str].
    for key in optional:
        val = beat.get(key)
        if val is None:
            continue
        if not isinstance(val, list) or any(not isinstance(x, str) for x in val):
            raise BeatSchemaError(
                f"{label}: {key!r} must be a list of strings, got {val!r}")


def validate_beats(path: str | Path) -> list[dict]:
    """Validate the beats in `path` against beat_schema.json.

    Returns the normalized list of beat dicts (a fresh copy; input untouched).
    Raises BeatSchemaError on the first violating node, naming the beat.
    """
    schema = load_beat_schema()
    required = [k for k in schema.get("required", _DEFAULT_REQUIRED)]
    optional = {k for k in schema.get("fields", {})
                if not schema["fields"][k].get("required")} & {"promises", "callbacks"}
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    beats = _beats_as_list(raw)
    for i, beat in enumerate(beats):
        _check_one(beat, i, required, optional)
    # Return normalized copies (beat_id guaranteed) without mutating the input.
    return [dict(b) for b in beats]
