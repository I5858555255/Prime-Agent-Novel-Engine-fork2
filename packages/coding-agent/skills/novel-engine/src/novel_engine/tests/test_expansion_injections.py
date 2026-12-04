"""T3: EXPANSION 模板三注入（R7/R8/R9）TDD (red first)。

设计 §R7–R9 / 计划 T3：export.export_chapter 生成的 扩写提示词.md
materials 增 3 段——
- 时间线摘要.md：前 3 章 story_day / ending / 核心事件（objective+events
  outcome）/ 关键状态变化；第 1 章或前章缺失 → 段存在但内容为"无"，不崩溃。
- canon锚点.md：bible 可验收事实锚（月龄 3–4 月基线 / 触发阈值序 / 周婆婆首诊=
  再诊连续性 / 武者痕迹前置）确定性提取（同 _style_excerpt 机制：关键词定位，
  canon 缺锚 → 空段降级，零崩溃）。
- 伏笔到期.md：runner._foreshadow_echo_due 同逻辑——registry.clue_plan 本章
  到期回响 + 回响窗（clue_plan 窗口含本章）内 line-head 状态（T6 兽群/红光线头）；
  registry 缺失/损坏 → 段存在内容为"无"，不崩溃。

验收：生成的 扩写提示词.md 含 3 段；数据缺失时降级不崩溃。
Synthetic fixtures + monkeypatched registry path only — no real LLM.
"""
import json
import tempfile
from pathlib import Path

import pytest

from novel_engine.condensed.contracts import ProductionConfig
from novel_engine.condensed.export import export_chapter
from novel_engine.condensed.store import Store
from novel_engine.tests.test_quality_layer import _draft, _plan, _review


def _commit_n(store, n):
    """Commit one chapter with rich payload (story_day / objective / events).
    The 陆烬.掌握线索 fact chain: before = the prior chapter's after value
    (store.commit verifies the fact chain, else 'state changed before commit')."""
    value = _draft(n, before=None if n == 1 else f"第{n-1}页缺失")
    value.update(plan=_plan(n))
    value["story_day"] = {1: 1, 2: 4, 3: 9, 4: 12}.get(n, n)
    value["plan"]["objective"] = {1: "拾婴安置并命名陆烬", 2: "陈老根记录兽群绕行规律",
                                  3: "周婆婆首诊发现淤血"}.get(n, f"ch{n}事件")
    for i, ev in enumerate(value["plan"]["events"], 1):
        ev["action"] = f"ch{n}核心事件{i}"
        ev["outcome"] = f"ch{n}结果{i}"
    store.commit(value, _review(value))
    return value


CANON_MINIMAL = {
    "world": "迷雾边缘的村落。\n",
    "characters": "### C001 陆烬\n弃婴。\n",
    "rules": "规则。\n",
    "intent": "意图。\n",
    "ending": "终局。\n",
    "style": "文风。\n",
    "hash": "z" * 64,
    "planning_policy": "p",
    "milestones": [],
}

CANON_ANCHORED = dict(CANON_MINIMAL)
CANON_ANCHORED["world"] = (
    "村外迷雾边缘。\n"
    "【可验收事实锚·月龄基线】陆烬被拾到时约 3–4 月，非初生；喂养抓握按 3–4 月合龄。\n"
    "【可验收事实锚·触发阈值序】气味(腥/苦/浊)最敏感 > 迷雾慢性低鸣 > "
    "光影仅凝视 > 草药苦味非典型。\n")
CANON_ANCHORED["characters"] = (
    "### C001 陆烬\n弃婴。\n"
    "【可验收事实锚·周婆婆连续性】周婆婆 = ch4 首诊草药师 = ch8 再诊同一人，"
    "首诊淤血 → 再诊根基亏递进。\n"
    "【可验收事实锚·武者痕迹前置】陈老根武者痕迹 ≥2 处 ch1–3。\n")


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "store_t3")
    yield s
    s.close()


def _prompt(store, n, canon=None):
    canon = canon or CANON_MINIMAL
    directory = export_chapter(store, n, canon, ProductionConfig())
    return (directory / "扩写提示词.md").read_text(encoding="utf-8")


def _section(prompt, name, stop=None):
    """Slice the '## {name}' section of the prompt (up to `stop` heading or EOF)."""
    start = prompt.index(f"## {name}")
    end = prompt.index(stop) if stop else len(prompt)
    return prompt[start:end]


# ---------------------------------------------------------------------------
# 段 1：时间线摘要（前 3 章 story_day / ending / 核心事件）
# ---------------------------------------------------------------------------

