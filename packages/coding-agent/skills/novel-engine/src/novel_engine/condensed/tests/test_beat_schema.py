"""P0 B4: 卷大纲 beat schema（validate_beats）校验用例。

`beat_schema.json` 字段：beat_id / chapter / event / info_delta(必填非空) /
promises / callbacks。缺 info_delta 即 raise；类型不符即 raise；全通过返回
规范化的 beat 列表。零 LLM。
"""
from __future__ import annotations

import json

import pytest

from novel_engine.condensed.beat_schema import (
    BeatSchemaError,
    load_beat_schema,
    validate_beats,
)

_GOOD = [
    {"beat_id": "CH3-E2-B1", "chapter": 3, "event": "陈老根锁住里屋门",
     "info_delta": "读者获知门闩是外上的，非内开",
     "promises": ["门后之物终将被打开"],
     "callbacks": ["CH2 门声伏笔"]},
    {"beat_id": "CH3-E2-B2", "chapter": 3, "event": "陆烬抓住兽痕木片",
     "info_delta": "陆烬获得兽痕木片"},
]


def _write(tmp_path, payload):
    p = tmp_path / "beats.json"
    p.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return p


def test_schema_declares_info_delta_required():
    schema = load_beat_schema()
    assert "info_delta" in schema["required"]
    assert schema["fields"]["info_delta"]["non_empty"] is True


def test_validate_pass_and_normalizes(tmp_path):
    out = validate_beats(_write(tmp_path, _GOOD))
    assert len(out) == 2
    assert [b["beat_id"] for b in out] == ["CH3-E2-B1", "CH3-E2-B2"]
    # 输入未被修改；返回的是副本。
    assert _GOOD[0].get("promises") is not None  # 原对象保留
    assert out is not _GOOD


def test_missing_info_delta_raises(tmp_path):
    bad = [{"beat_id": "CH1-E1-B1", "chapter": 1, "event": "某事件"}]
    with pytest.raises(BeatSchemaError):
        validate_beats(_write(tmp_path, bad))


def test_empty_info_delta_raises(tmp_path):
    for empty in ("", "   ", None):
        bad = [{"beat_id": "CH1-E1-B1", "chapter": 1, "event": "某事件",
                "info_delta": empty}]
        with pytest.raises(BeatSchemaError):
            validate_beats(_write(tmp_path, bad))


def test_whitespace_only_info_delta_raises(tmp_path):
    bad = [{"beat_id": "CH1-E1-B1", "chapter": 1, "event": "某事件",
            "info_delta": "  "}]
    with pytest.raises(BeatSchemaError):
        validate_beats(_write(tmp_path, bad))


def test_chapter_must_be_positive_int(tmp_path):
    for bad_ch in (0, -1, "3", 3.0, True, None):
        bad = [{"beat_id": "CH1-E1-B1", "chapter": bad_ch,
                "event": "某事件", "info_delta": "新信息"}]
        with pytest.raises(BeatSchemaError):
            validate_beats(_write(tmp_path, bad))


def test_optional_lists_must_be_list_of_str(tmp_path):
    bad = [{"beat_id": "CH1-E1-B1", "chapter": 1, "event": "某事件",
            "info_delta": "新信息", "promises": "一个字符串而非列表"}]
    with pytest.raises(BeatSchemaError):
        validate_beats(_write(tmp_path, bad))


def test_beats_wrapped_under_beats_key(tmp_path):
    payload = {"beats": _GOOD}
    out = validate_beats(_write(tmp_path, payload))
    assert len(out) == 2


def test_dict_mapping_synthesizes_beat_id(tmp_path):
    payload = {"CH5-E9-B1": {"chapter": 5, "event": "某事件",
                              "info_delta": "新信息"}}
    out = validate_beats(_write(tmp_path, payload))
    assert out[0]["beat_id"] == "CH5-E9-B1"


def test_missing_beat_id_raises(tmp_path):
    bad = [{"chapter": 1, "event": "某事件", "info_delta": "新信息"}]
    with pytest.raises(BeatSchemaError):
        validate_beats(_write(tmp_path, bad))
