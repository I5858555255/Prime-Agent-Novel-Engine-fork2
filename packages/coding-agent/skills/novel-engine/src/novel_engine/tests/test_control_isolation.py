# -*- coding: utf-8 -*-
"""提交 3.1：对照完整性——控制变量冻结断言（HC1 硬约束）。

测量方法 = 钉死 sha256 基线（非 git plumbing）：提交 1 实施前对冻结清单各文件
算 sha256 固化为本测试常量表。测试断言：
(a) 各文件 sha256 与基线一致（任一漂移 = 两根共用源码树配置漂移 = A/B 对照失效）；
(b) satisfaction.py 冻结标识符值（CLIMAX_MIN==4 / NON_CLIMAX_SAT_FLOOR=2 /
    SAT_RETRY_CAP=3 / SAT_VOLUME_TARGET=0.6，import 后断言值，非文件字节——
    新增常量允许，既有常量字节冻结）；
(c) load_canon 实算 canon_hash 前缀 = 6a8c2e81（6 份 bible + milestones 全量输入，
    CONTEST-1：硬约束原文 5 份，实读 load_canon 哈希 6 份——按 6 份 = 严格超集）。
每提交自检跑一次（提交 1/2/3 各跑）。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from novel_engine.condensed import satisfaction

_SRC = Path(__file__).resolve().parents[1]

# 提交 1 实施前固化的 sha256 基线（D:\AI\novel-condensed-3800-v2_freeze_baseline.json，
# 12 条目；registry.json 不入表——提交 2 合法修改它）。
# R3 cutover（2026-12-03，叙事一致性层根除 T6/T9）：旧根=pre-v3-canon
# (6a8c2e81)，源树 bible/registry 已演进——4 条冻结前缀重固化到 v3 字节，
# 其余 8 条文件 + satisfaction 4 标识符值不动；SEALED.md 记 cutover。
# R4 cutover（2026-12-09，千万字快节奏重映射前置）：quality_config.json
# token_cap 30000000→0（用户无 token 上限，真实限额=调用次数 7500/5h、
# 75000/周由 API 侧管；引擎 guard cap=0=不限额仅观测）——该条冻结前缀
# 重固化到 12-09 字节；其余 11 条不动。
# P1 cutover（2026-12-10，千万字快节奏 canon 一次性重映射 3800→2200）：
# 配角卡 C011-C024 入册 character_registry.json（bible_proposal_fast_v1 §B.3
# 登记纪律），该条冻结前缀重固化到 P1 字节（4760eabe…）；其余 11 条不动。
_FROZEN_SHA256 = {
    "config/quality_config.json": "52b2416c73279934",
    "config/arc_constraints.json": "629cb946a09dd94f",
    "config/gold_set_20.json": "af70151ac8daf4cd",
    "config/condensed_milestones.json": "104d376aa6e67a96",
    "config/planning/character_registry.json": "4760eabeaafc5afe",
    "bible/author_intent.md": "18127b69f7b593e7",
    "bible/character_bible.md": "3aa7389b3c7daf36",
    "bible/decision_rules.md": "c8982a8bd1b8f29c",
    "bible/ending_bible.md": "3fbeff6325cca97f",
    "bible/style_bible.md": "26175cc0da0c2130",
    "bible/world_bible.md": "d9fafa8fd02b73c1",
    "config/planning/plot_graph.json": "8c1fadd8a4fd51b4",
}


def test_frozen_files_sha256_match_baseline():
    """(a) 冻结清单 12 文件 sha256 与提交 1 前基线一致。"""
    for rel, prefix in _FROZEN_SHA256.items():
        p = _SRC / rel
        assert p.exists(), f"冻结文件缺失：{rel}"
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        assert sha.startswith(prefix), (
            f"对照根漂移：{rel} sha256={sha[:16]}… 基线前缀={prefix}"
            f"——两根共用源码树配置必须字节不变，A/B 对照方有效")


def test_satisfaction_frozen_identifier_values():
    """(b) satisfaction.py 既有常量按标识符值冻结（新增常量允许，既有值不变）。"""
    assert satisfaction.CLIMAX_MIN == 4
    assert satisfaction.NON_CLIMAX_SAT_FLOOR == 2
    assert satisfaction.SAT_RETRY_CAP == 3
    assert satisfaction.SAT_VOLUME_TARGET == 0.6


def test_load_canon_hash_prefix_stable():
    """(c) load_canon 实算 canon_hash 前缀 = 7de87833（R3 cutover 后 v3 canon，
    6 份 bible + milestones 全量输入）。旧基线 6a8c2e81 = pre-v3-canon，旧根
    封存不可 resume；CONTEST-1 记录在案（6 份 = 严格超集）。"""
    from novel_engine.condensed.runner import load_canon
    canon = load_canon(_SRC)
    assert canon["hash"].startswith("7de87833"), (
        f"canon hash 漂移：{canon['hash'][:16]}… ≠ 7de87833…（对照判官基准失效）")
