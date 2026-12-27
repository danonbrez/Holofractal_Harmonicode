#!/usr/bin/env python3
"""Read-only Pass205 bridge succession identity probe, never an admission gate.

Validates exact Git identities and ancestry against a proposed (unauthorized)
contract; records blockers even when identities match. Does not grant core
succession, replace Pass206 I118/I119, or operate native services.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess

SCHEMA = "HHS_PR914_PASS205_BRIDGE_SUCCESSION_OBSERVATION_V1"
CONTRACT = Path("contracts/architecture/HHS_PR914_PASS205_BRIDGE_SUCCESSION_CANDIDATE_V1.json")
OID = re.compile(r"^[0-9a-f]{40}$")


def git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", "--no-replace-objects", "-C", str(root), *args], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError("PASS205_GIT_IDENTITY_UNAVAILABLE:" + result.stderr[:180])
    return result.stdout.strip()


def observe(root: Path, record: dict) -> dict:
    path = record["canonical_bridge_path"]
    fields = (
        ("grounding_baseline_commit", "baseline_bridge_blob"),
        ("sealed_predecessor_commit", "sealed_bridge_blob"),
        ("approved_repair_merge_commit", "approved_merge_bridge_blob"),
    )
    reasons: list[str] = []
    identities = {}
    for commit_key, blob_key in fields:
        commit = record[commit_key]
        expected = record[blob_key]
        if not OID.fullmatch(commit) or not OID.fullmatch(expected):
            raise ValueError("PASS205_INVALID_RECORD_IDENTITY")
        actual = git(root, "rev-parse", f"{commit}:{path}")
        identities[blob_key] = {"commit": commit, "expected": expected,
                                "actual": actual, "matches": actual == expected}
        if actual != expected:
            reasons.append("PASS205_HISTORICAL_BRIDGE_IDENTITY_MISMATCH:" + blob_key)
    proposed = record["proposed_bridge_blob"]
    if not OID.fullmatch(proposed):
        raise ValueError("PASS205_INVALID_PROPOSED_BLOB")
    # The unapproved proposal is retained at its immutable historical commit.
    archived = git(root, "rev-parse", record["diagnostic_head"] + ":" + path)
    identities["archived_proposed_bridge_blob"] = {
        "commit": record["diagnostic_head"], "expected": proposed,
        "actual": archived, "matches": archived == proposed,
    }
    if archived != proposed:
        reasons.append("PASS205_ARCHIVED_BRIDGE_CANDIDATE_IDENTITY_MISMATCH")
    restoration = record.get("restoration") or {}
    expected_current = restoration.get("expected_restored_blob", proposed)
    actual = git(root, "rev-parse", "HEAD:" + path)
    identities["current_bridge_blob"] = {
        "expected": expected_current, "actual": actual,
        "matches": actual == expected_current,
    }
    if actual != expected_current:
        reasons.append("PASS205_CURRENT_BRIDGE_NOT_FROZEN_BLOB"
                       if restoration else "PASS205_CURRENT_BRIDGE_NOT_PROPOSED_BLOB")
    ancestor = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(root), "merge-base", "--is-ancestor",
         record["approved_repair_merge_commit"], "HEAD"], capture_output=True
    )
    if ancestor.returncode not in (0, 1):
        raise RuntimeError("PASS205_REPAIR_LINEAGE_UNAVAILABLE")
    if ancestor.returncode:
        reasons.append("PASS205_APPROVED_REPAIR_NOT_ANCESTRAL")
    authorization = record["authorization"]
    if authorization.get("separate_authorizing_record_present") is not True:
        reasons.append("PASS205_BRIDGE_SUCCESSION_NOT_AUTHORIZED")
    if record.get("full_live_enforcement_json_published") is not True:
        reasons.append("PASS205_FULL_ENFORCEMENT_DIAGNOSTIC_MISSING")
    if record.get("reported_reasons_exhaustive") is not True:
        reasons.append("PASS205_EMITTED_REASONS_NOT_FULLY_CAPTURED")
    # No proof-family may be inferred from a proposal. Existing Pass206
    # enforcement and its I118/I119 membranes remain the binding acceptance.
    reasons.append("PASS205_P206_EXACT_HEAD_ACCEPTANCE_INCOMPLETE")
    return {
        "schema": SCHEMA, "candidate_contract_schema": record["schema"],
        "head": git(root, "rev-parse", "HEAD"),
        "bridge_path": path,
        "identities": identities,
        "approved_repair_ancestral": ancestor.returncode == 0,
        "historic_identities_exact": all(row["matches"] for row in identities.values()),
        "restoration_observed": bool(restoration and actual == expected_current),
        "archived_successor_not_applied": bool(restoration and actual != proposed),
        "authorization_observed": False,
        "pass206_membrane_bypassed": False,
        "promotion_authorized": False,
        "blockers": sorted(set(reasons)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, default=Path.cwd())
    parser.add_argument("--contract", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = args.repository.resolve()
    record = json.loads((args.contract or root / CONTRACT).read_text(encoding="utf-8"))
    if record.get("schema") != "HHS_PR914_PASS205_BRIDGE_SUCCESSION_CANDIDATE_V1":
        raise ValueError("PASS205_BRIDGE_SUCCESSION_CONTRACT_MISMATCH")
    receipt = observe(root, record)
    rendered = json.dumps(receipt, sort_keys=True, indent=2) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    raise SystemExit(1 if receipt["blockers"] else 0)


if __name__ == "__main__":
    main()
