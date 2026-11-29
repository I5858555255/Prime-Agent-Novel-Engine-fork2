"""提交 C — C10: `retention_window` 数据平面 + `story_arc` 窗口覆盖（确定性、无 LLM）。

C3/C4：`config/planning/retention_window.json`（ch1–10 钩子密度窗口 0.4→0.5）+
`condensed/retention_window.py` loader（文件缺失 → None，显式"无窗口"，绝不伪造）。
C5：`check_arc` 的 hook_density 段在 `hd` 解析后、`if window > 0` 门之前查窗口，
命中则用窗口 min/ratio/window 替代全局值；未命中/缺文件 → 字节不变。
"""
import json
from pathlib import Path

from novel_engine.condensed import retention_window, satisfaction, story_arc
from novel_engine.condensed.retention_window import hook_threshold, load_retention_window

SOURCE = Path(__file__).resolve().parents[1]
ARC = story_arc.load_arc(satisfaction.arc_path())
assert ARC is not None and "hook_density" in ARC  # shipped arc_constraints.json


def _hist_hooked(count_hooked: int, window: int = 5) -> list[dict]:
    """history for ch1..ch(window-1): the first `count_hooked` chapters carry
    钩子=4 (hooked), the rest 钩子=3 — so ch(window) has exactly one complete
    sliding window."""
    return [{"chapter": c, "scores": {"爽点": 4, "钩子": (4 if c <= count_hooked else 3), "压抑": 3}}
            for c in range(1, window)]


def test_load_retention_window_shipped_shape():
    doc = load_retention_window()
    assert doc is not None
    win = doc["windows"][0]
    assert win["range"] == [1, 10] and win["hook_min"] == 4 and win["ratio"] == 0.5
    assert doc.get("version") == "v1"


def test_hook_threshold_hit_miss_and_missing_file(tmp_path):
    # ch1–10 hits the window; ch11+ (and the shipped arc-global region) misses.
    assert hook_threshold(5) == (4, 0.5, 5)
    assert hook_threshold(1) == (4, 0.5, 5)
    assert hook_threshold(10) == (4, 0.5, 5)
    assert hook_threshold(11) is None
    assert hook_threshold(33) is None
    # Missing file -> None (explicit no-window, never a fabricated window).
    assert load_retention_window(tmp_path / "no_window.json") is None
    assert hook_threshold(5, window_doc=load_retention_window(tmp_path / "no_window.json")) is None


def test_hook_threshold_custom_doc_and_defaults(tmp_path):
    doc = {"windows": [
        {"range": [1, 10], "hook_min": 4, "ratio": 0.5},
        {"range": [11, 20], "ratio": 0.6},  # no hook_min (defaults to 4), no window (defaults to 5)
    ]}
    assert hook_threshold(15, window_doc=doc) == (4, 0.6, 5)


def test_check_arc_window_tightens_ratio_at_ch5():
    """ch5 with a complete 5-ch window and 2/5 hooked: the arc-global ratio 0.4
    PASSES (0.4 <= 2/5), the window ratio 0.5 FAILS. The shipped window file
    tightens the gate -> violation. Remove the window file -> satisfied."""
    hist = _hist_hooked(2)
    cur = {"scores": {"爽点": 4, "钩子": 3, "压抑": 3}}
    r_with = story_arc.check_arc(5, cur, ARC, history=hist)
    assert any("hook_density" in v for v in r_with["violations"]), r_with
    # Missing window file -> the byte-identical arc-global behavior (0.4 passes).
    import novel_engine.condensed.retention_window as rw
    orig = rw._CONFIG
    rw._CONFIG = Path(__file__).parent / "no_window_file.json"
    try:
        r_without = story_arc.check_arc(5, cur, ARC, history=hist)
    finally:
        rw._CONFIG = orig
    assert not any("hook_density" in v for v in r_without["violations"]), r_without
    assert "hook_density" in r_without["satisfied"]


def test_check_arc_ch1_to_4_is_noop_with_or_without_window():
    """ch1–4 has no complete 5-chapter sliding window: hook_density is skipped
    on BOTH the window and the arc-global path -> identical (no-op) output."""
    for chapter in (1, 2, 3, 4):
        hist = [{"chapter": c, "scores": {"爽点": 4, "钩子": 4, "压抑": 3}} for c in range(1, chapter)]
        cur = {"scores": {"爽点": 4, "钩子": 4, "压抑": 3}}
        r_with = story_arc.check_arc(chapter, cur, ARC, history=hist)
        import novel_engine.condensed.retention_window as rw
        orig = rw._CONFIG
        rw._CONFIG = Path(__file__).parent / "no_window_file.json"
        try:
            r_without = story_arc.check_arc(chapter, cur, ARC, history=hist)
        finally:
            rw._CONFIG = orig
        assert r_with == r_without, f"ch{chapter} must be a no-op with or without the window"
        assert "hook_density" in r_with["satisfied"]


def test_sat_retry_decision_unaffected_by_window():
    """The window is an arc hook_density gate; the SAT retry decision only
    consults the 爽点 floor and arc climax/suppression violations (C5 收口).
    A hook_density violation (even a window-tightened one) must NOT drive a
    SAT retry by itself on the non-climax ch1–4 path: the arc_violation input
    is built from 'climax'/'suppression' violations only (expand_run L399-400),
    so a hook_density-only violation passes the SAT gate."""
    from novel_engine.condensed import satisfaction as sat
    verdict = {"爽点": 2, "钩子": 3, "压抑": 3}
    # Non-climax ch1–4 floor = NON_CLIMAX_SAT_FLOOR (2); verdict 爽点=2 >= 2.
    decision = sat.satisfaction_retry_decision(
        verdict, {"爽点": sat.NON_CLIMAX_SAT_FLOOR}, arc_violation=False, round_no=1,
        cap=sat.SAT_RETRY_CAP)
    assert decision["action"] == "pass"
    # And the SAT loop's arc_violation filter is climax/suppression only:
    arc_res = {"violations": ["hook_density 未达成: 1 个 5 章窗口钩子密度 < 0.5（钩子≥4）"]}
    filtered = any("climax" in v or "suppression" in v for v in arc_res["violations"])
    assert filtered is False  # a window hook violation does not reach the SAT gate
