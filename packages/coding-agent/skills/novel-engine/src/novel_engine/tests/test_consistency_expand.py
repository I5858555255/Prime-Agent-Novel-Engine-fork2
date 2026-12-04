"""T2: 一致性定向重扩回路（R6）TDD (red first)。

设计 §R6 / 计划 T2：expand_run 在 SAT 回路旁挂同构回路——
judge 一致性 < CONSISTENCY_FLOOR → CON_REPAIR 定向重扩（模板引用 5 判据 +
timeline_digest/canon_anchors 证据 + judge rationale 断裂位置）→ re-judge；
≤ CONSISTENCY_RETRY_CAP(2) 轮；仍 < floor → 记 escalation 放行（不静默，
该章走 verified 但计入一致性验收统计，summary 带 consistency_escalation）。

零回归：legacy verdict（无「一致性」键）→ 0 轮、无 escalation、LLM 调用数
与 T1 前一致。

Synthetic fixtures + stubbed transports only — no real LLM.
"""
import json

import novel_engine.condensed.expand_run as _expand_run_mod
from novel_engine.condensed.satisfaction import (
    CONSISTENCY_FLOOR,
    CONSISTENCY_RETRY_CAP,
)


def _in_range_body():
    """Deterministic in-range CJK expansion (~4210 han, no blocking)."""
    from novel_engine.tests.test_quality_layer import _make_accept_pkg  # noqa: F401
    neutral = "陆烬核对账册数字，逐项清点收支。他检查装订痕迹，发现缺页。他暂不声张，保存线索。夜色渐深，烛火摇曳。"
    per_block = len([c for c in neutral if '\u4e00' <= c <= '\u9fff'])
    mult = max(1, round(4210 / per_block)) if per_block else 120
    body = neutral * mult
    while len([c for c in body if '\u4e00' <= c <= '\u9fff']) < 4000:
        body += "夜色渐深，烛火摇曳。"
    while len([c for c in body if '\u4e00' <= c <= '\u9fff']) > 5000:
        body = body[:-1]
    return body


def _mk_store(tmp_path, name):
    from novel_engine.condensed.store import Store
    from novel_engine.tests.test_quality_layer import _committed
    store = Store(tmp_path / name)
    _committed(store, 1)
    return store


def _run(tmp_path, monkeypatch, fake_judge, extra_llm_bodies=None, spec=None):
    """expand_until_range with a stubbed LLM + judge. `fake_judge` is a
    callable(state)->verdict driven by the test; LLM repair calls return the
    in-range body each time (no collapse). Returns summary."""
    from novel_engine.tests.test_quality_layer import _expand_pkg
    pkg, card, manifest, _ = _expand_pkg(tmp_path, chapter=1)
    store = _mk_store(tmp_path, "store_con")
    body = _in_range_body()

    llm_calls = {"n": 0}

    def _fake_llm(base_url, api_key, model, messages, max_tokens, temperature,
                  reasoning_effort=None):
        llm_calls["n"] += 1
        # A CON_REPAIR round's prose must differ from the first body so a
        # re-judge against the new draft is observable.
        user = messages[-1]["content"]
        if "【需一致性定向重扩的正文】" in user:
            patched = body + "\n\n陈老根把昨夜兽群绕行的规律记在木牌背面，吹熄了火塘。"
            return patched, {"total_tokens": 500, "usage_estimated": False}
        return body, {"total_tokens": 1000, "usage_estimated": False}

    monkeypatch.setattr(_expand_run_mod, "judge_prose", fake_judge)
    monkeypatch.setattr(_expand_run_mod, "_llm", _fake_llm)
    monkeypatch.setattr(_expand_run_mod, "load_provider_full",
                        lambda phase: ("https://example.local", "K", "stub-judge", {}))
    summary = _expand_run_mod.expand_until_range(pkg, base_url="u", api_key="k", model="m",
                                                  max_rounds=1, spec=spec, store=store)
    store.close()
    return summary, llm_calls


def _verdict_factory(consistency):
    """A judge whose every answer carries 一致性 = consistency."""
    def fake_judge(prose, spec, provider, trace_id, knob_set_hash_arg=None, post=None):
        v = {"爽点": 4, "钩子": 4, "压抑": 3, "一致性": consistency,
             "rationale": "时间线第3章story_day倒错至第1章。",
             "judge_model": "stub-judge", "prompt_ver": "v1",
             "knob_set_hash": knob_set_hash_arg or "ksh", "verdict_error": None}
        if consistency < CONSISTENCY_FLOOR:
            v["consistency_note"] = {"dim": "一致性", "score": consistency,
                                     "floor": CONSISTENCY_FLOOR}
        return v
    return fake_judge


