# -*- coding: utf-8 -*-
"""R1 规则台账：state_changes kind:"rule" 行 + Store.active_rules(chapter)。

- rule 行以 RULE:<owner> 为 facts 命名空间，commit 前值校验走 RULE: 行，
  普通 state() 读不到 RULE: 行当常规实体事实（防命名空间污染）；
- active_rules(chapter)：按 owner 取已提交章里 effective_from <= chapter 的
  最新一条（后续同 owner rule 覆盖前一条）；生效前不 surface；
- 无 kind 字段（缺省 state）的既有 payload：facts 行为与改造前完全一致（零回归）。
零 LLM；仅 SQLite + contracts。
"""
import tempfile
from pathlib import Path

import pytest

from novel_engine.condensed.contracts import REVIEW_CHECKS, digest
from novel_engine.condensed.store import Store


SOURCE = Path(__file__).resolve().parents[1]


@pytest.fixture
def tmp_path():
    """Workspace-local writable dir: the pytest AppData basetemp is sandbox-blocked."""
    base = SOURCE / ".test_tmp"
    base.mkdir(exist_ok=True)
    return Path(tempfile.mkdtemp(prefix="rule_ledger_test_", dir=base))


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path)
    yield s
    s.close()


def plan(chapter=1, target=4210):
    return {"chapter": chapter, "objective": "发现账目缺页并保留证据", "cast": ["陆烬"],
            "events": [{"id": f"E{i}", "action": "核对账目", "cause": "收支不符", "outcome": "取得线索"} for i in range(1, 4)],
            "ending": "保存账册准备次日询问", "boundaries": ["不能提前确定作案者"], "expanded_han": target}


def draft(chapter=1, target=4210, before=None):
    scenes = []
    for i in range(2):
        scenes.append({"id": f"S{i}", "location": "账房", "time": "当晚", "pov": "陆烬", "cast": ["陆烬"],
                       "start": "账目待核", "end": "保存线索", "emotion": "警惕转为疑惑",
                       "expanded_han": target // 2 + (target % 2 if i else 0),
                       "expansion_guidance": "展开核对过程，不补造作案者", "dialogue_intents": ["独处，无对白"],
                       "text": "陆烬核对账册，发现缺页。他先记录现有数字，再检查装订痕迹，决定暂不声张。" * 9,
                       "beats": [{"id": f"B{i}-{j}", "event_ids": [f"E{j}"], "action": "核对数字",
                                  "cause": "收支不符", "outcome": "发现缺页"} for j in ([1, 2] if i == 0 else [3])]})
    return {"chapter": chapter, "title": "缺页", "story_day": chapter,
            "scenes": scenes, "state_changes": [{"entity": "陆烬", "key": "掌握线索", "before": before,
                                                 "after": f"第{chapter}页缺失", "evidence_beat": "B0-1"}],
            "ending": "保存账册，尚未确定作案者"}


def review(payload):
    return {"input_hash": "input", "checks": dict.fromkeys(REVIEW_CHECKS, True), "issues": [],
            "chapter_hash": digest(payload)}


def commit_plain(store, chapter, before):
    value = draft(chapter, before=before)
    value.update(plan=plan(chapter), context=store.context(["陆烬"]))
    store.commit(value, review(value))
    return value


def commit_rule(store, chapter, before, commitment, exception="喂药", effective_from=None,
                owner="陈老根", key="隔离", entity="陈老根.门闩"):
    """Commit `chapter` whose state_changes additionally carries one rule row."""
    value = draft(chapter, before=before)
    value["state_changes"].append({"entity": entity, "key": key, "kind": "rule", "owner": owner,
                                   "commitment": commitment, "exception": exception,
                                   "effective_from": effective_from if effective_from is not None else chapter,
                                   "before": before_rule_value(store, owner, key),
                                   "after": commitment, "evidence_beat": "B0-1"})
    value.update(plan=plan(chapter), context=store.context(["陆烬"]))
    store.commit(value, review(value))
    return value


