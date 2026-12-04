"""T1: judge 第 4 维「一致性」TDD (red first)。

设计 §R6 / 计划 T1：
- JUDGE_PROMPT 三维→四维，新维「一致性」（0-5 int；rubric 明列 5 判据：
  时间线推进连续 / 动作空间连贯 / 事件不重演 / 重大事件有后续后果 /
  诊断与规则递进；5=全过，0=任一重大断裂）。
- _parse_bounded / judge_prose 同改：verdict 含「一致性」0-5 int；
  一致性 < satisfaction.CONSISTENCY_FLOOR(3) 时 verdict 带 soft
  consistency_note（非阻断）。
- knob 面不变：judge spec JSON / knob_set_hash 仍只序列化 3 维 knob set
  （一致性是评审判定面，不是旋钮）。
- satisfaction 新增 CONSISTENCY_FLOOR=3 / CONSISTENCY_RETRY_CAP=2
  （既有 4 冻结值不动；test_control_isolation 按值冻结 4 个既有常量，新增允许）。

Synthetic fixtures + stubbed transport only — no real LLM.
"""
import json

from novel_engine.condensed.accept_check import check_prose
from novel_engine.condensed.quality_judge import JUDGE_PROMPT, judge_prose
from novel_engine.condensed.satisfaction import (
    CONSISTENCY_FLOOR,
    CONSISTENCY_RETRY_CAP,
)


def _judge_content_4d(consistency=5, rationale="四维均达标。") -> str:
    return json.dumps({"爽点": 3, "钩子": 3, "压抑": 2, "一致性": consistency,
                       "rationale": rationale}, ensure_ascii=False)


class _RecordingPost:
    """Scripted transport: each entry of `responses` is one scripted answer
    ('ok' -> valid 4-dim JSON, 'badjson', 'timeout'); records prompts/calls."""
    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = 0
        self.prompts = []

    def __call__(self, provider, prompt):
        self.prompts.append(prompt)
        kind = self._responses[self.calls] if self.calls < len(self._responses) else "timeout"
        self.calls += 1
        import httpx
        if kind == "timeout":
            raise httpx.TimeoutException("recorded timeout")
        if kind == "badjson":
            return "{not json"
        return _judge_content_4d()


class _LowCon:
    """Transport that answers with 一致性 = 1 (below floor)."""
    def __init__(self):
        self.calls = 0
        self.prompts = []

    def __call__(self, provider, prompt):
        self.calls += 1
        self.prompts.append(prompt)
        return _judge_content_4d(consistency=1)


class _AtFloor:
    """Transport that answers with 一致性 == CONSISTENCY_FLOOR."""
    def __init__(self):
        self.calls = 0
        self.prompts = []

    def __call__(self, provider, prompt):
        self.calls += 1
        self.prompts.append(prompt)
        return _judge_content_4d(consistency=CONSISTENCY_FLOOR)


def _spec_json(prompt: str) -> str:
    """The knob-set JSON line of the judge prompt (the line after 'spec（…）：')."""
    lines = prompt.splitlines()
    for i, l in enumerate(lines):
        if l.startswith("spec（"):
            return lines[i + 1]
    raise AssertionError("judge prompt carries no spec line")


# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

def test_consistency_constants():
    assert CONSISTENCY_FLOOR == 3
    assert CONSISTENCY_RETRY_CAP == 2


# ---------------------------------------------------------------------------
# JUDGE_PROMPT rubric
# ---------------------------------------------------------------------------

def test_judge_prompt_carries_consistency_rubric():
    assert "一致性" in JUDGE_PROMPT
    for criterion in ("时间线推进连续", "动作空间连贯", "事件不重演",
                      "重大事件有后续后果", "诊断与规则递进"):
        assert criterion in JUDGE_PROMPT, f"rubric 缺判据 {criterion}"


# ---------------------------------------------------------------------------
# judge_prose verdict 面
# ---------------------------------------------------------------------------

def test_judge_verdict_carries_consistency_dim():
    spec = {"爽点": 4, "钩子": 4, "压抑": 3}
    provider = ("https://example.local", "TEST_KEY", "stub-judge-model", {})
    post = _RecordingPost(["ok"])
    v = judge_prose("正文…", spec, provider, "trace-1", knob_set_hash_arg="ksh", post=post)
    assert "一致性" in v
    assert isinstance(v["一致性"], int) and 0 <= v["一致性"] <= 5
    # high consistency -> no soft note
    assert v.get("consistency_note") is None
    # the judge spec JSON keeps the 3-dim knob set — 一致性 is a judge face,
    # NOT a knob (spec serialization unchanged).
    sl = _spec_json(post.prompts[0])
    assert '"一致性"' not in sl and '"爽点"' in sl


