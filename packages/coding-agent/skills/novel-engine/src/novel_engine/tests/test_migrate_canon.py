"""提交 B — `migrate-canon` + `unverify` 子命令（B3 的 ①–⑤ 断言，确定性、无 LLM）。

场景：canon（style_bible 文风操作层）在 N 章已提交后变更。`CondensedPipeline`
构造器在此态必然先 raise "canon/config changed"（runner.py L84-86），所以
迁移走裸 `Store` + `cmd_migrate_canon`（元数据级：旧 canon 快照 +
previous_identity + 重写 identity），`unverify`/`mark-verified` 对称追加
`verification_history` 审计记录（unverify→verify 对可在一个列表内配对）。

断言（设计文档 B3）：
① 迁移后 `CondensedPipeline` 初始化不 raise；
② 3 章 fixture 的 `store.prefix()` 重算一致、verify 链（verify_export）过；
③ 快照文件含旧 canon 全文且 `previous_identity_<old>` 可读回；
④ 篡改 `ProductionConfig` 预算字段后迁移拒绝；
⑤ unverify → 重盖章对称追加 `verification_history`（两条记录、顺序与 schema）。
"""
import json
import tempfile
from dataclasses import asdict, replace
from pathlib import Path

import pytest

from novel_engine.condensed.contracts import ProductionConfig
from novel_engine.condensed.export import export_chapter, verify_export
from novel_engine.condensed.mark_verified import mark_verified
from novel_engine.condensed.runner import (CondensedPipeline, cmd_migrate_canon,
                                           cmd_unverify, load_canon)
from novel_engine.condensed.store import Store
from novel_engine.tests.test_condensed_production import committed

SOURCE = Path(__file__).resolve().parents[1]
FAKE_OLD_HASH = "0" * 64
PASS_REPORT = {"blocking": [], "pass": True, "verdict": "PASS", "han": 4210}


@pytest.fixture
def tmp_path():
    """Workspace-local writable dir: the pytest AppData basetemp is sandbox-blocked."""
    base = SOURCE / ".test_tmp"
    base.mkdir(exist_ok=True)
    return Path(tempfile.mkdtemp(prefix="migrate_test_", dir=base))


def _three_chapter_root(tmp_path):
    """3-chapter committed + exported output root (synthetic, no LLM)."""
    out = tmp_path / "root"
    pipeline = CondensedPipeline(SOURCE, out)
    store = pipeline.store
    for n in (1, 2, 3):
        committed(store, n)
        export_chapter(store, n, load_canon(SOURCE), ProductionConfig())
    pipeline.close()
    return out

def test_migrate_cannot_run_when_head_is_zero(tmp_path):
    out = tmp_path / "empty"
    out.mkdir()
    store = Store(out)
    store.metadata("identity", {"schema": 1, "config": None, "canon_hash": FAKE_OLD_HASH})
    with pytest.raises(ValueError, match="head > 0"):
        cmd_migrate_canon(store, SOURCE, out)
    store.close()


def test_migrate_rejects_budget_change(tmp_path):
    """④: a tampered ProductionConfig budget field on the stored identity refuses."""
    out = _three_chapter_root(tmp_path)
    store = Store(out)
    identity = store.metadata("identity")
    identity["canon_hash"] = FAKE_OLD_HASH
    identity["config"] = asdict(replace(ProductionConfig(), max_calls_per_operation=99))
    store.metadata("identity", identity)
    with pytest.raises(ValueError, match="budgets changed"):
        cmd_migrate_canon(store, SOURCE, out)
    store.close()


def test_migrate_snapshot_previous_identity_and_pipeline_init(tmp_path):
    """①③: pre-migration the constructor refuses; the command rewrites identity;
    post-migration the constructor passes again; the old canon + old identity
    survive as readable records."""
    out = _three_chapter_root(tmp_path)
    store = Store(out)
    identity = store.metadata("identity")
    old_canon_doc = json.loads((out / "canon.json").read_text(encoding="utf-8"))
    identity["canon_hash"] = FAKE_OLD_HASH
    store.metadata("identity", identity)

    # Pre-migration state: canon changed under N committed chapters -> the
    # pipeline constructor MUST refuse (exactly why the command exists).
    with pytest.raises(ValueError, match="canon/config changed"):
        CondensedPipeline(SOURCE, out)

    result = cmd_migrate_canon(store, SOURCE, out)
    assert result["old_canon_hash"] == FAKE_OLD_HASH
    assert result["new_canon_hash"] == load_canon(SOURCE)["hash"]

    # ③: snapshot carries the full OLD canon doc; previous_identity_<old> reads back.
    snapshot = json.loads((out / "audit" / "canon" / f"{FAKE_OLD_HASH}.json").read_text(encoding="utf-8"))
    assert snapshot == old_canon_doc
    assert snapshot["style"]  # old style_bible full text inside the snapshot
    assert store.metadata("previous_identity_" + FAKE_OLD_HASH) == identity

    # ②: chapter chain integrity is untouched by the metadata migration.
    assert store.prefix() == 3
    for n in (1, 2, 3):
        manifest = verify_export(out / "expansion" / f"chapter_{n:04d}")
        assert manifest["chapter"] == n
    store.close()

    # ①: post-migration, the pipeline constructor no longer raises.
    pipeline = CondensedPipeline(SOURCE, out)
    pipeline.close()


def test_unverify_restamp_symmetric_history(tmp_path):
    """⑤: unverify → re-stamp appends matching records to verification_history."""
    out = _three_chapter_root(tmp_path)
    pkg = out / "expansion" / "chapter_0001"
    report = out / "accept_report.json"
    report.write_text(json.dumps(PASS_REPORT, ensure_ascii=False), encoding="utf-8")
    store = Store(out)

    # Rejection path unchanged: a second stamp without unverify MUST refuse.
    mark_verified(pkg, report)
    manifest = json.loads((pkg / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["verification_history"] and manifest["verification_history"][0]["action"] == "verify"
    with pytest.raises(ValueError, match="already marked verified"):
        mark_verified(pkg, report)

    # unverify flips the state and appends the unverify record.
    cmd_unverify(store, out, 1, "redraft")
    manifest = json.loads((pkg / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["external_expansion_verified"] is False
    assert [r["action"] for r in manifest["verification_history"]] == ["verify", "unverify"]
    for rec in manifest["verification_history"]:
        assert set(rec) == {"at", "action", "reason", "verification_sha256"}
    assert manifest["verification_history"][1]["reason"] == "redraft"

    # re-stamp: the verify record re-appears, paired with the unverify record.
    mark_verified(pkg, report, reason="restamp")
    manifest = json.loads((pkg / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["external_expansion_verified"] is True
    assert [r["action"] for r in manifest["verification_history"]] == ["verify", "unverify", "verify"]
    assert manifest["verification_history"][2]["reason"] == "restamp"
    store.close()
