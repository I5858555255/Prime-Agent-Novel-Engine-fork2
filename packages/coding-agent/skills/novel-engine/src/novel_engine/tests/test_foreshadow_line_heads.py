# -*- coding: utf-8 -*-
"""T6 伏笔 +2（R9 跨章线头回收）：兽群线头 + 红光线头登记 hermetic 测试。

设计 §R9 / 计划 T6：
- registry.json 登记 兽群线头（f_beast_group_pattern：ch1 迷雾禁区兽群回避规律；
  回响窗 ch1–10 至少 1 次"陈老根记下规律"动作）与 红光线头
  （f_red_light_anomaly：ch7 红光异象；同窗）。
- 验收：ch5/ch10 context（runner._foreshadow_echo_due）含 2 线头 due 记录
  （due-now 语义：clue_plan chapter==当前章）；回响窗内 ≥1 回响动作。
零 LLM；registry 只读（test_control_isolation 冻结清单不含 registry.json——合法修改）。
"""
from __future__ import annotations

import json
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1]
REG = _SRC / "config" / "foreshadow" / "registry.json"
LINE_HEADS = ("f_beast_group_pattern", "f_red_light_anomaly")


def _reg():
    return {fs["fid"]: fs for fs in json.loads(REG.read_text(encoding="utf-8"))["foreshadows"]}


def test_registry_carries_two_line_heads():
    """兽群/红光线头沿用短弧 schema（F13/F14，同 F10–F12）。"""
    reg = _reg()
    for fid in LINE_HEADS:
        fs = reg[fid]
        assert fs["id"].startswith("F"), f"{fid} legacy id 缺失"
        assert isinstance(fs.get("anchors"), list) and len(fs["anchors"]) >= 3
        assert fs["resolve_chapter"] <= 60, f"{fid} 回响窗须在卷一（<=60）内收束"
        # 回响窗 ch1–10：clue_plan 至少一项 chapter<=10（前 10 章须回响）
        points = [c["chapter"] for c in fs["clue_plan"]]
        assert points and min(points) <= 10, f"{fid} 无 ch1–10 回响窗内回响点"
        # 回响动作：至少一条 clue_plan method 含"记"（"陈老根记下规律"类动作）
        assert any("记" in (c.get("method") or "") for c in fs["clue_plan"]), \
            f"{fid} 回响窗缺'陈老根记下规律'类回响动作"


def test_beast_group_planted_ch1_red_light_ch7():
    reg = _reg()
    assert reg["f_beast_group_pattern"]["plant_chapter"] == 1
    assert reg["f_red_light_anomaly"]["plant_chapter"] == 7


def test_echo_due_covers_ch5_and_ch10():
    """验收：ch5/ch10 context（_foreshadow_echo_due due-now）含 2 线头 due 记录。
    ch5 = 兽群线头到期；ch10 = 兽群+红光双 due（红线头回响窗 ch9–10）。"""
    import sys
    if str(_SRC) not in sys.path:
        sys.path.insert(0, str(_SRC))
    from novel_engine.condensed.runner import CondensedPipeline

    p = CondensedPipeline.__new__(CondensedPipeline)
    p.source = _SRC  # registry 读自 source/config/foreshadow/registry.json
    due5 = {d["fid"] for d in p._foreshadow_echo_due(5)}
    due10 = {d["fid"] for d in p._foreshadow_echo_due(10)}
    assert "f_beast_group_pattern" in due5, f"ch5 echo_due 缺兽群线头：{due5}"
    assert set(LINE_HEADS) <= due10, f"ch10 echo_due 缺线头：{due10}"


def test_registry_total_entries():
    """T6 后 registry = 14 条（原 12 + 兽群 + 红光）。"""
    reg = _reg()
    assert len(reg) == 14, f"registry 条目数 {len(reg)} != 14"
