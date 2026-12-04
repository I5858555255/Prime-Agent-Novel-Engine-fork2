"""T4: PLAN 相邻章重演约束 TDD (red first)。

设计 §C 方案 / 计划 T4：
- prompts.PLAN 增相邻章重演约束句（第 N 章目标/核心事件不得与 N−1 章
  同场景重演同一安置/命名/事件）。
- contracts 新校验器 check_plan_adjacent_replay：确定性邻章检查——
  相邻章核心事件（events action/outcome）同场景命中 ≥2 = blocking 级
  error（进既有 validate_plan errors，触发 plan 重生成）。

验收：合成"双版本安置"plan 被拦；正常 plan 0 误报。
Synthetic fixtures only — no LLM。
"""
from novel_engine.condensed.contracts import (
    ProductionConfig,
    check_plan_adjacent_replay,
    validate_plan,
)
from novel_engine.condensed.prompts import PLAN

CFG = ProductionConfig()


def _ev(ch, i, action, outcome):
    return {"id": f"CH{ch}-E{i}", "action": action, "cause": f"ch{ch}前因",
            "outcome": outcome}


def _ch(ch, objective, events, ending):
    return {"chapter": ch, "objective": objective, "cast": ["陆烬", "陈老根"],
            "events": events, "ending": ending, "boundaries": ["不得提前揭露"],
            "milestone_ids": [], "expanded_han": CFG.chapter_budget(ch)}


# ---------------------------------------------------------------------------
# PLAN 提示词含邻章重演约束句
# ---------------------------------------------------------------------------

def test_plan_prompt_carries_adjacent_replay_constraint():
    assert "重演" in PLAN
    assert "N−1 章" in PLAN or "上一章" in PLAN
    assert "同场景" in PLAN


# ---------------------------------------------------------------------------
# 合成"双版本安置"plan 被拦
# ---------------------------------------------------------------------------

def test_adjacent_replay_blocked():
    """ch5/ch6 同场景重演同一安置 + 同一命名事件 → 命中 ≥2 = blocking。"""
    plan = {"chapters": [
        _ch(5, "安置弃婴与取名",
            [_ev(5, 1, "陈老根抱婴安置于火塘旁摇篮", "陆烬得名并安置火塘边"),
             _ev(5, 2, "陈老根取名为陆烬", "命名完成"),
             _ev(5, 3, "村民送来粟米", "粮源增加")],
            "陆烬得名安置"),
        _ch(6, "再次安置与命名",
            [_ev(6, 1, "陈老根抱婴安置于火塘旁摇篮", "陆烬得名并安置火塘边"),
             _ev(6, 2, "陈老根取名为陆烬", "命名完成"),
             _ev(6, 3, "村民送来粟米", "粮源增加")],
            "重演安置命名"),
    ]}
    errors = check_plan_adjacent_replay(plan)
    assert any("重演" in e and "第5" in e for e in errors), f"双版本安置未被拦：{errors}"
    # blocking 级：进 validate_plan errors。
    full = validate_plan(plan, 5, 6, CFG)
    assert any("重演" in e for e in full), f"validate_plan 未吸收邻章重演错误：{full}"


def test_adjacent_chapters_distinct_events_pass():
    """相邻章事件各异（正常 plan 形态）→ 0 误报。"""
    plan = {"chapters": [
        _ch(1, "拾婴", [_ev(1, 1, "陈老根于雾边拾到弃婴", "弃婴离村"),
                        _ev(1, 2, "弃婴抓握破布", "弃婴存活"),
                        _ev(1, 3, "陈老根抱婴归家", "归家完成")], "弃婴归家"),
        _ch(2, "取名", [_ev(2, 1, "陈老根为婴取名陆烬", "陆烬得名"),
                        _ev(2, 2, "村民送来粟米", "粮源增加"),
                        _ev(2, 3, "周婆婆上门诊婴", "婴无大碍")], "陆烬得名"),
    ]}
    assert check_plan_adjacent_replay(plan) == []
    assert validate_plan(plan, 1, 2, CFG) == []


def test_single_shared_event_is_not_blocking():
    """相邻章仅 1 个同场景事件命中 → 不 blocking（阈值 ≥2）。"""
    plan = {"chapters": [
        _ch(3, "雾变", [_ev(3, 1, "雾气漫过村口石磨", "石磨被雾掩"),
                        _ev(3, 2, "陈老根锁抽屉", "抽屉加锁"),
                        _ev(3, 3, "陆烬夜间啼哭", "啼哭止")], "雾掩石磨"),
        _ch(4, "雾退", [_ev(4, 1, "雾气漫过村口石磨", "石磨被雾掩"),
                        _ev(4, 2, "陈老根巡夜", "夜巡毕"),
                        _ev(4, 3, "周婆婆再诊", "淤血渐消")], "雾退"),
    ]}
    assert check_plan_adjacent_replay(plan) == []


def test_replay_span_is_adjacent_only():
    """非相邻章（ch5 vs ch7）同事件 → 归既有跨章重复检查管，本检查 0 命中。"""
    plan = {"chapters": [
        _ch(5, "安置", [_ev(5, 1, "陈老根抱婴安置于火塘", "安置完成"),
                        _ev(5, 2, "取名为陆烬", "命名完成"),
                        _ev(5, 3, "村民送粮", "粮源增加")], "安置"),
        _ch(6, "成长", [_ev(6, 1, "陆烬翻身", "翻身成"),
                        _ev(6, 2, "陈老根记录月龄", "台账更新"),
                        _ev(6, 3, "夜雾低鸣", "雾气退")], "成长"),
        _ch(7, "再安置", [_ev(7, 1, "陈老根抱婴安置于火塘", "安置完成"),
                          _ev(7, 2, "取名为陆烬", "命名完成"),
                          _ev(7, 3, "村民送粮", "粮源增加")], "再安置"),
    ]}
    assert check_plan_adjacent_replay(plan) == []
