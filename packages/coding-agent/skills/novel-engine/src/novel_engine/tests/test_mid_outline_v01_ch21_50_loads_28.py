# -*- coding: utf-8 -*-
"""提交 2.3 验收（CUJ-1 Then 锁定）：ch21–50 中纲重生成 + 审计批准后，
load_mid_outline_batch(21, 50) 返回 28 条（旧行为 = 0 条，因旧条目
meta.status=draft 无 per-entry status → loader 全部跳过），且全部带
escalation/pov 新字段。"""
from __future__ import annotations

from pathlib import Path

from novel_engine.condensed.mid_outline_loader import clear_cache, load_mid_outline_batch

_SRC = Path(__file__).resolve().parents[1]


def test_mid_outline_v01_ch21_50_loads_28():
    clear_cache()
    entries = load_mid_outline_batch(_SRC / "config" / "planning", 21, 50)
    assert len(entries) == 28, f"ch21–50 应加载 28 条 approved 条目（旧行为 0）: got {len(entries)}"
    chapters = [e["chapter"] for e in entries]
    assert chapters == sorted(chapters) and len(set(chapters)) == 28
    # 全部带 escalation/pov（提交 2.1 生成器 6 字段产物 + 2.2 loader 透传）。
    for e in entries:
        assert "escalation" in e, f"ch{e['chapter']} 缺 escalation：{e}"
        assert e.get("escalation") in (0, 1, 2, 3), f"ch{e['chapter']} escalation 非 0-3: {e.get('escalation')}"
        assert e.get("pov"), f"ch{e['chapter']} 缺 pov: {e}"
    clear_cache()


def test_mid_outline_v01_ch1_20_loads_node_free_entries():
    """ch1–20 重生成：15 条无节点章（节点章 1/2/5/9/17 由 milestone 供给，无条目）。"""
    clear_cache()
    entries = load_mid_outline_batch(_SRC / "config" / "planning", 1, 20)
    assert len(entries) == 15, f"ch1–20 应加载 15 条（15 无节点章）: got {len(entries)}"
    for e in entries:
        assert e["chapter"] in {3, 4, 6, 7, 8, 10, 11, 12, 13, 14, 15, 16, 18, 19, 20}
    clear_cache()