def test_low_consistency_carries_soft_note():
    spec = {"爽点": 4, "钩子": 4, "压抑": 3}
    provider = ("https://example.local", "TEST_KEY", "m", {})
    v = judge_prose("正文…", spec, provider, "t", knob_set_hash_arg="k", post=_LowCon())
    assert v["一致性"] == 1
    assert v["verdict_error"] is None
    note = v.get("consistency_note")
    assert note is not None and isinstance(note, dict)
    assert note["dim"] == "一致性"
    assert note["score"] == 1
    assert note["floor"] == CONSISTENCY_FLOOR


def test_consistency_at_floor_no_note():
    provider = ("https://example.local", "TEST_KEY", "m", {})
    spec = {"爽点": 4, "钩子": 4, "压抑": 3}
    v = judge_prose("正文…", spec, provider, "t", knob_set_hash_arg="k", post=_AtFloor())
    assert v["一致性"] == CONSISTENCY_FLOOR
    assert v.get("consistency_note") is None


# ---------------------------------------------------------------------------
# 一致性 < floor 进 check_prose 的 soft quality_notes（非阻断）
# ---------------------------------------------------------------------------

def _make_min_pkg(base, chapter=1):
    from novel_engine.tests.test_quality_layer import _make_accept_pkg
    return _make_accept_pkg(base, chapter=chapter)


def test_consistency_below_floor_soft_quality_note(tmp_path):
    pkg, card, manifest, prose_path = _make_min_pkg(tmp_path, chapter=1)
    prose = prose_path.read_text(encoding="utf-8")
    spec = {"爽点": 4, "钩子": 4, "压抑": 3}
    verdict = {"爽点": 3, "钩子": 4, "压抑": 3, "一致性": 1,
               "consistency_note": {"dim": "一致性", "score": 1, "floor": CONSISTENCY_FLOOR},
               "rationale": "时间线倒错。", "judge_model": "stub", "prompt_ver": "v1",
               "knob_set_hash": "ksh", "verdict_error": None}
    report = check_prose(prose, card, manifest, spec=spec, verdict=verdict)
    # 一致性 < floor -> soft quality_note（与爽点 note 同语义：永不阻断）。
    con_notes = [n for n in report.get("quality_notes", []) if n.get("dim") == "一致性"]
    assert len(con_notes) == 1
    assert con_notes[0]["score"] == 1
    assert con_notes[0]["threshold"] == CONSISTENCY_FLOOR
    # 一致性 note 永远不进 blocking / warnings。
    assert all(n.get("dim") != "一致性" for n in report["blocking"])
    assert all(n.get("dim") != "一致性" for n in report.get("warnings", []))
    assert report["blocking"] == []


def test_consistency_at_or_above_floor_no_con_note(tmp_path):
    pkg, card, manifest, prose_path = _make_min_pkg(tmp_path, chapter=2)
    prose = prose_path.read_text(encoding="utf-8")
    spec = {"爽点": 4, "钩子": 4, "压抑": 3}
    verdict = {"爽点": 4, "钩子": 4, "压抑": 3, "一致性": 4,
               "rationale": "ok", "judge_model": "stub", "prompt_ver": "v1",
               "knob_set_hash": "ksh", "verdict_error": None}
    report = check_prose(prose, card, manifest, spec=spec, verdict=verdict)
    assert [n for n in report.get("quality_notes", []) if n.get("dim") == "一致性"] == []


def test_back_compat_verdict_without_consistency_key(tmp_path):
    """旧叶（无「一致性」键，如 v3 历史 verdict）进入 check_prose 不崩、无 一致性 note。"""
    pkg, card, manifest, prose_path = _make_min_pkg(tmp_path, chapter=3)
    prose = prose_path.read_text(encoding="utf-8")
    spec = {"爽点": 4, "钩子": 4, "压抑": 3}
    verdict = {"爽点": 4, "钩子": 4, "压抑": 3,
               "rationale": "legacy", "judge_model": "stub", "prompt_ver": "v1",
               "knob_set_hash": "ksh", "verdict_error": None}
    report = check_prose(prose, card, manifest, spec=spec, verdict=verdict)
    assert report["blocking"] == []
    assert [n for n in report.get("quality_notes", []) if n.get("dim") == "一致性"] == []