SPEC = {"爽点": 4, "钩子": 4, "压抑": 3}


# ---------------------------------------------------------------------------
# 高一致性样本 → 0 轮重扩（零回归：judge 只判 1 次，无 escalation）
# ---------------------------------------------------------------------------

def test_high_consistency_zero_repair(tmp_path, monkeypatch):
    judge_calls = {"n": 0}
    fake = _verdict_factory(4)

    def counting(prose, spec, provider, trace_id, knob_set_hash_arg=None, post=None):
        judge_calls["n"] += 1
        return fake(prose, spec, provider, trace_id, knob_set_hash_arg, post)

    summary, llm_calls = _run(tmp_path, monkeypatch, counting, spec=SPEC)
    # one critic call on the final check, no re-judge -> no repair LLM call
    # beyond the single initial expansion.
    assert judge_calls["n"] == 1
    assert llm_calls["n"] == 1
    assert summary.get("consistency_retries", 0) == 0
    assert "consistency_escalation" not in summary
    assert summary["pass"] is True


# ---------------------------------------------------------------------------
# 低一致性样本 → ≥1 轮 CON_REPAIR 且修复后达标
# ---------------------------------------------------------------------------

def test_low_consistency_triggers_one_repair(tmp_path, monkeypatch):
    answers = iter([1, 5])

    def fake_judge(prose, spec, provider, trace_id, knob_set_hash_arg=None, post=None):
        return _verdict_factory(next(answers))(prose, spec, provider, trace_id,
                                                knob_set_hash_arg, post)

    summary, llm_calls = _run(tmp_path, monkeypatch, fake_judge, spec=SPEC)
    # one CON_REPAIR round fired -> exactly one repair LLM call (initial + 1)
    assert llm_calls["n"] == 2
    assert summary.get("consistency_retries", 0) == 1
    assert "consistency_escalation" not in summary
    assert summary["pass"] is True


# ---------------------------------------------------------------------------
# 2 轮仍 < floor → escalation 放行（不静默；计入一致性验收统计）
# ---------------------------------------------------------------------------

def test_two_rounds_still_low_escalates(tmp_path, monkeypatch):
    judge_calls = {"n": 0}

    def fake_judge(prose, spec, provider, trace_id, knob_set_hash_arg=None, post=None):
        judge_calls["n"] += 1
        return _verdict_factory(1)(prose, spec, provider, trace_id,
                                   knob_set_hash_arg, post)

    summary, llm_calls = _run(tmp_path, monkeypatch, fake_judge, spec=SPEC)
    assert summary.get("consistency_retries", 0) == CONSISTENCY_RETRY_CAP == 2
    esc = summary.get("consistency_escalation")
    assert esc is not None, "2 轮仍 < floor 必须记 escalation（不静默放行）"
    assert esc["dim"] == "一致性"
    assert esc["score"] == 1
    assert esc["floor"] == CONSISTENCY_FLOOR
    # the escalation is a PASS-THROUGH: the chapter still verifies.
    assert summary["pass"] is True
    # the escalation leaf must record (not silent).
    assert summary.get("verdict_recorded") is True


# ---------------------------------------------------------------------------
# legacy verdict（无「一致性」键）→ 0 轮、无 escalation（零回归）
# ---------------------------------------------------------------------------

def test_legacy_verdict_zero_regression(tmp_path, monkeypatch):
    def fake_judge(prose, spec, provider, trace_id, knob_set_hash_arg=None, post=None):
        return {"爽点": 4, "钩子": 4, "压抑": 3,
                "rationale": "legacy", "judge_model": "stub-judge",
                "prompt_ver": "v1", "knob_set_hash": knob_set_hash_arg or "ksh",
                "verdict_error": None}

    summary, llm_calls = _run(tmp_path, monkeypatch, fake_judge, spec=SPEC)
    assert llm_calls["n"] == 1
    assert summary.get("consistency_retries", 0) == 0
    assert "consistency_escalation" not in summary
    assert summary["pass"] is True


