#!/usr/bin/env python3
"""Read-only, full-ancestry Pass205 bridge Git trace for succession review.

Retains every commit in the Git difference from the sealed predecessor to
the source head, with ordered parents and exact bridge blobs. No frozen-core
successor is approved by this observation, even when all identities agree.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from typing import Any

SCHEMA = "HHS_PR914_PASS205_BRIDGE_ORDERED_HISTORY_V1"
CONTRACT = Path("contracts/architecture/HHS_PR914_PASS205_BRIDGE_SUCCESSION_CANDIDATE_V1.json")
OID = re.compile(r"^[0-9a-f]{40}$")


def _run(root: Path, *args: str, allow_missing: bool = False) -> str | None:
    proc = subprocess.run(["git", "--no-replace-objects", "-C", str(root), *args],
                          capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        if allow_missing and proc.returncode == 128:
            return None
        raise RuntimeError("PASS205_BRIDGE_HISTORY_GIT_FAILURE:" +
                           " ".join(args) + ":" + proc.stderr.strip()[:160])
    return proc.stdout.strip()


def _sha(root: Path, revision: str, path: str) -> str | None:
    blob = _run(root, "rev-parse", "--verify", revision + ":" + path,
                allow_missing=True)
    if blob is not None and not OID.fullmatch(blob):
        raise RuntimeError("PASS205_BRIDGE_HISTORY_INVALID_BLOB:" + revision)
    return blob


def collect(root: Path, *, baseline: str, source_head: str, path: str,
            expected_baseline_blob: str, expected_head_blob: str,
            tested_checkout_commit: str | None = None) -> dict[str, Any]:
    for oid in (baseline, source_head, expected_baseline_blob, expected_head_blob):
        if not OID.fullmatch(oid):
            raise ValueError("PASS205_BRIDGE_HISTORY_INVALID_OID")
    checkout = tested_checkout_commit or _run(root, "rev-parse", "HEAD")
    if not isinstance(checkout, str) or not OID.fullmatch(checkout):
        raise ValueError("PASS205_BRIDGE_HISTORY_INVALID_CHECKOUT_OID")
    if not path or path.startswith("/") or ".." in Path(path).parts:
        raise ValueError("PASS205_BRIDGE_HISTORY_INVALID_PATH")

    original = _sha(root, baseline, path)
    final = _sha(root, source_head, path)
    order = str(_run(root, "rev-list", "--reverse", "--topo-order",
                     baseline + ".." + source_head)).splitlines()
    records: list[dict[str, Any]] = []
    changes: list[dict[str, Any]] = []
    for oid in order:
        if not OID.fullmatch(oid):
            raise RuntimeError("PASS205_BRIDGE_HISTORY_INVALID_COMMIT")
        parents = str(_run(root, "show", "-s", "--format=%P", oid)).split()
        blob = _sha(root, oid, path)
        parent_blobs = [_sha(root, parent, path) for parent in parents]
        modified_against_parents = [
            parent for parent, previous in zip(parents, parent_blobs)
            if previous != blob
        ]
        entry = {
            "commit": oid,
            "ordered_parents": parents,
            "bridge_blob": blob,
            "parent_bridge_blobs": parent_blobs,
            "changed_from_parents": modified_against_parents,
        }
        records.append(entry)
        if modified_against_parents:
            changes.append(entry)
    check = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(root), "merge-base", "--is-ancestor",
         baseline, source_head], capture_output=True, check=False,
    )
    if check.returncode not in (0, 1):
        raise RuntimeError("PASS205_BRIDGE_HISTORY_ANCESTRY_UNAVAILABLE")
    tested = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(root), "merge-base", "--is-ancestor",
         source_head, checkout], capture_output=True, check=False,
    )
    if tested.returncode not in (0, 1):
        raise RuntimeError("PASS205_BRIDGE_HISTORY_TESTED_HEAD_UNAVAILABLE")
    blockers = []
    if original != expected_baseline_blob:
        blockers.append("PASS205_BRIDGE_SEALED_BLOB_MISMATCH")
    if final != expected_head_blob:
        blockers.append("PASS205_BRIDGE_PROPOSED_BLOB_MISMATCH")
    if check.returncode:
        blockers.append("PASS205_BRIDGE_SEALED_ANCESTRY_MISSING")
    if tested.returncode:
        blockers.append("PASS205_BRIDGE_TESTED_SOURCE_BINDING_MISSING")
    blockers.append("PASS205_BRIDGE_SUCCESSION_NOT_AUTHORIZED")
    return {
        "schema": SCHEMA,
        "sealed_predecessor": baseline,
        "source_head": source_head,
        "tested_checkout_commit": checkout,
        "bridge_path": path,
        "sealed_blob": original,
        "proposed_blob": final,
        "expected_sealed_blob": expected_baseline_blob,
        "expected_proposed_blob": expected_head_blob,
        "sealed_ancestor_of_source": check.returncode == 0,
        "source_ancestor_of_tested_checkout": tested.returncode == 0,
        "commit_count": len(records),
        "path_change_count": len(changes),
        "all_commit_ids_sha256": hashlib.sha256(
            json.dumps(order, separators=(",", ":")).encode("utf-8")
        ).hexdigest(),
        "ordered_commit_states": records,
        "bridge_change_events": changes,
        "core_succession_authorized": False,
        "membrane_approval_claimed": False,
        "candidate_promotion_authorized": False,
        "blockers": blockers,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, default=Path.cwd())
    parser.add_argument("--contract", type=Path)
    parser.add_argument("--pr-head", default=os.environ.get("HHS_PR_SOURCE_HEAD", ""))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.repository.resolve()
    contract = json.loads((args.contract or root / CONTRACT).read_text(encoding="utf-8"))
    if contract.get("schema") != "HHS_PR914_PASS205_BRIDGE_SUCCESSION_CANDIDATE_V1":
        raise ValueError("PASS205_BRIDGE_HISTORY_UNTRUSTED_CONTRACT_SCHEMA")
    head = args.pr_head or _run(root, "rev-parse", "HEAD")
    result = collect(
        root,
        baseline=contract["sealed_predecessor_commit"],
        source_head=str(head),
        path=contract["canonical_bridge_path"],
        expected_baseline_blob=contract["sealed_bridge_blob"],
        expected_head_blob=(contract.get("restoration") or {}).get("expected_restored_blob", contract["proposed_bridge_blob"]),
    )
    restoration = contract.get("restoration") or {}
    if restoration:
        archived = _sha(root, contract["diagnostic_head"], contract["canonical_bridge_path"])
        result["archived_candidate_head"] = contract["diagnostic_head"]
        result["archived_candidate_bridge_blob"] = archived
        result["archived_candidate_identity_ok"] = archived == contract["proposed_bridge_blob"]
        result["restored_frozen_bridge_identity_ok"] = (
            result["proposed_blob"] == restoration["expected_restored_blob"]
        )
        if not result["archived_candidate_identity_ok"]:
            result["blockers"].append("PASS205_ARCHIVED_CANDIDATE_BLOB_DRIFT")
        if not result["restored_frozen_bridge_identity_ok"]:
            result["blockers"].append("PASS205_FROZEN_BRIDGE_RESTORATION_DRIFT")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(result, sort_keys=True, indent=2) + "\n"
    args.output.write_text(serialized, encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items()
                      if k not in ("ordered_commit_states", "bridge_change_events")},
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
