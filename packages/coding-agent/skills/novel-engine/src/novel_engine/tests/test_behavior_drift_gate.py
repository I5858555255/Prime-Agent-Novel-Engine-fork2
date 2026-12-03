# -*- coding: utf-8 -*-
"""门 B `behavior_drift`（行为反漂移）blocking 检查 TDD。

OQ6 定稿 v2（已三夹具全量实跑验证）：
- 卡内词表 = 该章 场景扩写卡.json 全部场景（包级 union）的 beat action/outcome/cause
  + 场景 location/time/emotion + cast（scenes[].cast 并集）的 CJK bigram 并集；
- 候选窗口 = 闪回标记词 {想起/那日/记得/回忆} 之后至首个 ，/。/！/? 或换行（且 ≤12 字）的从句段；
- 候选词提取 = 从句段去 CJK 外字符后按虚词字符集分段、每段取偶数位 2-gram（无分词器）；
- 排除集 = 卡内 bigram ∪ character_registry 专名 ∪ 卡内 cast bigram ∪ 内联 4 键 225 词停用表。
三夹具（仓库内内嵌，不指向封存根）：
- 阳：ch6:63 闪回"他想起那天在雾里捡到陆烬的情景" → 候选 "情景" 卡外（实测 ch6 卡无 情景）→ blocking；
- 阴 1：ch10 "气色"（卡内 12 处，扩写稿回声 3 处均词表内，无标记词共现）→ 不命中；
- 阴 2：ch11 全句"陈老根松了一口气…但随即想起陶罐里的半碗粟米，眉头紧锁，阴影重新爬上他的脸。"
  （含标记词"想起"；从句段 "陶罐里的半碗粟米" 候选 = {陶罐,粟米} 全卡内，"半碗" 不产生候选）→ 0 命中。
"""
from __future__ import annotations

import re

from novel_engine.condensed.accept_check import (
    GATE_B_COMMON_WORDS,
    GATE_B_FLASHBACK_MARKERS,
    GATE_B_MAX_CLAUSE,
    GATE_B_NOUN_POS,
    GATE_B_STOP_WORDS,
    check_prose,
)

# ---- 卡夹具（仓库内合成，覆盖三夹具所需词表）----

# 三场景卡均无"雾里捡到陆烬" 闪回 beat —— 闪回段自创。真实 ch6 卡词表无 "情景"
#（实测），故候选 "情景" 卡外命中。卡内最小 beats（不含 情景/雾里 闪回内容）。
CH6_CARD = {
    "chapter": 6,
    "scenes": [
        {"id": "S1", "location": "屋内", "time": "深夜", "pov": "陆烬",
         "emotion": "平静", "cast": ["陆烬", "陈老根"],
         "beats": [
             {"id": "S1-B1", "action": "陈老根喂陆烬喝粥", "cause": "陆烬饿",
              "outcome": "陆烬吃饱"},
             {"id": "S1-B2", "action": "陆烬靠陈老根肩头入睡", "cause": "困意袭来",
              "outcome": "陆烬沉睡"},
         ]},
    ],
}

CH10_CARD = {
    "chapter": 10,
    "scenes": [
        {"id": "S1", "location": "村口", "time": "清晨", "pov": "陈老根",
         "emotion": "关切", "cast": ["陈老根", "陆烬"],
         "beats": [
             {"id": "S1-B1", "action": "陈老根查看陆烬气色", "cause": "陆烬昨夜未安",
              "outcome": "气色尚可"},
             {"id": "S1-B2", "action": "陈老根给陆烬把脉", "cause": "气色微差",
              "outcome": "气色回稳"},
         ]},
    ],
}

CH11_CARD = {
    "chapter": 11,
    "scenes": [
        {"id": "S1", "location": "墙角", "time": "深夜", "pov": "陈老根",
         "emotion": "紧绷", "cast": ["陈老根", "陆烬"],
         "beats": [
             {"id": "S1-B1", "action": "陈老根翻动陶罐，倒出半碗粟米", "cause": "存粮将尽",
              "outcome": "仅剩半碗粟米"},
             {"id": "S1-B2", "action": "阴影爬上陈老根的脸", "cause": "存粮危机",
              "outcome": "陈老根眉头紧锁"},
         ]},
    ],
}

_MANIFEST = {"expanded_target_han": 10, "expanded_range": [0, 100000]}

FILLER = "夜风穿过窗缝，吹动门上的木牌。" * 400  # ~4000 字，使 word_count 非 blocking


def _prose(sentences):
    return "\n\n".join(sentences) + "\n\n" + FILLER


