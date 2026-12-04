# -*- coding: utf-8 -*-
"""audit_mid_outline 判定规则库（decision_rules.json，bible 条款化）的 hermetic 测试。

- decide_entry 对 R01-R11 关键判例句子的判定（ch60/172/182/40/42 等实证样例）；
- main() 端到端：draft 中纲 JSON 经 audit 后写回逐条 entry.status。
零 LLM；不写真实 config/planning 文件（用 tmp_path）。
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from novel_engine.scripts.audit_mid_outline import (
    _load_decision_rules,
    decide_entry,
    main,
)
from novel_engine.scripts import audit_mid_outline as audit

_SRC = Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))


def _writable_tmp() -> Path:
    """Workspace-local dir the sandbox permits (AppData tmp_path is blocked)."""
    base = _SRC / ".test_tmp"
    base.mkdir(exist_ok=True)
    return Path(tempfile.mkdtemp(prefix="audit_test_", dir=base))

_RULES = _load_decision_rules()


def _decide(event: str, ch: int = 25) -> tuple[str, str, str | None]:
    return decide_entry(event, ["C001", "C002"], "", ch, _RULES)


def test_r01_teach_phrase_forbidden():
    """ch60 实证：'您教我认字，教我那些呼吸的法子' → needs_regenerate。"""
    st, _, rid = _decide("陆烬回忆道：您教我认字，教我那些呼吸的法子")
    assert st == "needs_regenerate" and rid == "R01"


def test_r02_cognition_phrase_allowed():
    """ch60 实证：'陆烬知道根伯会些调息的法子' → approved。"""
    st, _, rid = _decide("陆烬知道根伯会些调息的法子")
    assert st == "approved" and rid == "R02"


def test_r03_promise_teach_forbidden():
    """ch229 实证：'等你长大些，我会教你一套调息的法子' → needs_regenerate。"""
    st, _, rid = _decide("陈老根说：等你长大些，我会教你一套调息的法子")
    assert st == "needs_regenerate" and rid == "R03"


def test_r04_live_sensation_forbidden():
    """ch6 实证：'陆烬学着陈老根的样子吐纳，气感在丹田流转' → needs_regenerate。"""
    st, _, rid = _decide("陆烬学着陈老根的样子吐纳，气感在丹田流转")
    assert st == "needs_regenerate" and rid == "R04"


def test_r07_rumor_allowed():
    """ch53/209 实证：村民传闻禁区旧事（不提机制）→ approved。"""
    st, _, rid = _decide("村民传闻：禁区以前不是这样，这些年越来越邪门")
    assert st == "approved" and rid == "R07"


def test_r08_relic_clue_allowed():
    """ch40/54 实证：捡到残物铜片（F001 超长引线）→ approved。"""
    st, _, rid = _decide("陆烬在山涧捡到一枚古朴残缺铜片，藏进怀里")
    assert st == "approved" and rid == "R08"


def test_r10_recognize_hint():
    """ch42 实证：陈老根认出文字相似 → hint（approved 但附规则 note，后续可收紧）。"""
    st, why, rid = _decide("陈老根看到残石文字与呼吸法残篇相似，神色凝重")
    assert st == "approved" and rid == "R10"
    assert "R10" in why


def test_unmatched_falls_through():
    """未命中规则 → 返回空状态（交 concept/forbidden 继续判定）。"""
    st, _, rid = _decide("陆烬帮陈老根修补屋顶，村里猎户送来山货")
    assert st == "" and rid is None


def test_audit_main_writes_entry_status():
    """端到端：draft 中纲经 audit 后写回逐条 entry.status（approved/needs_regenerate）。"""
    out = _writable_tmp() / "mid_outline_V01_test.json"
    payload = {
        "meta": {"vid": "V01", "range": [1, 30], "status": "draft"},
        "entries": {
            "1": {"chapter": 1, "core_event": "陆烬知道根伯会些调息的法子",
                  "characters": ["C001", "C002"], "boundary_note": None},
            "2": {"chapter": 2, "core_event": "陈老根说：等你长大些，我会教你一套调息的法子",
                  "characters": ["C002"], "boundary_note": None},
            "3": {"chapter": 3, "core_event": "村民议论禁区异象越来越邪门",
                  "characters": ["C001"], "boundary_note": None},
            "4": {"chapter": 4, "core_event": "陆烬在山涧捡到一枚古朴残缺铜片",
                  "characters": ["C001", "C002"], "boundary_note": None},
        },
    }
    out.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    rc = main([str(out)])
    assert rc == 1, f"audit should exit 1 (1 needs_regenerate present), got {rc}"
    data = json.loads(out.read_text(encoding="utf-8"))
    entries = data["entries"]
    assert entries["1"]["status"] == "approved"      # R02 认知句
    assert entries["2"]["status"] == "needs_regenerate"  # R03 承诺传授
    assert entries["3"]["status"] == "approved"      # R07 传闻
    assert entries["4"]["status"] == "approved"      # R08 残物
    assert data["meta"].get("audit", {}).get("last_run") is True


# ===========================================================================
# 提交 1.4：4 条新确定性审计规则（纯函数 TDD；夹具合成，不写活 config/planning 文件）
# ===========================================================================

def test_escalation_derive_levels():
    """OQ5 标记词表重导 escalation：多级命中取最高级，全不命中 = 0。"""
    assert audit.derive_escalation_level("陆烬与陈老根争夺草药，互不相让") == 1   # 争夺 L1
    assert audit.derive_escalation_level("陈老根透露了雾里旧事的一角") == 2       # 透露 L2
    assert audit.derive_escalation_level("陈老根当众打脸轻视他的村长") == 3       # 打脸 L3
    assert audit.derive_escalation_level("陈老根给陆烬喂粥") == 0                 # 日常
    assert audit.derive_escalation_level("冲突中透露了真相，陆烬打脸众人") == 3   # 最高级


def test_escalation_markers_loaded_from_oq5_table():
    markers = audit.load_escalation_markers()
    assert len(markers["L1"]) == 11 and len(markers["L2"]) == 11 and len(markers["L3"]) == 10
    assert all(len(w) == 2 for words in markers.values() for w in words)


def test_escalation_window_violation_flags_zero_entries():
    """5 章滑动窗口 escalation=0 >3 → 窗口内全部零级条 needs_regenerate（1.4 定稿）。
    ch5–9 五个零级、ch1–4 非零级 → 窗口 [5..9] 命中；ch10–15 非零级（不越窗）。"""
    entries = {str(c): {"chapter": c, "core_event": "冲突爆发", "escalation": 1, "pov": "陈老根"}
               for c in list(range(1, 5)) + list(range(10, 16))}
    for c in range(5, 10):
        entries[str(c)] = {"chapter": c, "core_event": "陈老根给陆烬喂粥", "escalation": 0,
                           "pov": "陈老根"}
    assert sorted(audit.check_escalation_window(entries)) == [5, 6, 7, 8, 9]


def test_escalation_window_clean_passes():
    entries = {str(c): {"chapter": c, "core_event": "陈老根给陆烬喂粥",
                        "escalation": 0 if c <= 3 else 1, "pov": "陈老根"}
               for c in range(1, 16)}
    assert audit.check_escalation_window(entries) == []


def test_family_quota_window_violation_flags_hit_entries():
    """族词命中 4 次 > per_10_chapter_max(3) → 窗口内命中条 needs_regenerate。"""
    entries = {str(c): {"chapter": c, "core_event": "陈老根取姜水给陆烬擦身",
                        "escalation": 0, "pov": "陈老根"} for c in range(1, 5)}
    for c in range(5, 11):
        entries[str(c)] = {"chapter": c, "core_event": "陆烬在木屋里入睡",
                           "escalation": 0, "pov": "陈老根"}
    assert sorted(audit.check_family_quota_window(entries)) == [1, 2, 3, 4]


def test_family_quota_window_clean_passes():
    entries = {str(c): {"chapter": c, "core_event": "陈老根取姜水给陆烬擦身",
                        "escalation": 0, "pov": "陈老根"} for c in range(1, 3)}  # 2 次 ≤ 3
    for c in range(3, 11):
        entries[str(c)] = {"chapter": c, "core_event": "陆烬在木屋里入睡",
                           "escalation": 0, "pov": "陈老根"}
    assert audit.check_family_quota_window(entries) == []


def test_pov_window_over_limit_flags_infant_entries():
    entries = {str(c): {"chapter": c, "core_event": "陆烬观察雾", "pov": "陆烬"}
               for c in range(1, 7)}  # 婴儿 POV 6 章 > 4
    assert sorted(audit.check_pov_window(entries)) == [1, 2, 3, 4, 5, 6]


def test_pov_window_clean_passes():
    entries = {str(c): {"chapter": c, "core_event": "陆烬观察雾",
                        "pov": "陆烬" if c <= 4 else "陈老根"} for c in range(1, 11)}
    assert audit.check_pov_window(entries) == []


def test_pov_missing_field_returns_missing_entries():
    entries = {"1": {"chapter": 1, "core_event": "陆烬观察雾"},
               "2": {"chapter": 2, "core_event": "陈老根喂粥", "pov": "陈老根"}}
    assert audit.pov_missing_entries(entries) == [1]


def test_reveal_floor_reads_registry_clue_plan():
    """OQ3 定稿口径：registry clue_plan 章≤10 档数（提交 2 F004 增档 ch9/ch10 后 = 3；
    R2 短弧线索 F-hat/F-warrior/F-scar 入表后 3→8；T6 兽群/红光 R9 线头 F13/F14
    入表（clue_plan ch5/ch10/ch10）后 8→11，揭示下限 ≥3 仍满足）。"""
    assert audit.registry_clue_plan_count_below_10() == 11


def test_reveal_floor_check_suspends_batch_when_below_threshold():
    entries = {str(c): {"chapter": c, "core_event": "陆烬观察雾", "pov": "陈老根"}
               for c in range(1, 3)}
    assert audit.check_reveal_floor(entries, count=1, threshold=3), "档数<3 须报批次挂起原因"
    assert audit.check_reveal_floor(entries, count=3, threshold=3) == []


def test_batch_rules_run_returns_all_findings():
    """run_batch_rules 统一入口：4 规则结果一次返回（--merge 批次预检消费）。"""
    entries = {str(c): {"chapter": c, "core_event": "陈老根取姜水给陆烬擦身",
                        "escalation": 0, "pov": "陆烬"} for c in range(1, 6)}
    out = audit.run_batch_rules(entries, reveal_floor_count=3)
    assert sorted(out["escalation_window"]) == [1, 2, 3, 4, 5]   # 5 个零级条
    assert sorted(out["family_quota"]) == [1, 2, 3, 4, 5]       # 姜水 5 次 > 3
    assert sorted(out["pov_window"]) == [1, 2, 3, 4, 5]         # 婴儿 POV 5 > 4
    assert out["pov_missing"] == []
    assert out["reveal_floor_reasons"] == []


def test_write_back_batch_results_marks_violations():
    """批次规则违例章 → entry.status=needs_regenerate 原子写回；干净批 → approved。"""
    out = _writable_tmp() / "mid_outline_V01_ch1-20.json"
    entries = {str(c): {"chapter": c, "core_event": "陈老根给陆烬喂粥", "escalation": 0,
                        "pov": "陈老根"} for c in range(1, 3)}
    out.write_text(json.dumps({"meta": {"vid": "V01", "range": [1, 20], "status": "draft"},
                               "entries": entries}, ensure_ascii=False), encoding="utf-8")
    rc = audit.write_back_batch_results([out], {
        "escalation_window": [], "family_quota": [], "pov_window": [],
        "pov_missing": [], "reveal_floor_reasons": []})
    assert rc == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert all(e["status"] == "approved" for e in data["entries"].values())

    out2 = _writable_tmp() / "mid_outline_V01_ch21-50.json"
    entries2 = {str(c): {"chapter": c, "core_event": "陈老根取姜水给陆烬擦身",
                         "escalation": 0, "pov": "陆烬"} for c in range(1, 6)}
    out2.write_text(json.dumps({"meta": {"vid": "V01", "range": [21, 50], "status": "draft"},
                                "entries": entries2}, ensure_ascii=False), encoding="utf-8")
    rc = audit.write_back_batch_results([out2], {
        "escalation_window": [1, 2, 3, 4, 5], "family_quota": [1, 2, 3, 4, 5],
        "pov_window": [1, 2, 3, 4, 5], "pov_missing": [], "reveal_floor_reasons": []})
    data2 = json.loads(out2.read_text(encoding="utf-8"))
    assert all(e["status"] == "needs_regenerate" for e in data2["entries"].values())


def test_write_back_pov_missing_marks_needs_regenerate():
    out = _writable_tmp() / "mid_outline_V01_ch21-50.json"
    entries = {"21": {"chapter": 21, "core_event": "陆烬在村口张望"}}  # 无 pov/escalation
    out.write_text(json.dumps({"meta": {"vid": "V01", "range": [21, 50], "status": "draft"},
                               "entries": entries}, ensure_ascii=False), encoding="utf-8")
    rc = audit.write_back_batch_results([out], {
        "escalation_window": [], "family_quota": [], "pov_window": [],
        "pov_missing": [21], "reveal_floor_reasons": []})
    assert rc == 1  # 违例在 → 退出码 1（供 driver 识别批次挂起）
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["entries"]["21"]["status"] == "needs_regenerate"
