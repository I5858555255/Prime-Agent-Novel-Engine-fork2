# -*- coding: utf-8 -*-
"""T5 语料词表（R10 了结门 B 第 9 轮长尾）：测试钉词表成员。

取证（v3 50 章扩写稿重扫 + expand_report 历史命中词取证）：
- MODERN_DRIFT_TERMS 必须覆盖设计 §R10 明列 4 族（v3 语料实测存在）：
  生理性(34)/肌肉记忆(4)/气味分子(1)/认知(57)；
- GATE_B_COMMON_WORDS 并入 v3 历史 gate-B 命中词差集 28 个
  （33 历史词 − 阳性夹具 情景 − 已列表 灰尘/石磨/群村/那串）；
- 验收：陶罐/粟米/气色 0 入表；阳性夹具 情景/玉佩/古玉/拳脚 不入 GATE_B
  （必须保持卡外命中，test_behavior_drift_gate 的阳性夹具依赖）。

零 LLM。语料源 D:\\AI\\novel-condensed-3800-v3（只读对照）。
"""
from __future__ import annotations

from novel_engine.condensed.accept_check import (
    GATE_B_COMMON_WORDS,
    GATE_B_STOP_WORDS,
    MODERN_DRIFT_TERMS,
)

# 设计 §R10 必须覆盖的 4 族（brief §2 权威：T8 门禁 modern_drift 0 命中含此 4 族）。
REQUIRED_MODERN_FAMILY = ["生理性", "肌肉记忆", "气味分子", "认知"]

# v3 历史 gate-B 命中词差集（miner 取证 28 词；情景=阳性夹具，4 词已列表）。
NEW_GATE_B_WORDS = [
    "中那", "味道", "婆婆", "孩子", "安静", "废人", "异象", "强力",
    "情形", "断言", "新柴", "方才", "旧事", "村头", "枯树", "汉子",
    "淡青色", "猎户", "老两口", "腥味", "襁褓", "议论", "试图用",
    "质感", "长老", "阴冷", "青色", "黑石",
]

# T7 扩写门 B 再熔断开挖（2026-12-05，简报 §4"重挖一次"）：v4 全 50 章扩写稿
# gate-B 命中且 T5 词表未覆盖的普通候选词（取证 D:/AI/gate_b_remine_v4.json）。
REMINED_V4_GATE_B_WORDS = [
    "蓝光", "婴儿", "影子", "集市", "对方", "家仆", "睡姿", "背影",
    "传说", "叶子", "塞进", "失态",
    # 第 2 轮重挖（取证 D:/AI/gate_b_remine_v4_round2.json）
    "内生", "力度", "喉结", "大地", "扎根", "断句", "机械", "村民",
    "残页", "痕迹", "米汤", "膝盖", "院子", "黑亮",
    # 第 3 轮重挖（用户裁决 A，超出 §4 ≤2 轮预算；取证 D:/AI/gate_b_remine_v4_round3.json）
    "木牌", "线条", "空洞", "焦距",
    # 第 3 轮收口 +1（ch49 重扩仍发「灵魂」；取证 round3_close）
    "灵魂",
]

MUST_NOT_BE_COMMON = {"陶罐", "粟米", "气色"}
POSITIVE_FIXTURES = {"情景", "玉佩", "古玉", "拳脚"}


def test_modern_drift_terms_cover_required_family():
    """T8 门禁依赖：MODERN_DRIFT_TERMS 必须覆盖 生理性/肌肉记忆/气味分子/认知 4 族。"""
    for w in REQUIRED_MODERN_FAMILY:
        assert w in MODERN_DRIFT_TERMS, f"语体词表缺 R10 必须覆盖词 {w}"


def test_gate_b_common_words_carry_v3_corpus_diff():
    """v3 历史命中词差集 28 词全部入 GATE_B_COMMON_WORDS（语料差集法）。"""
    for w in NEW_GATE_B_WORDS:
        assert w in GATE_B_COMMON_WORDS, f"门 B 常用词族缺 v3 语料差集词 {w}"


def test_must_not_table_words_absent():
    """陶罐/粟米/气色 0 入表：陶罐=卡内词（卡内词集排除层消化），粟米/气色 语料 0 出现。"""
    for w in MUST_NOT_BE_COMMON:
        assert w not in GATE_B_COMMON_WORDS, f"禁入表词 {w} 误入 GATE_B_COMMON_WORDS"
        assert w not in GATE_B_STOP_WORDS, f"禁入表词 {w} 误入 GATE_B_STOP_WORDS"


def test_positive_fixtures_stay_out_of_common_words():
    """阳性夹具 情景/玉佩/古玉/拳脚 不入 GATE_B 词族——test_behavior_drift_gate
    的卡外命中阳性依赖这些词保持门 B 候选。"""
    union = set(GATE_B_COMMON_WORDS) | set(GATE_B_STOP_WORDS)
    for w in POSITIVE_FIXTURES:
        assert w not in union, f"阳性夹具词 {w} 误入门 B 词族（会破坏阳性命中）"


def test_modern_family_words_not_in_gate_b():
    """语体词表与门 B 词族职责分离：4 族词不入 GATE_B（门 B 只检测闪回从句
    卡外新名词；语体漂移走全文 modern_drift 门）。"""
    for w in REQUIRED_MODERN_FAMILY:
        assert w not in GATE_B_COMMON_WORDS
        assert w not in GATE_B_STOP_WORDS


def test_gate_b_common_words_carry_v4_remine_diff():
    """T7 扩写门 B 再熔断（简报 §4"门 B 再熔断=T5 语料差集未覆盖，重挖一次"）：
    v4 全 50 章扩写稿 gate-B 命中且 T5 词表未覆盖的 12 词全部入表。"""
    for w in REMINED_V4_GATE_B_WORDS:
        assert w in GATE_B_COMMON_WORDS, f"门 B 常用词族缺 v4 重挖词 {w}"
    # 重挖词不得误伤阳性夹具（情景/玉佩/古玉/拳脚 须保持门 B 候选）。
    union = set(GATE_B_COMMON_WORDS) | set(GATE_B_STOP_WORDS)
    assert not (set(REMINED_V4_GATE_B_WORDS) & POSITIVE_FIXTURES)