# ---------------------------------------------------------------------------
# CON_REPAIR 提示词含 5 判据 + 断裂证据（judge rationale surface）
# ---------------------------------------------------------------------------

def test_con_repair_prompt_carries_criteria_and_evidence(tmp_path, monkeypatch):
    seen = []

    def fake_llm(base_url, api_key, model, messages, max_tokens, temperature,
                 reasoning_effort=None):
        seen.append(messages[-1]["content"])
        body = _in_range_body()
        return body + "\n\n陈老根把兽群规律记下。", {"total_tokens": 500}

    judge_n = {"n": 0}
    def fake_judge(prose, spec, provider, trace_id, knob_set_hash_arg=None, post=None):
        # judge call 1 (final check): low consistency → CON_REPAIR fires;
        # judge call 2 (re-judge): high → loop stops.
        judge_n["n"] += 1
        return _verdict_factory(1 if judge_n["n"] == 1 else 5)(
            prose, spec, provider, trace_id, knob_set_hash_arg, post)

    from novel_engine.tests.test_quality_layer import _expand_pkg
    pkg, card, manifest, _ = _expand_pkg(tmp_path, chapter=1)
    store = _mk_store(tmp_path, "store_con2")
    monkeypatch.setattr(_expand_run_mod, "judge_prose", fake_judge)
    monkeypatch.setattr(_expand_run_mod, "_llm", fake_llm)
    monkeypatch.setattr(_expand_run_mod, "load_provider_full",
                        lambda phase: ("https://example.local", "K", "stub-judge", {}))
    _expand_run_mod.expand_until_range(pkg, base_url="u", api_key="k", model="m",
                                       max_rounds=1, spec=SPEC, store=store)
    store.close()
    repair_prompts = [p for p in seen if "【需一致性定向重扩的正文】" in p]
    assert repair_prompts, "一致性 < floor 必须触发 CON_REPAIR 提示词"
    rp = repair_prompts[0]
    for crit in ("时间线推进连续", "动作空间连贯", "事件不重演",
                 "重大事件有后续后果", "诊断与规则递进"):
        assert crit in rp, f"CON_REPAIR 提示词缺判据 {crit}"
    # the judge's break-point evidence is surfaced into the repair prompt.
    assert "时间线第3章story_day倒错" in rp


def test_con_repair_prompt_references_injected_materials(tmp_path, monkeypatch):
    """CON_REPAIR 定向重扩须引用 timeline_digest / canon_anchors 证据段
    （T3 注入的 3 段；数据缺失时降级为空，不崩溃）。"""
    from novel_engine.tests.test_quality_layer import _expand_pkg
    pkg, card, manifest, _ = _expand_pkg(tmp_path, chapter=1)
    # T3 material injection is OPTIONAL for the loop: a package without the
    # injection sections must still run the CON_REPAIR path without crash.
    seen = []

    def fake_llm(base_url, api_key, model, messages, max_tokens, temperature,
                 reasoning_effort=None):
        seen.append(messages[-1]["content"])
        return _in_range_body() + "\n\n陈老根把兽群规律记下。", {"total_tokens": 500}

    judge_n = {"n": 0}
    def fake_judge(prose, spec, provider, trace_id, knob_set_hash_arg=None, post=None):
        # judge call 1 (final check): low consistency → CON_REPAIR fires;
        # judge call 2 (re-judge): high → loop stops.
        judge_n["n"] += 1
        return _verdict_factory(1 if judge_n["n"] == 1 else 5)(
            prose, spec, provider, trace_id, knob_set_hash_arg, post)

    store = _mk_store(tmp_path, "store_con3")
    monkeypatch.setattr(_expand_run_mod, "judge_prose", fake_judge)
    monkeypatch.setattr(_expand_run_mod, "_llm", fake_llm)
    monkeypatch.setattr(_expand_run_mod, "load_provider_full",
                        lambda phase: ("https://example.local", "K", "stub-judge", {}))
    summary = _expand_run_mod.expand_until_range(pkg, base_url="u", api_key="k", model="m",
                                                  max_rounds=1, spec=SPEC, store=store)
    store.close()
    rp = [p for p in seen if "【需一致性定向重扩的正文】" in p]
    assert rp, "CON_REPAIR must fire on low consistency even without T3 materials"
    # the materials section degrades to empty gracefully (no KeyError, no crash).
    assert "【跨章时间线摘要】" in rp[0] or "（无时间线摘要数据）" in rp[0]