def test_gate_b_constants_pinned():
    assert set(GATE_B_FLASHBACK_MARKERS) == {"想起", "那日", "记得", "回忆"}
    assert GATE_B_MAX_CLAUSE == 12
    # 内联 4 键 225 词停用表（HC2：不 import cross_scene_repeat.json 死文件）。
    assert len(GATE_B_STOP_WORDS) == 225
    for w in ("迷雾", "眉头"):
        assert w in GATE_B_STOP_WORDS, f"停用表缺 {w}"
    # v3：候选 = jieba 词级 + 内容名词词性过滤（n*/g，b 类名动兼类已剔除——
    # ch8 redraft 证明 临走时(b) 为误报）；常用词族补 n 类普通词（番话）。
    assert GATE_B_NOUN_POS == ("n", "nz", "ns", "nr", "ni", "ng", "g")
    for w in ("多年", "白日", "雨夜", "雾里", "鲜明", "对比", "番话", "临走时",
              "散发出", "触感", "根部", "布包", "残篇", "笔画", "场景",
              "细节", "双手",
              "群村", "石磨", "灰尘", "经验", "药农", "空虚", "水光", "幽光", "月龄", "衣袖", "力道",
              "碗沿", "模样", "气味",
              "见闻", "那串", "睡梦中",
              "猎人", "音调", "母亲", "潮水",
              "异状"):
        assert w in GATE_B_COMMON_WORDS, f"常用词族缺 {w}"

def test_gate_b_positive_ch6_flashback_fires():
    prose = _prose([
        "陈老根将碗递到陆烬唇边，勺子碰着碗壁，发出轻微的叮当声。",
        "看着他吃东西的样子，陈老根的目光变得柔和起来。他想起那天在雾里捡到陆烬的情景。"
        "那时的陆烬，浑身湿透，脸色青紫，像是一块被丢弃的石头。",
    ])
    report = check_prose(prose, CH6_CARD, _MANIFEST)
    gate = [b for b in report["blocking"] if b["check"] == "behavior_drift"]
    assert len(gate) == 1, f"门 B 应恰好 1 条 blocking：{gate}"
    assert "'情景'" in gate[0]["detail"]
    assert gate[0]["waivable"] is False


def test_gate_b_negative_ch10_qise_in_card():
    prose = _prose([
        "清晨，陈老根端详陆烬的气色，气色较昨夜好上许多，气色回稳，他略放下悬着的心。",
    ])
    report = check_prose(prose, CH10_CARD, _MANIFEST)
    # ch10 三处"气色"均为卡内词（无标记词共现）→ 不得命中。
    assert not any(b["check"] == "behavior_drift" for b in report["blocking"])


def test_gate_b_negative_ch11_card_internal_recall():
    prose = _prose([
        "陈老根松了一口气，肩头的僵硬稍微缓解，但随即想起陶罐里的半碗粟米，眉头紧锁，"
        "阴影重新爬上他的脸。",
    ])
    report = check_prose(prose, CH11_CARD, _MANIFEST)
    # 含标记词"想起"，但从句段候选 {陶罐,粟米} 全卡内 → 不得命中。
    assert not any(b["check"] == "behavior_drift" for b in report["blocking"])


def test_gate_b_out_of_card_new_prop_fires():
    # "玉佩" 为卡外新道具（ch11 卡无 玉佩；registry/停用表亦无，实测）。
    # 标记句后紧邻逗号 → 从句段 "得到玉佩"，候选 {玉佩}（得 落奇数位不产生 2-gram）。
    prose = _prose([
        "他想起得到玉佩。",
    ])
    report = check_prose(prose, CH11_CARD, _MANIFEST)
    gate = [b for b in report["blocking"] if b["check"] == "behavior_drift"]
    assert gate, "卡外新道具 '玉佩' 应被门 B 拦下"
    assert "'玉佩'" in gate[0]["detail"]


def test_gate_b_v3_false_positives_cleared():
    """v3 回归（commit-1 误报根因）：闪回句里的普通功能词 + 偶对齐 2-gram
    跨词切分噪声不得命中门 B（ch5/6/7 四章因此 un-digested 触发 driver 中止）。
    命中词全集 = 白日/两位/旁边/多年/场雨/雨夜/栽进(→益冰噪声)/棵树 ——
    无一为卡外自创关键行为。"""
    prose = _prose([
        "他想起白日集市上那两位妇人的眼神，那种混合着好奇与恐惧的目光。",
        "他记得这棵树的旁边，曾有一块石头，那是猎户们歇脚的地方。",
        "他想起多年前那场雨，雨水无声地渗进泥土。",
        "他想起那只栽进雾里的灰隼，翅膀折了，再没能飞起来。",
    ])
    report = check_prose(prose, CH11_CARD, _MANIFEST)
    gate = [b for b in report["blocking"] if b["check"] == "behavior_drift"]
    fired = [w for line in "\n".join(b["detail"] for b in gate).splitlines()
             for w in re.findall(r"'([^']+)' @", line)]
    for w in ("白日", "两位", "旁边", "多年", "场雨", "雨夜", "益冰", "鲜明", "棵", "树"):
        assert w not in fired, f"门 B v3 误报未清零：'{w}' 仍命中（{fired}）"
