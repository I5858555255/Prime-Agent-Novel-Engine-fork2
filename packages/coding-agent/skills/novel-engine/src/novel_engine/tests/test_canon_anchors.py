# -*- coding: utf-8 -*-
"""R3 canon 四事实锚（3 份 bible）：月龄基线 / 异常触发阈值 / 周婆婆连续性 / 武者前置。

已批准故事事实（简报 §1，直接采用）：
1. 陆烬捡到时 3–4 月（非初生）；
2. 触发阈值序：气味(腥/苦/浊)最敏感(哭闹+须隔绝) > 迷雾(慢性·低鸣→心跳同步，不剧烈哭闹)
   > 光影(仅凝视) > 草药苦味(非典型·抓握+吸收率异常)；
3. 周婆婆 = ch4 首次登门草药师 = ch8 再诊同一人（诊断连续性 首诊淤血→再诊补根基亏）。
+ 陈老根武者痕迹前置 ≥2 处 ch1–3。

锚点须可被 load_canon 读到（world/characters/intent 三键）。canon_hash 随之
变更，Task 9 重固化 test_control_isolation 基线。零 LLM。
"""
from __future__ import annotations

import json
from pathlib import Path

from novel_engine.condensed.runner import load_canon


SOURCE = Path(__file__).resolve().parents[1]


def test_canon_carries_four_anchors():
    canon = load_canon(SOURCE)
    # ① 月龄基线 + ② 触发阈值序（world）
    assert "3–4 月" in canon["world"], "陆烬月龄基线（捡到时 3–4 月）须入 world bible"
    assert "触发" in canon["world"], "异常触发阈值表须入 world bible"
    # ③ 周婆婆命名连续性（characters）
    assert "周婆婆" in canon["characters"], "周婆婆 ch4 首诊=ch8 再诊连续性须入 character bible"
    # 武者痕迹前置（characters）
    assert "武者" in canon["characters"]
    # 月龄基线作章级硬锚（intent）
    assert "月龄" in canon["intent"], "月龄基线须入 author_intent 章级硬锚"


def test_canon_trigger_order_and_continuity_anchors():
    canon = load_canon(SOURCE)
    world = canon["world"]
    # 触发阈值序的四级措辞齐全
    for term in ("气味", "迷雾", "光影", "草药"):
        assert term in world, f"触发阈值表缺 {term}"
    # 周婆婆诊断连续性措辞
    assert "首诊" in canon["characters"] and "再诊" in canon["characters"]


def test_character_registry_carries_zhou_popo():
    """周婆婆是跨章重复角色（ch4+ch8 同一个人）→ 必须登记。"""
    reg = json.loads((SOURCE / "config" / "planning" / "character_registry.json").read_text(encoding="utf-8"))
    assert "周婆婆" in reg["characters"]
