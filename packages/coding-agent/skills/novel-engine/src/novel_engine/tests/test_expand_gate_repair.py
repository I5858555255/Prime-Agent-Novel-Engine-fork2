# -*- coding: utf-8 -*-
"""提交 1.1：门 A/B 专用 repair（GATE_REPAIR_TEMPLATE + 前缀分流解析）TDD。

REPAIR_TEMPLATE 专用于禁词换词（禁止结构删改），修不了门 A/B 的唯二合法动作
（删重复块 / 删自创行为）→ GATE_REPAIR_TEMPLATE 显式允许删除/改写违规段；
模板选择优先级：门 A/B 违例存在时优先 GATE_REPAIR_TEMPLATE，字数缺口由既有
continue 分支 + post-loop trim 回拉（非破坏护栏 han ≥ max(0.5·pre, pre−600) 不变）。
detail 定稿格式（与 accept_check 同源）：
- 门 A `intra_chapter_repeat: para{a}~para{b} ratio={r:.2f} suspected_recap={True|False}`（每对一行）
- 门 B `behavior_drift: '{词}' @ '{所在句≤40字}'`（每命中一行）
解析器按前缀分流，不再靠禁词方括号正则。
"""
from __future__ import annotations

from novel_engine.condensed.expand_run import (
    GATE_REPAIR_TEMPLATE,
    _collect_gate_violations,
    _gate_violations_present,
)


def test_gate_repair_template_allows_structural_edit():
    prompt = GATE_REPAIR_TEMPLATE.format(
        gate_violations=(
            "intra_chapter_repeat: para3~para7 ratio=1.00 suspected_recap=True\n"
            "behavior_drift: '古玉' @ '他想起那日拾到的古玉'"
        ),
        forbidden_terms="",
        prose="被阻断的正文……",
    )
    # 显式允许删除/改写违规段（区别于 REPAIR_TEMPLATE 的"只替换词"）。
    assert "删除" in prompt
    assert "改写" in prompt
    assert "para3~para7" in prompt
    assert "古玉" in prompt


def test_collect_gate_violations_parses_both_forms():
    report = {"blocking": [
        {"check": "intra_chapter_repeat",
         "detail": ("intra_chapter_repeat: para1~para5 ratio=0.95 suspected_recap=True\n"
                    "intra_chapter_repeat: para2~para6 ratio=0.61 suspected_recap=False")},
        {"check": "behavior_drift",
         "detail": "behavior_drift: '古玉' @ '他想起那日拾到的古玉'"},
    ]}
    lines = _collect_gate_violations(report)
    assert "intra_chapter_repeat: para1~para5 ratio=0.95" in lines[0]
    assert "intra_chapter_repeat: para2~para6 ratio=0.61" in lines[1]
    assert any(l.startswith("behavior_drift:") for l in lines)


def test_collect_gate_violations_absent_for_plain_blocks():
    # 禁词/婴儿自分析类 blocking 不进门 A/B 解析器（前缀分流，不靠方括号正则）。
    report = {"blocking": [
        {"check": "cognition_boundary", "detail": "stage-forbidden terms (ch5): ['频率']"},
        {"check": "infant_self_awareness", "detail": "infant POV self-analysis phrases: ['他意识到']"},
    ]}
    assert _collect_gate_violations(report) == []


def test_gate_violations_present_selects_gate_template():
    gate_report = {"blocking": [
        {"check": "behavior_drift", "detail": "behavior_drift: '古玉' @ 'x"}]}
    plain_report = {"blocking": [
        {"check": "cognition_boundary", "detail": "stage-forbidden terms (ch5): ['频率']"}]}
    empty_report = {"blocking": []}
    assert _gate_violations_present(gate_report) is True
    assert _gate_violations_present(plain_report) is False
    assert _gate_violations_present(empty_report) is False
