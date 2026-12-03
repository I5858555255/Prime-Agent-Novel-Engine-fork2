# -*- coding: utf-8 -*-
"""R5 中纲要务（T8）：ch1–10 两任务 boundary_note。

- ≥1 章 boundary_note = 村庄组织性反应（族老/里正上门要孩子或报里正，
  或明确"装聋作哑"）；
- ≥1 章 boundary_note = 陈老根说破触发规律（观察总结章，把 R3 触发
  阈值表落到叙事）。
ch1–10 全部条目 status=approved（中纲要务随新根 v3 重生成时透传）。
零 LLM；只读 config 数据。
"""
from __future__ import annotations

import json
from pathlib import Path

from novel_engine.condensed.mid_outline_loader import load_mid_outline_batch


_SRC = Path(__file__).resolve().parents[1]
if str(_SRC) not in __import__("sys").path:
    import sys
    sys.path.insert(0, str(_SRC))

PLANNING = _SRC / "config" / "planning"
MID_OUTLINE = PLANNING / "mid_outline_V01_ch1-20.json"


def test_ch1_10_carry_two_task_boundary_notes():
    entries = load_mid_outline_batch(PLANNING, 1, 10)
    notes = " ".join(e.get("boundary_note") or "" for e in entries)
    assert "族老" in notes or "里正" in notes, "组织性反应任务（族老/里正）须有 boundary_note"
    assert "说破" in notes or "触发" in notes, "触发规律说破任务须有 boundary_note"
    # 两任务落在不同章
    org = [e["chapter"] for e in entries if any(k in (e.get("boundary_note") or "") for k in ("族老", "里正"))]
    reveal = [e["chapter"] for e in entries if any(k in (e.get("boundary_note") or "") for k in ("说破", "触发"))]
    assert org and reveal and not (set(org) & set(reveal)), "两任务须各占一章"


def test_ch1_10_all_status_approved():
    data = json.loads(MID_OUTLINE.read_text(encoding="utf-8"))
    entries_in_range = {ch: e for ch, e in data["entries"].items() if 1 <= int(ch) <= 10}
    assert entries_in_range, "ch1–10 无中纲条目"
    assert all(e.get("status") == "approved" for e in entries_in_range.values())
    # 组织反应章与观察总结章不得破坏既有 core_event
    for e in entries_in_range.values():
        assert (e.get("core_event") or "").strip()
