# -*- coding: utf-8 -*-
"""提交 2.1：generate_mid_outline LLM 行输出 6 字段解析单测。

行格式：ch<N>|core_event|characters|boundary_note|escalation|pov
- escalation 缺省/非 0-3 整数 = None（审计 1.4 升级重导一致性据此 needs_regenerate）；
- pov 缺省/无 = "陆烬"（OQ2 婴儿 POV 数据源；本生成器产物恒带 pov）。
_generate_batch 为 async LLM 通道，单测直测其行解析内层（_parse_batch_lines 抽离）。
"""
from __future__ import annotations

from novel_engine.scripts.generate_mid_outline import _parse_batch_lines


def test_parse_six_fields_full():
    line = "ch21|陈老根带陆烬首次进县城赶集，偶遇猎户老周|C001,C002|无|1|陈老根"
    out = _parse_batch_lines(line)
    assert len(out) == 1
    e = out[0]
    assert e["chapter"] == 21
    assert e["core_event"].startswith("陈老根带陆烬")
    assert e["characters"] == ["C001", "C002"]
    assert e["boundary_note"] is None          # "无" → None
    assert e["escalation"] == 1
    assert e["pov"] == "陈老根"


def test_parse_missing_escalation_pov_defaults():
    # 4 字段旧行（无 escalation/pov）→ escalation=None、pov 缺省 "陆烬"。
    line = "ch22|陈老根教陆烬辨认草药|C001,C002|无"
    out = _parse_batch_lines(line)
    e = out[0]
    assert e["escalation"] is None
    assert e["pov"] == "陆烬"


def test_parse_invalid_escalation_clamped_to_none():
    line = "ch23|冲突爆发|C001|无|9|陆烬"      # 9 越界 → None
    e = _parse_batch_lines(line)[0]
    assert e["escalation"] is None


def test_parse_boundary_note_kept():
    line = "ch9|陈老根深夜演练呼吸法|C002|需人工确认：呼吸法揭示边界|2|陈老根"
    e = _parse_batch_lines(line)[0]
    assert e["boundary_note"] == "需人工确认：呼吸法揭示边界"
    assert e["escalation"] == 2
    assert e["pov"] == "陈老根"


def test_parse_placeholder_core_event_skipped():
    """占位回显（LLM 回显字段名/模板词作 core_event）不入 parsed → 缺失章重试路径。"""
    text = "ch7|核心事件|C001,C002|无|1|陈老根\nch8|陈老根井边打水|C001,C002|无|0|陈老根"
    out = _parse_batch_lines(text)
    assert [e["chapter"] for e in out] == [8]  # ch7 占位被剔除


def test_parse_field_echo_core_event_skipped():
    """字段名回显（LLM 把 'core_event：…' 整串写进事件文本，半角/全角冒号）不入 parsed。"""
    text = 'ch13|core_event：赵小石头推搡陆烬|C001,C002|无|1|陈老根\nch14|陈老根夜练呼吸法|C002|无|0|陆烬'
    out = _parse_batch_lines(text)
    assert [e["chapter"] for e in out] == [14]  # ch13 字段名回显被剔除