def before_rule_value(store, owner, key):
    """The rule-namespace predecessor value a rule row's `before` must carry."""
    value = store.state().get((f"RULE:{owner}", key))
    return value


def test_rule_row_round_trips_and_active_rules(store):
    previous = None
    for chapter in range(1, 5):
        previous = commit_plain(store, chapter, previous)["state_changes"][0]["after"]
    commit_rule(store, 5, previous, "里屋门闩只开向内，喂药时短暂开启", effective_from=5)

    rules_5 = store.active_rules(5)
    assert rules_5 and any(r["owner"] == "陈老根" for r in rules_5)
    rule = next(r for r in rules_5 if r["owner"] == "陈老根")
    assert rule["commitment"] == "里屋门闩只开向内，喂药时短暂开启"
    assert rule["exception"] == "喂药"
    assert rule["effective_from"] == 5
    assert rule["since_chapter"] == 5
    assert not store.active_rules(4)  # 生效前不 surface

    # rule 行只出现在 RULE: 前缀命名空间，不被 state() 当普通 fact 读
    assert ("RULE:陈老根", "隔离") in store.state()
    assert ("陈老根.门闩", "隔离") not in store.state()


def test_state_row_unchanged_default_kind(store):
    """无 kind 字段的既有 payload：facts 行为与改造前完全一致（零回归）。"""
    v1 = commit_plain(store, 1, None)
    v2 = commit_plain(store, 2, v1["state_changes"][0]["after"])
    state = store.state()
    assert state[("陆烬", "掌握线索")] == "第2页缺失"
    assert not any(entity.startswith("RULE:") for entity, _ in state)


def test_rule_superseded_by_later_same_owner(store):
    previous = None
    for chapter in range(1, 5):
        previous = commit_plain(store, chapter, previous)["state_changes"][0]["after"]
    commit_rule(store, 5, previous, "里屋门闩只开向内，喂药时短暂开启", effective_from=5)
    commit_plain(store, 6, "第5页缺失")
    commit_rule(store, 7, "第6页缺失", "里屋门闩改外开，晨起第一道", effective_from=7)

    rule_7 = next(r for r in store.active_rules(7) if r["owner"] == "陈老根")
    assert rule_7["commitment"] == "里屋门闩改外开，晨起第一道"
    assert rule_7["since_chapter"] == 7
    # facts 为当前值表：ch7 的 rule 已替换 ch5 行，owner 只剩一条规则。
    # active_rules(6) 视角：该 rule effective_from=7 > 6 → 6 章时该 owner 无生效规则；
    # ch7 及之后：surface 新规则（旧规则已被替换，不可回溯）。
    assert not any(r["owner"] == "陈老根" for r in store.active_rules(6))
    assert any(r["commitment"] == "里屋门闩改外开，晨起第一道" for r in store.active_rules(7))
    # 前值校验走 RULE: 命名空间：错误 before 被 commit 拒绝
    value = draft(8, before="第7页缺失")
    value["state_changes"].append({"entity": "陈老根.门闩", "key": "隔离", "kind": "rule", "owner": "陈老根",
                                   "commitment": "X", "effective_from": 8, "before": None,
                                   "after": "X", "evidence_beat": "B0-1"})
    value.update(plan=plan(8), context=store.context(["陆烬"]))
    with pytest.raises(ValueError, match="state changed before commit"):
        store.commit(value, review(value))


def test_context_continuity_surfaces_active_rules(store):
    previous = None
    for chapter in range(1, 5):
        previous = commit_plain(store, chapter, previous)["state_changes"][0]["after"]
    commit_rule(store, 5, previous, "里屋门闩只开向内，喂药时短暂开启", effective_from=5)
    context = store.context()  # 下一章（head+1=6）生效规则
    assert any(r["owner"] == "陈老根" for r in context["active_rules"])
    assert store.active_rules(4) == []  # 生效前不 surface
