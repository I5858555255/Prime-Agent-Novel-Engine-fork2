# -*- coding: utf-8 -*-
"""提交 3.5：g7_metrics.py 合成根单测（零 LLM、零真实数据）。

用例定稿（3.4 尾注）：
- 7 指标各自公式（合成 fixture 根：drafts/expansion/verdicts 最小数据）；
- 硬失败分类 2 例（指标严格劣 / 门 A/B 未消化 >3）；
- 零 verdict preflight（某章无 verdict 行 → hard_fail 返回 zero_verdicts）；
- 指标 3 主 POV 规则（scenes[].pov 多数 + 平票 = 非婴儿 POV 章）；
- 指标 7 只读 quality_verdicts 最新版本、无 LLM 调用。
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from novel_engine.condensed.g7_metrics import g7_table, hard_fail, _main_pov


def _draft(root: Path, ch: int, payoff=None, dialogues=0, pov="陆烬", n_scenes=2):
    cand = {
        "chapter": ch,
        "scenes": [{
            "id": f"S{i}", "location": "屋内", "time": "深夜", "pov": pov,
            "cast": ["陆烬"], "start": "起始",
            "beats": [{"id": f"S{i}-B1", "event_ids": [f"E{i}"],
                       "action": "陈老根喂粥", "cause": "饿", "outcome": "吃饱",
                       "payoff": payoff if i == 1 else None}],
            "dialogue_intents": ["对白"] * dialogues,
            "emotion": "平静", "end": "结束", "expanded_han": 2000,
        } for i in range(1, n_scenes + 1)],
    }
    (root / "drafts").mkdir(parents=True, exist_ok=True)
    (root / "drafts" / f"chapter_{ch}.json").write_text(
        json.dumps({"candidate": cand}, ensure_ascii=False), encoding="utf-8")


def _card(root: Path, ch: int, povs):
    card = {"chapter": ch, "scenes": [
        {"id": f"S{i}", "pov": p, "cast": ["陆烬", "陈老根"],
         "location": "屋内", "time": "深夜", "emotion": "平静",
         "beats": []} for i, p in enumerate(povs, 1)]}
    pkg = root / "expansion" / f"chapter_{ch:04d}"
    pkg.mkdir(parents=True, exist_ok=True)
    (pkg / "场景扩写卡.json").write_text(json.dumps(card, ensure_ascii=False), encoding="utf-8")


def _prose(root: Path, ch: int, text=""):
    pkg = root / "expansion" / f"chapter_{ch:04d}"
    pkg.mkdir(parents=True, exist_ok=True)
    (pkg / f"expanded_draft_ch{ch:04d}.md").write_text(text, encoding="utf-8")


def _verdicts(root: Path, rows):
    """rows: {ch: 钩子分} → 每章 1 个 latest verdict（只写 钩子 维即可，
    g7 指标 7 只读 钩子；其余维 None 不影响判定——合成根纪律）。"""
    db = root / "manuscript.sqlite3"
    con = sqlite3.connect(str(db))
    con.execute("CREATE TABLE quality_verdicts (chapter INTEGER, version INTEGER, verdict TEXT)")
    for ch, hook in rows.items():
        verdict = json.dumps({"爽点": 3, "钩子": hook, "压抑": 3, "verdict_error": None},
                             ensure_ascii=False)
        con.execute("INSERT INTO quality_verdicts VALUES (?,?,?)", (ch, 1, verdict))
    con.commit()
    con.close()


def _make_root(base: Path, name: str, payoff_ch=(5, 6, 7, 8, 10),
               dialogues=2, povs_ch1_10=None, family_hits="", ai_hits="",
               hooks=None, skip_verdict_ch=()) -> Path:
    root = base / name
    for ch in range(1, 11):
        has_payoff = ch in payoff_ch
        _draft(root, ch, payoff=({"type": "解压抑", "trigger": "t", "intensity": 2}
                                  if has_payoff else None),
               dialogues=dialogues,
               pov="陆烬" if (povs_ch1_10 is None or ch in povs_ch1_10) else "陈老根")
        _card(root, ch, ["陆烬", "陆烬"])  # 主 POV 多数 = 陆烬
        _prose(root, ch, family_hits + ai_hits)
    hooks = hooks if hooks is not None else {ch: 4 for ch in range(1, 11)}
    _verdicts(root, {ch: h for ch, h in hooks.items() if ch not in skip_verdict_ch})
    return root


def test_g7_metric_formulas_on_synthetic_roots(tmp_path):
    new = _make_root(tmp_path, "new")
    old = _make_root(tmp_path, "old")
    table = g7_table(new, old)
    # 指标 1：payoff != null 章数（两根本身同构 → 相等；新根 5 章有 payoff）
    assert table["升级节点密度"] == {"new": 5, "old": 5}
    # 指标 5：int intensity=2 ≥2 → 5 章
    assert table["payoff兑现度"] == {"new": 5, "old": 5}
    # 指标 3：全章 2 场景均陆烬 → 主 POV 陆烬 → 10/10
    assert table["POV配额"] == {"new": 10, "old": 10}
    # 指标 4：2 场景 × 2 对白 = 4/章 × 10 = 40
    assert table["对话数均值"] == {"new": 40, "old": 40}
    # 指标 7：钩子 4.0 均值，10 章
    assert table["判官钩子分均值"]["new"] == 4.0
    assert table["判官钩子分均值"]["old"] == 4.0
    # 零 verdict preflight 字段在
    assert table["zero_verdicts"] == []
    assert table["gate_halted"] == []


def test_g7_zero_verdict_preflight(tmp_path):
    new = _make_root(tmp_path, "new", skip_verdict_ch=(5,))
    old = _make_root(tmp_path, "old")
    table = g7_table(new, old)
    assert table["zero_verdicts"] == [5]
    out = hard_fail(table)
    assert out["fail"] is True
    assert out["reasons"]["zero_verdicts"] == [5]


def test_g7_hard_fail_worse_metric(tmp_path):
    new = _make_root(tmp_path, "new", payoff_ch=(5,))          # 指标 1/5 劣于旧根
    old = _make_root(tmp_path, "old", payoff_ch=(5, 6, 7, 8, 10))
    table = g7_table(new, old)
    out = hard_fail(table)
    assert out["fail"] is True
    assert "升级节点密度" in out["reasons"]["worse_metrics"]
    assert "payoff兑现度" in out["reasons"]["worse_metrics"]
    # 其余指标相等不报
    assert "对话数均值" not in out["reasons"].get("worse_metrics", [])


def test_g7_hard_fail_gate_halted_over_3(tmp_path):
    new = _make_root(tmp_path, "new")
    old = _make_root(tmp_path, "old")
    table = g7_table(new, old)
    table["gate_halted"] = [1, 2, 3, 4]   # driver 填入未消化章（>3）
    out = hard_fail(table)
    assert out["fail"] is True
    assert out["reasons"]["gate_halted"] == [1, 2, 3, 4]


def test_g7_clean_table_no_hard_fail(tmp_path):
    new = _make_root(tmp_path, "new")
    old = _make_root(tmp_path, "old")
    table = g7_table(new, old)
    out = hard_fail(table)
    assert out["fail"] is False
    assert out["reasons"] == {}


def test_main_pov_rule():
    """指标 3 主 POV 规则：多数 + 平票 = 非婴儿 POV 章。"""
    assert _main_pov({"scenes": [{"pov": "陆烬"}, {"pov": "陆烬"}, {"pov": "陈老根"}]}) == "陆烬"
    assert _main_pov({"scenes": [{"pov": "陆烬"}, {"pov": "陈老根"}]}) is None  # 平票
    assert _main_pov({"scenes": []}) is None


def test_metric7_reads_latest_version_no_llm(tmp_path):
    """指标 7 只读 quality_verdicts 每章最新版本（合成根：同章 2 版本取最新）。"""
    root = _make_root(tmp_path, "new", hooks={ch: 1 for ch in range(1, 11)})
    # 给 ch1 追加 v2（钩子 4）→ 应读 4 非 1。
    con = sqlite3.connect(str(root / "manuscript.sqlite3"))
    con.execute("INSERT INTO quality_verdicts VALUES (1, 2, ?)",
                (json.dumps({"爽点": 3, "钩子": 4, "压抑": 3, "verdict_error": None},
                            ensure_ascii=False),))
    con.commit()
    con.close()
    old = _make_root(tmp_path, "old")
    table = g7_table(root, old)
    assert table["判官钩子分均值"]["new_n"] == 10  # ch1 有 v1+v2，仍按章计 10 章
    avg = sum([4 if c == 1 else 1 for c in range(1, 11)]) / 10
    assert abs(table["判官钩子分均值"]["new"] - round(avg, 3)) < 1e-9
