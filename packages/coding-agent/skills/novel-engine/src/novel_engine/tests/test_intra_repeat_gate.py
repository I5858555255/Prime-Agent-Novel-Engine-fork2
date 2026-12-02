# -*- coding: utf-8 -*-
"""门 A `intra_chapter_repeat`（章内段落近重复）blocking 检查 TDD。

夹具 = 仓库内内嵌常量（不指向封存根 D:\\AI\\novel-condensed-3800）：
- 阳：旧根 ch6 稿实测 4 组 8 行偏移整块复读（L67–74 vs L75–82，实测 ratio=1.0）
  的 4 段原文内嵌为 CH6_REPEATED_PARAGRAPHS；
- 阴：ch28 型（实测 0 对 ≥0.6）两短段内嵌。
- 门 A v3 双档（2026-12-02 爽感 G7 修复）：r >= GATE_A_BLOCKING_RATIO(0.9，真复读)
  -> blocking（waivable=False，gate_a_dedup 确定性删后段兜底）；0.6 <= r < 0.9
  （近重复/首尾呼应，SequenceMatcher 同场景高估）-> warning，不阻断。
"""
from __future__ import annotations

import json
import re
from difflib import SequenceMatcher

from novel_engine.condensed.accept_check import (
    GATE_A_BLOCKING_RATIO,
    GATE_A_MIN_LEN,
    GATE_A_RATIO,
    GATE_A_SUSPECTED_RECAP,
    check_prose,
    gate_a_dedup,
)

# 实测 ch6 L67/75（组1）、L68/76、L69/77、L70/78 原文（4 段 ×2 重复 = 1.0 ratio 4 对）。
CH6_PARA_A = "陈老根保持着这个姿势，一动不动。他的肩膀有些僵硬，但他不敢动，怕惊醒了孩子。窗外的风声更大了，呜呜作响，像是在诉说着什么古老的秘密。屋内的余烬快要熄灭，最后一丝红光在黑暗中挣扎了片刻，终于黯淡下去，只剩下纯粹的黑暗。"
CH6_PARA_B = "在这黑暗中，陆烬的呼吸平稳而绵长，陈老根的呼吸则粗重而缓慢。两种呼吸交织在一起，在狭小的空间里形成了一种独特的节奏。陈老根闭上眼睛，脑海中浮现出村妇那苍白的脸，以及她眼中那份压抑的恐惧。"
CH6_PARA_C = "他伸出手，在黑暗中摸索着，握住了陆烬小小的拳头。那拳头温暖而有力，反手抓住了陈老根的手指。这一抓，仿佛抓住了某种承诺，某种无法割舍的纽带。"
CH6_PARA_D = "夜色深沉，木屋在风雨中微微摇晃，却坚固得如同磐石。门上的木牌在风中叮当作响，声声响彻幽谷，宣告着这里的存在，也守护着这里的宁静。"
CH6_REPEATED_PARAGRAPHS = [CH6_PARA_A, CH6_PARA_B, CH6_PARA_C, CH6_PARA_D,
                            CH6_PARA_A, CH6_PARA_B, CH6_PARA_C, CH6_PARA_D]
# 软档夹具（v3，ch5/ch6 误报根因的复现）：CH6_PARA_A 的改写回声，规范化相似度
# r≈0.88 ∈ [0.6, 0.9) —— 只进 warning，不进 blocking。
SOFT_ECHO_A = "陈老根保持着这个姿势，一动不动。他的肩膀有些僵硬，但他不敢动，怕惊醒了孩子。窗外的风声更大了，呜呜作响，像是在诉说着什么古老的秘密。屋内的余烬快要熄灭，最后一丝红光在黑暗中挣扎了片刻，终于黯淡下去，只剩下纯粹的黑暗。"
SOFT_ECHO_B = "陈老根保持着这个姿势，一动不动。他的肩膀有些僵硬，但他不敢动，怕惊醒了孩子。窗外的风声更大了，呜呜作响。屋内的余烬快要熄灭，最后一丝红光在黑暗中挣扎了片刻，终于黯淡下去，只剩一片沉静的黑。"
# ch28 型：0 对 ≥0.6 的短段落（实测基率 0）。
CH28_CLEAN = [
    "地下暖洞深处，黑暗浓稠得近乎固体，仿佛一堵墙，把洞外的一切隔开。",
    "迷雾在洞口翻涌，触碰到粗糙的岩壁时，发出轻微的摩擦声，像是有无数湿冷的舌头在舔舐石皮。",
]

