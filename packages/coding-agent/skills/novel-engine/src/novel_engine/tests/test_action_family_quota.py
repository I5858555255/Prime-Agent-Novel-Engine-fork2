# -*- coding: utf-8 -*-
"""OQ1 动作族配额（`action_family_quota.json` 两键数据源）+ 对话下限 TDD。

- validate_plan 族配额子检查：族词表关键词在批内事件 action/outcome 命中求和，
  每族 10 章批内 > per_10_chapter_max(=3) → error。
- validate_chapter 对话下限：Σ dialogue_intents ≥2/章（OQ2；"≥1 条承担塑造/推动"
  语义不可确定性判定，不做校验）。
- 防孤儿：config 文件必须被 validate_plan（families 键）与审计 --merge
  （escalation_markers 键）实际消费。
提交 1 时中纲尚未重生成 → 合成 plan 夹具，不对现有 ch21–50 活文件跑断言。
"""
from __future__ import annotations

import json
from pathlib import Path

from novel_engine.condensed.contracts import ProductionConfig, validate_plan, validate_chapter

_SRC = Path(__file__).resolve().parents[1]
QUOTA_PATH = _SRC / "config" / "action_family_quota.json"


def _minimal_chapter(c: int, cfg: ProductionConfig, events=None) -> dict:
    evs = events or [
        {"id": f"CH{c}-E{i}", "action": f"陈老根照料陆烬{i}", "cause": f"缘由{i}",
         "outcome": f"结果{i}"}
        for i in range(1, 4)
    ]
    return {"chapter": c, "objective": f"第{c}章任务", "cast": ["陆烬", "陈老根"],
            "events": evs, "ending": "结束状态", "boundaries": ["不得提前揭露机制"],
            "milestone_ids": [], "expanded_han": cfg.chapter_budget(c)}


def _plan(n_ch=10, start=2, events_for=None) -> tuple[dict, ProductionConfig]:
    cfg = ProductionConfig()
    entries = [_minimal_chapter(c, cfg, events_for(c) if events_for else None)
               for c in range(start, start + n_ch)]
    return {"chapters": entries}, cfg


def test_family_quota_exceed_reports_error():
    """族词命中 4 次（> 上限 3）→ 报 error（进既有 repair 轮次）。"""
    def evs(c):
        base = [
            {"id": f"CH{c}-E{i}", "action": f"陈老根照料陆烬的{['起居','药汤','柴火'][i-1]}（第{c}章）",
             "cause": f"缘由{i}（第{c}章）", "outcome": f"结果{i}（第{c}章）"}
            for i in range(1, 4)
        ]
        # 4 章各 1 次 姜水 = 批内 4 次 > 上限 3；族词文本逐章不同（只计命中次数，
        # 与重复事件检查解耦）。
        if c in (2, 3, 4, 5):
            base[0]["action"] = f"陈老根取姜水给陆烬擦身（第{c}章）"
        return base
    plan, cfg = _plan(10, events_for=evs)
    errors = validate_plan(plan, 2, 11, cfg)
    assert any("姜水" in e for e in errors), f"族配额超限未报错：{errors}"


def test_family_quota_within_cap_passes():
    """族词命中 3 次（= 上限）→ 族配额门放行（无 OQ1 动作族 error）。
    只断言族配额门本身；合成 plan 可能触发既有的"三章重复事件"等正交检查，
    不在此测试范围内（本测试目标是 OQ1 配额门，非全 plan 零 error）。"""
    def evs(c):
        base = [
            {"id": f"CH{c}-E{i}", "action": f"陈老根照料陆烬{i}", "cause": f"缘由{i}",
             "outcome": f"结果{i}"}
            for i in range(1, 4)
        ]
        # 3 章各 1 次 姜水 = 批内 3 次 = 上限（族配额门不报错）
        if c in (2, 3, 4):
            base[0]["action"] = "陈老根取姜水给陆烬擦身"
        return base
    plan, cfg = _plan(10, events_for=evs)
    errors = validate_plan(plan, 2, 11, cfg)
    assert not any("动作族" in e for e in errors), f"族配额=上限被误判：{errors}"


