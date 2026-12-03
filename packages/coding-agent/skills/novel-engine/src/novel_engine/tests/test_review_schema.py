# -*- coding: utf-8 -*-
"""R1/R4 审查项 schema：REVIEW_CHECKS 扩至 10-tuple（rules + narrative_discipline）。

- REVIEW_CHECKS 含 "rules"（Task 2）与 "narrative_discipline"（Task 3）；
  validate_review 的 exact-set 逻辑自动生效：缺 key 的 checks 被拒、全 key 通过。
- 全通过 review 走 candidate+plan 分支，须带 event_evidence + milestone_evidence
  （无里程碑 → 空数组）。本文件给出可复用的完整通过 review fixture。
零 LLM；纯 contracts。
"""
import tempfile
from pathlib import Path

import pytest

from novel_engine.condensed.contracts import REVIEW_CHECKS, validate_review
from novel_engine.condensed.store import Store


SOURCE = Path(__file__).resolve().parents[1]


@pytest.fixture
def tmp_path():
    base = SOURCE / ".test_tmp"
    base.mkdir(exist_ok=True)
    return Path(tempfile.mkdtemp(prefix="review_schema_test_", dir=base))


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


def make_review(plus=(), minus=(), input_hash="input"):
    """checks = exact-set(REVIEW_CHECKS) 减 minus、加 plus（加 key 须全 True 才合法）。"""
    checks = dict.fromkeys(REVIEW_CHECKS, True)
    for key in minus:
        checks.pop(key, None)
    for key in plus:
        checks[key] = True
    return {"input_hash": input_hash, "checks": checks, "issues": []}


def _passing_review(input_hash="input"):
    """All-keys review that also satisfies the candidate+plan event/milestone branches."""
    review = make_review()
    review["event_evidence"] = [
        {"event_id": "E1", "covered": True, "beat_ids": ["B0-1"], "evidence": "核对数字",
         "reason": "实际动作实现核对账目"},
        {"event_id": "E2", "covered": True, "beat_ids": ["B0-2"], "evidence": "核对数字",
         "reason": "实际动作实现核对账目"},
        {"event_id": "E3", "covered": True, "beat_ids": ["B1-3"], "evidence": "核对数字",
         "reason": "实际动作实现核对账目"},
    ]
    review["milestone_evidence"] = []
    return review


def _valid_candidate(tmp_path):
    candidate = draft(1)
    candidate.update(plan=plan(1), context=Store(tmp_path).context(["陆烬"]))
    return candidate


def test_review_missing_rules_key_rejected(tmp_path):
    assert "rules" in REVIEW_CHECKS
    candidate = _valid_candidate(tmp_path)
    with pytest.raises(ValueError, match="all ten contracts"):
        validate_review(make_review(minus=("rules",)), "input", candidate, plan(1))


def test_review_missing_narrative_discipline_key_rejected(tmp_path):
    """R4：REVIEW_CHECKS 10-tuple 含 "narrative_discipline"（叙述者跳未来 / POV 越界内心）。"""
    assert "narrative_discipline" in REVIEW_CHECKS
    candidate = _valid_candidate(tmp_path)
    with pytest.raises(ValueError, match="all ten contracts"):
        validate_review(make_review(minus=("narrative_discipline",)), "input", candidate, plan(1))


def test_review_with_rules_passes_schema(tmp_path):
    candidate = _valid_candidate(tmp_path)
    assert validate_review(_passing_review(), "input", candidate, plan(1)) is True
