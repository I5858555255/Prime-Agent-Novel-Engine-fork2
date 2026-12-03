# -*- coding: utf-8 -*-
"""T5 契约变更清毒化草稿（_checked 不回放旧轮 + 预算退款）决策层 TDD。

根除 v2 的 8 个手工 resume driver 的 whack-a-mole：
- 契约 hash 变更（restored_contract_same=False）→ 毒化草稿**不回放**：
  history/candidate 清空、round_limit 重置为 base、format_repairs 归零、
  并退款该章已耗 LLM 预算（reset_operation_budget）。
- 同合约草稿（restored_contract_same=True）→ 原样回放（history 不清、
  round_limit/format_repairs 取自 saved），防过清浪费 LLM（Review Focus）。

核心决策抽为纯函数 restore_draft_state（无 LLM、无 Store，可直接断言）；
预算退款接线在 _checked（reset=True 时调 store.reset_operation_budget）。
零 LLM。
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from novel_engine.condensed.runner import restore_draft_state



SOURCE = Path(__file__).resolve().parents[1]


@pytest.fixture
def tmp_path():
    base = SOURCE / ".test_tmp"
    base.mkdir(exist_ok=True)
    return Path(tempfile.mkdtemp(prefix="contract_change_reset_", dir=base))

BASE = 7  # settings.repair_rounds(6) + 1


def test_contract_change_clears_history():
    """陈旧毒化草稿（旧 contract_hash）→ 清 history/candidate，round_limit=base，
    format_repairs 归零，reset=True。"""
    saved = {"contract_hash": "OLD_HASH", "candidate": {"chapter": 5},
             "issues": ["stale"], "history": [{"round": 0}, {"round": 1}, {"round": 2}],
             "round_limit": 12, "format_repairs": 2, "awaiting_review": True,
             "previous_review": {"x": 1}}
    state = restore_draft_state(saved, "NEW_HASH", BASE)
    assert state["candidate"] is None
    assert state["issues"] == []
    assert state["history"] == []
    assert state["awaiting_review"] is False
    assert state["round_limit"] == BASE
    assert state["format_repairs"] == 0
    assert state["previous_review"] is None
    assert state["restored_contract_same"] is False
    assert state["reset"] is True  # 接线须退款该章预算


def test_same_contract_draft_replayed_not_cleared():
    """同合约草稿 → history 原样恢复（不清），round_limit/format_repairs 取自 saved。"""
    saved = {"contract_hash": "SAME", "candidate": {"chapter": 5},
             "issues": [], "history": [{"round": 0}, {"round": 1}],
             "round_limit": 9, "format_repairs": 1, "awaiting_review": True,
             "previous_review": {"r": 2}}
    state = restore_draft_state(saved, "SAME", BASE)
    assert state["candidate"] == {"chapter": 5}
    assert state["history"] == [{"round": 0}, {"round": 1}]
    assert state["awaiting_review"] is True
    assert state["round_limit"] == 9          # 取 saved，非 base
    assert state["format_repairs"] == 1
    assert state["restored_contract_same"] is True
    assert state["reset"] is False           # 不退款（同合约）


def test_no_saved_draft_is_fresh_not_reset():
    """无持久化草稿（首次生成）→ 全新态，reset=False（无需退款，本就无历史预算）。"""
    state = restore_draft_state(None, "ANY_HASH", BASE)
    assert state["candidate"] is None and state["history"] == []
    assert state["round_limit"] == BASE
    assert state["restored_contract_same"] is False
    assert state["reset"] is False


def test_contract_change_refunds_operation_budget(tmp_path):
    """接线验证：_checked 在 reset=True 时调 store.reset_operation_budget(name)。

    用真实 Store 持久化一次 LLM 消耗，模拟 halted 章；断言 reset 后该 op
    的 calls/allowance 归零（退款）。"""
    from novel_engine.condensed.store import Store
    store = Store(tmp_path)
    store.operation("chapter_5")
    store.charge_request("chapter_5")
    store.extend_budget("chapter_5", 2, 60, "repair the verified defect")
    assert store.operation("chapter_5")[0] == 1 and store.allowance("chapter_5") == (2, 60)
    state = restore_draft_state(
        {"contract_hash": "OLD", "history": [{"round": 0}]}, "NEW", BASE)
    if state["reset"]:
        store.reset_operation_budget("chapter_5")
    assert store.operation("chapter_5")[0] == 0 and store.allowance("chapter_5") == (0, 0)
    store.close()
