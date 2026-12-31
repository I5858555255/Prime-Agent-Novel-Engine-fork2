"""P0 B1: --world-state 状态快照注入（引擎侧 expand_run）。

Invariants under test:
* `render_world_state_block(None/empty)` -> "" : prompt 字节零变化
  （`--world-state` 缺省 → 回归安全，EXPANSION user prompt 与 pre-B1 逐字节一致）。
* 给定 dict -> 确定性渲染【本章节点状态（硬约束，违反=BLOCK）】段，
  追加在 canon 锚点（materials）之后，无 LLM、同 dict 同字节；
  dict/list 值确定性格式化（dict: k=v；list: 顿号连接；缺键→（未提供））。
"""
from __future__ import annotations

from novel_engine.condensed.expand_run import (
    expand_until_range,
    render_world_state_block,
)

_STATE = {
    "doors": "里屋门闩外上",
    "props": "兽痕木片归陈老根",
    "knowledge": "陆烬不知沉碳界",
    "clock": "黄昏",
    "obligations": "兑现：找到缺页；禁止：点明异界",
    "symbols": "木牌记号",
}


def _in_range_body():
    """Deterministic in-range CJK expansion (~4210 han, no blocking, no LLM)."""
    neutral = ("陆烬核对账册数字，逐项清点收支。他检查装订痕迹，发现缺页。"
               "他暂不声张，保存线索。夜色渐深，烛火摇曳。")
    per_block = len([c for c in neutral if '\u4e00' <= c <= '\u9fff'])
    mult = max(1, round(4210 / per_block)) if per_block else 120
    body = neutral * mult
    while len([c for c in body if '\u4e00' <= c <= '\u9fff']) < 4000:
        body += "夜色渐深，烛火摇曳。"
    while len([c for c in body if '\u4e00' <= c <= '\u9fff']) > 5000:
        body = body[:-1]
    return body


def _fake_llm_factory():
    captured = {"user": None}

    def _fake_llm(base_url, api_key, model, messages, max_tokens, temperature,
                  reasoning_effort=None):
        captured["user"] = messages[-1]["content"]
        return _in_range_body(), {"total_tokens": 1000, "usage_estimated": False}

    return _fake_llm, captured


def test_none_state_yields_empty_string():
    assert render_world_state_block(None) == ""
    assert render_world_state_block({}) == ""


def test_render_is_deterministic_and_carries_all_sections():
    out = render_world_state_block(_STATE)
    assert out == render_world_state_block(_STATE)  # 同 dict 同字节
    assert out.startswith("【本章节点状态（硬约束，违反=BLOCK）】\n")
    for frag in ("- 门窗：里屋门闩外上", "- 道具归属：兽痕木片归陈老根",
                 "- 角色已知信息：陆烬不知沉碳界", "- 时间钟：黄昏",
                 "- 本章必须兑现/禁止：兑现：找到缺页；禁止：点明异界",
                 "- 符号/记号系统：木牌记号"):
        assert frag in out, frag


def test_dict_and_list_values_render_deterministically():
    st = {"doors": "里屋门闩外上",
          "props": {"兽痕木片": "归陈老根", "记录木板": "挂堂屋土墙"},
          "obligations": ["兑现：找到缺页", "禁止：点明异界"]}
    out = render_world_state_block(st)
    assert out == render_world_state_block(st)
    assert "- 门窗：里屋门闩外上" in out
    assert "- 道具归属：兽痕木片=归陈老根；记录木板=挂堂屋土墙" in out
    assert "- 本章必须兑现/禁止：兑现：找到缺页、禁止：点明异界" in out


def test_missing_keys_degrade_to_placeholder():
    out = render_world_state_block({"doors": "柴门内插"})
    assert "- 门窗：柴门内插" in out
    assert "- 时间钟：（未提供）" in out
    assert out.endswith("- 符号/记号系统：（未提供）")


def test_expand_prompt_zero_regression_without_world_state(tmp_path, monkeypatch):
    """--world-state 缺省：EXPANSION user prompt 字节与 pre-B1 完全一致
    （= 扩写提示词.md 原文，无注入段、无尾随换行差异）。"""
    from novel_engine.tests.test_quality_layer import _expand_pkg, _committed, Store
    import novel_engine.condensed.expand_run as er

    pkg, card, manifest, _ = _expand_pkg(tmp_path, chapter=1)
    store = Store(tmp_path / "store_ws0")
    _committed(store, 1)
    fake_llm, captured = _fake_llm_factory()
    monkeypatch.setattr(er, "_llm", fake_llm)
    monkeypatch.setattr(er, "load_provider_full",
                        lambda phase: ("https://example.local", "K", "stub", {}))
    summary = expand_until_range(pkg, base_url="u", api_key="k", model="m",
                                 max_rounds=1, store=store)
    store.close()

    raw_prompt = (pkg / "扩写提示词.md").read_text(encoding="utf-8")
    # 零回归断言：user prompt 字节 == 原始扩写提示词（无注入段、无尾随换行）。
    assert captured["user"] == raw_prompt
    assert "【本章节点状态" not in captured["user"]
    assert summary["world_state_injected"] is False


def test_expand_prompt_injects_world_state_after_materials(tmp_path, monkeypatch):
    """--world-state 给定：注入段追加在 materials（canon锚点段所在尾部）之后。"""
    from novel_engine.tests.test_quality_layer import _expand_pkg, _committed, Store
    import novel_engine.condensed.expand_run as er

    pkg, card, manifest, _ = _expand_pkg(tmp_path, chapter=1)
    store = Store(tmp_path / "store_ws1")
    _committed(store, 1)
    fake_llm, captured = _fake_llm_factory()
    monkeypatch.setattr(er, "_llm", fake_llm)
    monkeypatch.setattr(er, "load_provider_full",
                        lambda phase: ("https://example.local", "K", "stub", {}))
    summary = expand_until_range(pkg, base_url="u", api_key="k", model="m",
                                 max_rounds=1, store=store, world_state=_STATE)
    store.close()

    assert summary["world_state_injected"] is True
    user = captured["user"]
    assert "【本章节点状态（硬约束，违反=BLOCK）】" in user
    assert user.endswith(render_world_state_block(_STATE))
    # 注入段在 canon 锚点（materials 尾部）之后：materials 段先于注入段。
    cut = user.find("## 全书设定.md")
    assert cut != -1
    assert user.find("【本章节点状态") > cut