def test_expansion_prompt_carries_three_sections(store):
    for n in (1, 2, 3):
        _commit_n(store, n)
    prompt = _prompt(store, 3)
    for section in ("## 时间线摘要.md", "## canon锚点.md", "## 伏笔到期.md"):
        assert section in prompt, f"扩写提示词缺注入段 {section}"


def test_timeline_digest_carries_prior_three_chapters(store):
    for n in (1, 2, 3):
        _commit_n(store, n)
    sec = _section(_prompt(store, 4), "时间线摘要.md")
    # the 3 chapters BEFORE 4 = ch1..ch3 (ch4 not committed → no crash,
    # digest of what exists)
    assert "story_day 1" in sec and "story_day 9" in sec
    assert "拾婴安置并命名陆烬" in sec
    assert "周婆婆首诊发现淤血" in sec
    assert "ch3结果1" in sec
    assert "ch2核心事件1" in sec
    # ch1's 陆烬 naming + ch3's 周婆婆 events are the prior-chapter cores.


def test_timeline_digest_ch1_degrades(store):
    """第 1 章无前章 → 段存在、内容为降级占位，不崩溃。"""
    _commit_n(store, 1)
    sec = _section(_prompt(store, 1), "时间线摘要.md")
    assert "无前章" in sec or "（无" in sec

def test_timeline_digest_carries_prior_three_chapters(store):
    for n in (1, 2, 3, 4):
        _commit_n(store, n)
    sec = _section(_prompt(store, 4), "时间线摘要.md")
    # digest of ch4 = the 3 chapters BEFORE it = ch1..ch3 (近 3 章).
    assert "story_day 1" in sec and "story_day 9" in sec
    assert "拾婴安置并命名陆烬" in sec
    assert "陈老根记录兽群绕行规律" in sec
    assert "周婆婆首诊发现淤血" in sec
    assert "ch3结果1" in sec
    assert "ch2核心事件1" in sec
    # ch4 itself is NOT in its own digest (近 3 章 = 前 3 章).
    assert "ch4核心事件" not in sec


def test_canon_anchors_extracted_from_bible(store):
    _commit_n(store, 1)
    sec = _section(_prompt(store, 1, CANON_ANCHORED), "canon锚点.md")
    assert "月龄" in sec and "3–4 月" in sec
    assert "触发" in sec
    assert "周婆婆" in sec and "首诊" in sec
    assert "武者" in sec


def test_canon_anchors_missing_degrades(store):
    """bible 无锚段 → canon锚点.md 内容为空占位，不崩溃。"""
    _commit_n(store, 1)
    sec = _section(_prompt(store, 1, CANON_MINIMAL), "canon锚点.md")
    assert "无" in sec


# ---------------------------------------------------------------------------
# 段 3：伏笔到期（_foreshadow_echo_due 同逻辑 + 回响窗线头状态）
# ---------------------------------------------------------------------------

def _write_registry(tmp_path, monkeypatch):
    reg_path = tmp_path / "registry.json"
    reg_path.write_text(json.dumps({
        "foreshadows": [
            {"id": "F100", "fid": "f100_beast_line", "importance": 0.9,
             "clue_plan": [
                 {"chapter": 3, "method": "陈老根记下兽群绕行规律"},
                 {"chapter": 7, "method": "红光异象再响"}],
             "status": "planned"},
        ]}, ensure_ascii=False), encoding="utf-8")
    import novel_engine.condensed.export as export_mod
    monkeypatch.setattr(export_mod, "_foreshadow_registry_path", lambda: reg_path)


def test_foreshadow_due_surfaces_line_heads(store, tmp_path, monkeypatch):
    _write_registry(tmp_path, monkeypatch)
    for n in (1, 2, 3):
        _commit_n(store, n)
    sec = _section(_prompt(store, 3), "伏笔到期.md")
    # ch3: clue_plan chapter==3 → 到期回响 "陈老根记下兽群绕行规律"
    assert "兽群" in sec
    assert "陈老根记下兽群绕行规律" in sec
    # ch7 clue inside the ch1–10 echo window → line-head state surfaced
    assert "红光" in sec
    assert "f100_beast_line" in sec or "F100" in sec


def test_foreshadow_missing_registry_degrades(store, tmp_path, monkeypatch):
    import novel_engine.condensed.export as export_mod
    monkeypatch.setattr(export_mod, "_foreshadow_registry_path",
                        lambda: tmp_path / "no_such_registry.json")
    _commit_n(store, 1)
    sec = _section(_prompt(store, 1), "伏笔到期.md")
    assert "无" in sec  # degraded placeholder, no crash
