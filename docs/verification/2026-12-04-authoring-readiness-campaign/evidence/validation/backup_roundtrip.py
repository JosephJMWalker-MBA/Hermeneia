"""Back up a workspace holding an attached work with history, restore it elsewhere, compare.

Usage (Hermeneia's Python, Compositor exports set):
    python backup_roundtrip.py WORKSPACE_DB SCRATCH_DIR
Read-only on WORKSPACE_DB. Prints one JSON line per check and exits non-zero on any mismatch.
"""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

from hermeneia.authoring import service, store
from hermeneia.authoring.service import CompositorConfig
from hermeneia.workspace.export import export_workspace_bundle
from hermeneia.workspace.restore import restore_workspace

source, scratch = Path(sys.argv[1]), Path(sys.argv[2])
config = CompositorConfig.from_env()


def counts(db):
    conn = sqlite3.connect(db)
    try:
        return {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in store.AUTHORING_TABLES}
    finally:
        conn.close()


def view(db):
    state = service.projection(db, config=config)
    proofs = {p["id"]: hashlib.sha256(service.proof_pdf(db, p["id"])).hexdigest()
              for p in state["proofs"] if p["status"] == "verified"}
    return {
        "current": (state["current_version_ref"], state["current_version_label"]),
        "versions": state["versions"],
        "units": [(u["id"], u["text"]) for u in state["units"]],
        "proposals": [(p["id"], p["validation_status"]) for p in state["proposals"]],
        "outcomes": [(o["id"], o["status"], o["chain_index"]) for o in state["outcomes"]],
        "proof_state": state["proof_state"],
        "proof_pdf_sha256": proofs,
        "readiness": {k: v["ready"] for k, v in state["readiness"].items()},
        "history_verified": state["history_verified"],
    }


before_counts, before = counts(source), view(source)
bundle = scratch / "bundle"
manifest = export_workspace_bundle(source, bundle, generated_at="2026-12-05T00:00:00+00:00", workspace_id="validation")
restored = scratch / "restored" / "hermeneia.db"
restore_workspace(restored, bundle)
after_counts, after = counts(restored), view(restored)
verified = service.verify_history(restored, config=config)

checks = {
    "export_declares_capabilities": sorted(manifest["required_capabilities"]),
    "authoring_row_counts_equal": before_counts == after_counts,
    "counts": after_counts,
    "verified_proofs_restored_byte_identical": before["proof_pdf_sha256"] == after["proof_pdf_sha256"]
    and bool(after["proof_pdf_sha256"]),
    "history_replays_after_restore": verified["current_version_ref"] == before["current"][0],
}
for key in ("current", "versions", "units", "proposals", "outcomes", "proof_state", "readiness", "history_verified"):
    checks[f"{key}_equal"] = before[key] == after[key]
for key, value in checks.items():
    print(json.dumps({key: value}, ensure_ascii=False))
failed = [k for k, v in checks.items() if v is False]
print(json.dumps({"current": after["current"][1], "failed": failed}))
sys.exit(1 if failed else 0)
