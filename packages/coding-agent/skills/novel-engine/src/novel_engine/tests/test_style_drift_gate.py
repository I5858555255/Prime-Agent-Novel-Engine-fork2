# -*- coding: utf-8 -*-
"""R4 语体漂移门 MODERN_DRIFT_TERMS（确定性词表 + blocking 门 + 生成期 guard）。

- check_prose 新增 blocking 门 modern_drift（waivable=True，同 cognition_boundary）：
  现代分析/系统论词汇（物理封闭/自我节奏控制/视觉对光影变化敏感/系统/变量/
  频率/数据/建模/阈值…）不得出现在正文；
- style_drift_terms(chapter, subject) 是 stage_forbidden_terms 的兄弟函数
  （章无关，全卷生效）；
- draft_guard 并入 MODERN_DRIFT_TERMS，生成期即提示（不污染认知边界词表）。
阴：纯古风正文 0 命中。零 LLM。
"""
from __future__ import annotations

from novel_engine.condensed.accept_check import (MODERN_DRIFT_TERMS, check_prose,
                                                 style_drift_terms)
from novel_engine.condensed.draft_guard import draft_guard

_CARD = {
    "chapter": 9,
    "scenes": [{
        "id": "S1", "location": "里屋", "time": "夜晚", "pov": "陈老根",
        "cast": ["陈老根", "陆烬"],
        "beats": [{"id": "S1-B1", "event_ids": ["E1"],
                   "action": "陈老根守夜", "cause": "风雪", "outcome": "陆烬安睡"}],
    }],
}
_MANIFEST = {"chapter": 9, "expanded_target_han": 10, "expanded_range": [0, 100000]}


def test_modern_drift_flags_mixed_ancient_prose():
    prose = "陆烬处于物理封闭状态，进行自我节奏控制，视觉对光影变化敏感。"
    rep = check_prose(prose, _CARD, _MANIFEST)
    gate = [b for b in rep["blocking"] if b["check"] == "modern_drift"]
    assert len(gate) == 1, f"modern_drift 应恰好 1 条 blocking：{gate}"
    assert gate[0]["waivable"] is True
    assert "物理封闭" in gate[0]["detail"]
    assert "自我节奏控制" in gate[0]["detail"]
    assert "视觉对光影变化敏感" in gate[0]["detail"]


def test_clean_ancient_prose_no_fire():
    prose = "陈老根封死门窗，借叩击稳住心神，眼睛只跟着光影走。"
    rep = check_prose(prose, _CARD, _MANIFEST)
    assert not any(b["check"] == "modern_drift" for b in rep["blocking"])


def test_style_drift_terms_is_chapter_independent_vocabulary():
    terms = style_drift_terms(9)
    assert "物理封闭" in terms and "阈值" in terms
    # 全卷生效：第 1 章与第 316 章后词表相同（语体漂移与认知边界阶段无关）
    assert style_drift_terms(1) == terms
    assert style_drift_terms(4000) == terms
    assert set(MODERN_DRIFT_TERMS) == set(terms)


def test_draft_guard_surfaces_modern_drift_terms():
    # 生成期 guard：即使该章无认知边界禁词，语体漂移词表也必须提示
    block = draft_guard(9)
    assert "现代" in block or "语体" in block, "draft_guard 须含语体漂移段落"
    for term in ("物理封闭", "系统", "建模"):
        assert term in block