_CARD = {
    "chapter": 6,
    "scenes": [{
        "id": "S1", "location": "屋内", "time": "深夜", "pov": "陆烬",
        "cast": ["陆烬", "陈老根"],
        "beats": [{"id": "S1-B1", "event_ids": ["E1"],
                   "action": "陈老根守夜", "cause": "风雪", "outcome": "陆烬安睡"}],
    }],
}
_MANIFEST = {"chapter": 6, "expanded_target_han": 10, "expanded_range": [0, 100000]}


def _prose(paras):
    # 补足 4000 汉字使 word_count 非 blocking，只聚焦门 A。
    filler = "夜风穿过窗缝，吹动门上的木牌。" * 400
    return "\n\n".join(paras + [filler])


def test_gate_a_constants_pinned():
    assert GATE_A_MIN_LEN == 12
    assert GATE_A_RATIO == 0.6
    assert GATE_A_SUSPECTED_RECAP == 0.9
    assert GATE_A_BLOCKING_RATIO == GATE_A_SUSPECTED_RECAP  # v3 双档
    assert GATE_A_BLOCKING_RATIO == 0.9


def test_gate_a_positive_fires_blocking_with_recap_marks():
    report = check_prose(_prose(CH6_REPEATED_PARAGRAPHS), _CARD, _MANIFEST)
    gate = [b for b in report["blocking"] if b["check"] == "intra_chapter_repeat"]
    assert len(gate) == 1, f"门 A 应恰好 1 条 blocking：{gate}"
    detail = gate[0]["detail"]
    assert "intra_chapter_repeat:" in detail
    assert "ratio=1.00" in detail
    assert "suspected_recap=True" in detail
    assert gate[0]["waivable"] is False
    # 4 组重复 = 至少 4 个段落对。
    assert detail.count("para") >= 8


def test_gate_a_negative_clean_prose_no_fire():
    report = check_prose(_prose(CH28_CLEAN), _CARD, _MANIFEST)
    assert not any(b["check"] == "intra_chapter_repeat" for b in report["blocking"])


def test_gate_a_short_paragraphs_ignored():
    # 规范化后 < min_len(=12) 的段落对不参与比对（即使内容相同也不触发）。
    short = "短句一。" * 3
    prose = "\n\n".join([short, short, "凑足字数。" * 500])
    report = check_prose(prose, _CARD, _MANIFEST)
    assert not any(b["check"] == "intra_chapter_repeat" for b in report["blocking"])


def test_gate_a_soft_band_is_warning_only():
    # v3：0.6 <= r < 0.9 的近重复（首尾呼应/同场景改写）不进 blocking，
    # 只进 warnings（commit-1 误报根因：ch5 para0~85 r=0.61、ch6 r=0.77）。
    report = check_prose(_prose([SOFT_ECHO_A, SOFT_ECHO_B]), _CARD, _MANIFEST)
    assert not any(b["check"] == "intra_chapter_repeat" for b in report["blocking"])
    warn = [w for w in report["warnings"] if w["check"] == "intra_chapter_repeat"]
    assert len(warn) == 1, f"软档应恰好 1 条 warning：{warn}"
    assert "suspected_recap=False (warning)" in warn[0]["detail"]


def test_gate_a_dedup_deletes_later_paragraphs():
    # v3：r>=0.9 复读对删后段（para4~7），前段（para0~3）保留。
    prose = _prose(CH6_REPEATED_PARAGRAPHS)
    new_prose, detail = gate_a_dedup(prose, lo=0)
    joined = " ".join(detail)
    assert "para0~para4" in joined and "para3~para7" in joined
    # 复读后半被删：新正文里每段只出现一次
    for para in (CH6_PARA_A, CH6_PARA_B, CH6_PARA_C, CH6_PARA_D):
        assert new_prose.count(para) == 1


def test_gate_a_dedup_refuses_when_han_below_lo():
    # 删段会把字数打到 lo 以下 -> 拒绝（原样返回），detail 标 refused。
    from novel_engine.condensed.accept_check import han_count
    prose = _prose(CH6_REPEATED_PARAGRAPHS)  # 8 段 = 4 段 ×2 复读
    lo = han_count(prose) - 5  # 删 4 段（~430 字）必破 lo，仅删 0 段不破
    new_prose, detail = gate_a_dedup(prose, lo=lo)
    assert new_prose == prose  # 拒绝 = 原样返回
    assert detail and all("refused" in line for line in detail), detail


def test_gate_a_dedup_noop_on_clean_prose():
    prose = _prose(CH28_CLEAN)
    new_prose, detail = gate_a_dedup(prose, lo=0)
    assert new_prose == prose and detail == []