def test_orphan_prevention_default_consumes_file():
    """不注入 family_quota 时，validate_plan 默认消费仓库 config 文件（防孤儿）。"""
    def evs(c):
        base = [
            {"id": f"CH{c}-E{i}", "action": f"陈老根照料陆烬{i}", "cause": f"缘由{i}",
             "outcome": f"结果{i}"}
            for i in range(1, 4)
        ]
        if c in (2, 3, 4, 5):
            base[0]["outcome"] = "火塘守夜"  # 火塘 族 4 次 > 3
        return base
    plan, cfg = _plan(10, events_for=evs)
    errors = validate_plan(plan, 2, 11, cfg)  # 默认 family_quota=None → 读文件
    assert any("火塘" in e for e in errors), f"默认文件消费未生效：{errors}"


def test_orphan_prevention_config_shape():
    """config 文件两键布局（families + escalation_markers）+ OQ1/OQ5 定稿值。
    P3 12-12 段落重标定（P1 例外 C）：移除『抓握』族（P3 ch51-100 全档位 0，
    抓握=P1 档位 0 婴儿形态锚点词，天然高频分散，非 OQ1 单调门本意；ch71/75
    两停实证门误伤，详见 config _comment）。families 现 3 族，per_10_chapter_max 维持 3。"""
    data = json.loads(QUOTA_PATH.read_text(encoding="utf-8"))
    assert set(data["families"]) == {"姜水擦身", "火塘守夜", "木牌"}
    assert data["per_10_chapter_max"] == 3
    markers = data["escalation_markers"]
    # OQ5：L1 11 词 / L2 11 词 / L3 10 词 = 32 词，全 2 字词。
    assert len(markers["L1"]) + len(markers["L2"]) + len(markers["L3"]) == 32
    assert all(len(w) == 2 for words in markers.values() for w in words)


def test_orphan_prevention_escalation_markers_consumed_by_audit():
    """escalation_markers 键消费者 = 审计 --merge 模式（OQ5 升级窗口重导同源数据）。"""
    from novel_engine.scripts.audit_mid_outline import load_escalation_markers
    markers = load_escalation_markers()
    total = sum(len(v) for v in markers.values())
    assert total == 32, f"审计消费 escalation_markers = {total} 词（OQ5 定稿 32）"


def test_validate_chapter_dialogue_floor():
    """OQ2 对话下限：Σ dialogue_intents ≥2/章，不足 → error。"""
    plan, cfg = _plan(1, start=1)
    chapter = {
        "chapter": 1, "title": "测试章", "story_day": 1,
        "scenes": [
            {"id": "S1", "location": "雾隐村", "time": "夜晚", "pov": "陆烬",
             "cast": ["陆烬"], "start": "起始",
             "beats": [{"id": "S1-B1", "event_ids": ["CH1-E1"],
                        "action": "动作", "cause": "因果", "outcome": "结果"}],
             "dialogue_intents": [], "emotion": "平静", "end": "结束",
             "expanded_han": 2105, "expansion_weight": 1,
             "expansion_guidance": "按场景扩写", "text": "场景文本"},
            {"id": "S2", "location": "屋内", "time": "深夜", "pov": "陈老根",
             "cast": ["陈老根"], "start": "起始",
             "beats": [{"id": "S2-B1", "event_ids": ["CH1-E2", "CH1-E3"],
                        "action": "动作", "cause": "因果", "outcome": "结果"}],
             "dialogue_intents": ["陈老根向陆烬说明水源"], "emotion": "平静",
             "end": "结束", "expanded_han": 2106, "expansion_weight": 1,
             "expansion_guidance": "按场景扩写", "text": "场景文本"},
        ],
        "state_changes": [], "ending": "结束",
    }
    errors = validate_chapter(chapter, plan["chapters"][0], {}, 0)
    assert any("对白下限" in e for e in errors), f"对话下限未报错：{errors}"
    # 补到 Σ=2 → 对白下限不再报错。
    chapter["scenes"][0]["dialogue_intents"] = ["陆烬对陈老根发出声音"]
    errors = validate_chapter(chapter, plan["chapters"][0], {}, 0)
    assert not any("对白下限" in e for e in errors), f"Σ=2 仍误报：{errors}"
