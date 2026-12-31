"""提交 3.5：G7 对照指标纯函数模块（新根 vs 旧根 ch1–10，driver 消费）。

设计文档 3.4/3.5 定稿：
- g7_table(new_root, old_root) -> dict：7 指标（G7 表公式）各出 {new, old}，
  另出 zero_verdicts（新根 ch1–10 无判官 verdict 的章清单，preflight 数据）
  与 gate_halted（占位 []，driver 在 hard_fail 前填入门 A/B 未消化章）。
- hard_fail(table) -> dict：纯函数，仅读 table 返回机器可读原因列表；
  任一原因非空 = 试产硬失败（停试产、FOUNDATION_REPORT 记病灶，不得静默继续）。
- 指标 7 只读 quality_verdicts 每章最新版本（quality_store 既有语义），零 LLM、零写盘。
- 指标 3 数据源定稿（G7 表第 3 行）：章位 expansion/chapter_NNNN/场景扩写卡.json，
  主 POV = scenes[].pov 多数场景（平票 = 非婴儿 POV 章）。
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

# OQ1 全词表（G7 指标 2 命中口径；与 action_family_quota.json families 同值——
# 内联常量保证 g7_metrics 零依赖可测，HC2 不 import 死配置）。
# P1 12-09 快节奏重映射 + 12-10 P2 停报裁决（R1）：'瘴雾'=canon 自造敏感序描写词
#（替代档位 0/1 起禁用的'浊气'；原词'雾浊'因 substring 自撞'浊气'致 ch1 修复环
# 3 轮未消化停报，全处替换为'瘴雾'；'瘴雾'不含'浊气'，不再自撞）。
# 见 canon.json 顶层 cultivation_tiers 档位 0 允许列，入 G7 词族基线
# （G7 词族基线=本平表；config/action_family_quota.json families 为结构化
# 配额表，不新增家族结构，故仅在此平表加 1 词）。
G7_FAMILY_TERMS = ["姜水", "火塘", "木牌", "抓握", "抓住", "小手抓", "瘴雾"]
# G7 指标 6 AI 词密度 4 词（旧根基线 8.0/章 同词表）。
G7_AI_TERMS = ["仿佛", "似的", "似乎在", "心中充满了"]
G7_CHAPTERS = range(1, 11)


def _load_draft_chapter(root: Path, chapter: int) -> dict:
    p = root / "drafts" / f"chapter_{chapter}.json"
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _draft_candidate(root: Path, chapter: int) -> dict:
    """drafts/chapter_N.json 的 candidate（DRAFT 章 payload：scenes/beats/payoff）。"""
    data = _load_draft_chapter(root, chapter)
    cand = data.get("candidate")
    return cand if isinstance(cand, dict) else {}


def _load_expansion_card(root: Path, chapter: int) -> dict:
    p = root / "expansion" / f"chapter_{chapter:04d}" / "场景扩写卡.json"
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _load_expansion_prose(root: Path, chapter: int) -> str:
    p = root / "expansion" / f"chapter_{chapter:04d}" / f"expanded_draft_ch{chapter:04d}.md"
    if not p.exists():
        return ""
    try:
        return p.read_text(encoding="utf-8")
    except OSError:
        return ""


def _main_pov(card: dict) -> str | None:
    """指标 3 主 POV 规则（G7 表第 3 行定稿）：scenes[].pov 多数；平票 = 非婴儿 POV 章。"""
    votes: dict[str, int] = {}
    for scene in card.get("scenes", []):
        if not isinstance(scene, dict):
            continue
        pov = scene.get("pov")
        if isinstance(pov, str) and pov:
            votes[pov] = votes.get(pov, 0) + 1
    if not votes:
        return None
    top = max(votes.values())
    leaders = [p for p, n in votes.items() if n == top]
    if len(leaders) > 1:
        return None  # 平票 → 非婴儿 POV 章
    return leaders[0]


def _payoff_max_depth(cand: dict) -> tuple[bool, int]:
    """(有任一 payoff beat, max int(intensity))。int 强转（ch5 3.68→3 实案例）。"""
    has = False
    depth = 0
    for scene in cand.get("scenes", []):
        if not isinstance(scene, dict):
            continue
        for beat in scene.get("beats", []):
            if not isinstance(beat, dict):
                continue
            payoff = beat.get("payoff")
            if isinstance(payoff, dict) and (payoff.get("type") or payoff.get("trigger")):
                has = True
                intensity = payoff.get("intensity", 0)
                if isinstance(intensity, (int, float)) and not isinstance(intensity, bool):
                    depth = max(depth, int(intensity))
    return has, depth


def _dialogue_total(cand: dict) -> int:
    total = 0
    for scene in cand.get("scenes", []):
        if not isinstance(scene, dict):
            continue
        dts = scene.get("dialogue_intents")
        if isinstance(dts, list):
            total += len(dts)
    return total


def _latest_verdicts(root: Path) -> dict[int, dict]:
    """quality_verdicts 每章最新版本 verdict（JSON 列解析；零 LLM、只读）。"""
    db_path = root / "manuscript.sqlite3"
    if not db_path.exists():
        return {}
    out: dict[int, dict] = {}
    try:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            rows = con.execute(
                "SELECT chapter, verdict FROM quality_verdicts "
                "WHERE chapter IN (SELECT chapter FROM quality_verdicts "
                "WHERE version = (SELECT MAX(version) FROM quality_verdicts q2 "
                "WHERE q2.chapter = quality_verdicts.chapter))"
            ).fetchall()
        finally:
            con.close()
    except sqlite3.Error:
        return {}
    for chapter, verdict_text in rows:
        try:
            verdict = json.loads(verdict_text)
        except (json.JSONDecodeError, TypeError):
            continue
        if isinstance(verdict, dict):
            out[int(chapter)] = verdict
    return out


def g7_table(new_root: Path | str, old_root: Path | str) -> dict:
    """7 指标 G7 对照表（同章位 ch1–10 新根 vs 旧根）+ preflight 字段。

    返回 {指标名: {"new": x, "old": y}, ..., "zero_verdicts": [...],
    "gate_halted": []}（gate_halted 占位，driver 在 hard_fail 前填入
    门 A/B 未消化章清单）。"""
    new_root, old_root = Path(new_root), Path(old_root)
    table: dict[str, dict] = {}

    m1_new = m1_old = 0          # 指标 1 升级节点密度（payoff != null 章数）
    m5_new = m5_old = 0          # 指标 5 payoff 兑现度（int intensity ≥2 章数）
    m4_new = m4_old = 0          # 指标 4 对话数总和
    m2_new = m2_old = 0          # 指标 2 动作族命中总和
    m6_new = m6_old = 0          # 指标 6 AI 词命中总和
    m3_new = m3_old = 0          # 指标 3 婴儿 POV 章数（主 POV == 陆烬）

    for ch in G7_CHAPTERS:
        cand_n = _draft_candidate(new_root, ch)
        cand_o = _draft_candidate(old_root, ch)
        has_n, depth_n = _payoff_max_depth(cand_n)
        has_o, depth_o = _payoff_max_depth(cand_o)
        m1_new += int(has_n)
        m1_old += int(has_o)
        m5_new += int(has_n and depth_n >= 2)
        m5_old += int(has_o and depth_o >= 2)
        m4_new += _dialogue_total(cand_n)
        m4_old += _dialogue_total(cand_o)
        prose_n = _load_expansion_prose(new_root, ch)
        prose_o = _load_expansion_prose(old_root, ch)
        m2_new += sum(prose_n.count(t) for t in G7_FAMILY_TERMS)
        m2_old += sum(prose_o.count(t) for t in G7_FAMILY_TERMS)
        m6_new += sum(prose_n.count(t) for t in G7_AI_TERMS)
        m6_old += sum(prose_o.count(t) for t in G7_AI_TERMS)
        card_n = _load_expansion_card(new_root, ch)
        card_o = _load_expansion_card(old_root, ch)
        if _main_pov(card_n) == "陆烬":
            m3_new += 1
        if _main_pov(card_o) == "陆烬":
            m3_old += 1

    verdicts_new = _latest_verdicts(new_root)
    hook_new = [v["钩子"] for v in verdicts_new.values()
                if isinstance(v.get("钩子"), int) and not isinstance(v.get("钩子"), bool)]
    verdicts_old = _latest_verdicts(old_root)
    hook_old = [v["钩子"] for v in verdicts_old.values()
                if isinstance(v.get("钩子"), int) and not isinstance(v.get("钩子"), bool)]

    # preflight（3.4 step 3）：新根 ch1–10 每章 ≥1 行 verdict；缺失章 = 零 verdict。
    zero_verdicts = [ch for ch in G7_CHAPTERS if ch not in verdicts_new]

    table["升级节点密度"] = {"new": m1_new, "old": m1_old}
    table["动作族重复率"] = {"new": m2_new, "old": m2_old}
    table["POV配额"] = {"new": m3_new, "old": m3_old}
    table["对话数均值"] = {"new": m4_new, "old": m4_old}
    table["payoff兑现度"] = {"new": m5_new, "old": m5_old}
    table["AI词密度"] = {"new": m6_new, "old": m6_old}
    table["判官钩子分均值"] = {
        "new": round(sum(hook_new) / len(hook_new), 3) if hook_new else None,
        "old": round(sum(hook_old) / len(hook_old), 3) if hook_old else None,
        "new_n": len(hook_new), "old_n": len(hook_old),
    }
    table["zero_verdicts"] = zero_verdicts
    table["gate_halted"] = []  # driver 在调用 hard_fail 前填入未消化章清单
    return table


# 各指标"严格劣于旧根"判定（方向与 G7 表一致）：
_WORSE = {
    "升级节点密度": lambda n, o: n < o,      # 少 = 劣
    "动作族重复率": lambda n, o: n > o,      # 多 = 劣
    "POV配额": lambda n, o: n > o,           # 婴儿 POV 多 = 劣（不劣 = ≤旧根）
    "对话数均值": lambda n, o: n < o,        # 少 = 劣
    "payoff兑现度": lambda n, o: n < o,      # 少 = 劣
    "AI词密度": lambda n, o: n > o,          # 多 = 劣
    "判官钩子分均值": lambda n, o: (n is not None and o is not None and n < o),
}


def hard_fail(table: dict) -> dict:
    """G7 硬失败判定（纯函数，仅读 table；机器可读原因列表）。

    任一原因非空 = 试产硬失败（停试产、FOUNDATION_REPORT 记病灶，不得静默继续）：
    - 零 verdict preflight：table["zero_verdicts"] 非空 → 原因 `zero_verdicts`；
    - 任一指标严格劣于旧根 → 原因 `worse_metrics`（指标名列表）；
    - 门 A/B 未消化 halted >3 章（driver 填入 table["gate_halted"]）→ 原因 `gate_halted`。
    返回 {"fail": bool, "reasons": {...}, "reasons_text": [人类可读行]}。"""
    reasons: dict = {}
    texts: list[str] = []
    zero = table.get("zero_verdicts") or []
    if zero:
        reasons["zero_verdicts"] = zero
        texts.append(f"零 verdict 章（spec=None 静默降级，runner.py:1111–1121 / "
                     f"expand_run.py:370/443）: {sorted(zero)}")
    worse = [name for name, fn in _WORSE.items()
             if fn((table.get(name) or {}).get("new"), (table.get(name) or {}).get("old"))]
    if worse:
        reasons["worse_metrics"] = worse
        texts.append(f"指标严格劣于旧根: {worse}")
    halted = table.get("gate_halted") or []
    if len(halted) > 3:
        reasons["gate_halted"] = halted
        texts.append(f"门 A/B 未消化 halted {len(halted)} 章 > 3（门清单 {sorted(halted)}）")
    return {"fail": bool(reasons), "reasons": reasons, "reasons_text": texts}
