#!/usr/bin/env python3
"""Exact Git/AST scope evidence for proposed Pass205 bridge succession.

Observational only. The recorded candidate must retain all top-level declarations,
ctypes ABI layouts and function signatures outside the exact proposed build/load
repair. A passing scope observation is NEVER Pass206 successor authorization.
"""
from __future__ import annotations

import argparse
import ast
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from typing import Any

SCHEMA = "HHS_PR914_PASS205_BRIDGE_SCOPE_ATTESTATION_V1"
CONTRACT_PATH = Path("contracts/architecture/HHS_PR914_PASS205_BRIDGE_SUCCESSION_CANDIDATE_V1.json")
REPAIR_FUNCTIONS = frozenset(("build_native_library", "_load_library"))
OID = re.compile(r"^[0-9a-f]{40}$")


def _git(root: Path, *args: str) -> str:
    cmd = subprocess.run(["git", "--no-replace-objects", "-C", str(root), *args], capture_output=True,
                         text=True, check=False)
    if cmd.returncode:
        raise RuntimeError("PASS205_SCOPE_GIT_UNAVAILABLE:" + cmd.stderr[:240])
    # git show supplies the exact text bytes, including the terminal newline.
    # rev-parse and other line commands need their framing whitespace stripped.
    return cmd.stdout if args and args[0] == "show" else cmd.stdout.strip()


def _node_key(node: ast.AST) -> str:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return type(node).__name__ + ":" + node.name
    if isinstance(node, ast.Import):
        return "Import:" + ",".join(a.name for a in node.names)
    if isinstance(node, ast.ImportFrom):
        return "ImportFrom:" + str(node.module) + ":" + ",".join(a.name for a in node.names)
    if isinstance(node, ast.Assign):
        return "Assign:" + ",".join(ast.dump(t, include_attributes=False)
                                    for t in node.targets)
    return type(node).__name__


def compare_sources(frozen: str, proposed: str) -> dict[str, Any]:
    old_tree, new_tree = ast.parse(frozen), ast.parse(proposed)
    old_nodes, new_nodes = old_tree.body, new_tree.body
    old_keys = [_node_key(node) for node in old_nodes]
    new_keys = [_node_key(node) for node in new_nodes]
    reasons: list[str] = []
    if old_keys != new_keys:
        reasons.append("PASS205_BRIDGE_TOP_LEVEL_DECLARATIONS_CHANGED")

    changed: list[str] = []
    signatures: dict[str, dict[str, Any]] = {}
    for old, new in zip(old_nodes, new_nodes):
        key = _node_key(old)
        if _node_key(new) != key:
            reasons.append("PASS205_BRIDGE_TOP_LEVEL_ORDER_CHANGED")
            continue
        if ast.dump(old, include_attributes=False) == ast.dump(new, include_attributes=False):
            continue
        changed.append(key)
        if not isinstance(old, ast.FunctionDef) or not isinstance(new, ast.FunctionDef):
            reasons.append("PASS205_BRIDGE_NONFUNCTION_DECLARATION_CHANGED:" + key)
            continue
        if old.name not in REPAIR_FUNCTIONS:
            reasons.append("PASS205_BRIDGE_UNAPPROVED_FUNCTION_CHANGE:" + key)
            continue
        old_signature = ast.dump(old.args, include_attributes=False)
        new_signature = ast.dump(new.args, include_attributes=False)
        signatures[old.name] = {"unchanged": old_signature == new_signature}
        if old_signature != new_signature:
            reasons.append("PASS205_BRIDGE_CALL_SIGNATURE_CHANGED:" + old.name)

    if len(old_nodes) != len(new_nodes):
        reasons.append("PASS205_BRIDGE_DECLARATION_CARDINALITY_CHANGED")
    if {name.split(":", 1)[1] for name in changed
        if name.startswith("FunctionDef:")} != REPAIR_FUNCTIONS:
        reasons.append("PASS205_BRIDGE_REPAIR_SCOPE_UNEXPECTED")

    old_load = next((n for n in old_nodes if isinstance(n, ast.FunctionDef)
                     and n.name == "_load_library"), None)
    new_load = next((n for n in new_nodes if isinstance(n, ast.FunctionDef)
                     and n.name == "_load_library"), None)
    old_build = next((n for n in old_nodes if isinstance(n, ast.FunctionDef)
                      and n.name == "build_native_library"), None)
    new_build = next((n for n in new_nodes if isinstance(n, ast.FunctionDef)
                      and n.name == "build_native_library"), None)

    if None in (old_load, new_load, old_build, new_build):
        reasons.append("PASS205_BRIDGE_REQUIRED_FUNCTION_MISSING")
    else:
        old_build_src = ast.get_source_segment(frozen, old_build) or ""
        new_build_src = ast.get_source_segment(proposed, new_build) or ""
        old_load_src = ast.get_source_segment(frozen, old_load) or ""
        new_load_src = ast.get_source_segment(proposed, new_load) or ""
        if '"-lcrypto"' not in new_build_src or '"-lcrypto"' in old_build_src:
            reasons.append("PASS205_BRIDGE_LIBCRYPTO_SCOPED_CHANGE_NOT_PRESENT")
        if "ensure_pass205_native_freshness" not in new_load_src:
            reasons.append("PASS205_BRIDGE_FRESHNESS_PRELOAD_NOT_PRESENT")
        if "HHS_DISABLE_PASS205_C_AUTOBUILD" not in old_load_src or "HHS_DISABLE_PASS205_C_AUTOBUILD" not in new_load_src:
            reasons.append("PASS205_BRIDGE_AUTOBUILD_DISABLE_BOUNDARY_MISSING")
        if "ctypes.CDLL" not in old_load_src or "ctypes.CDLL" not in new_load_src:
            reasons.append("PASS205_BRIDGE_NATIVE_LOADER_BOUNDARY_MISSING")

    old_lines = frozen.splitlines(keepends=True)
    new_lines = proposed.splitlines(keepends=True)
    matcher = difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False)
    hunks = [{
        "original_start_line": a + 1,
        "original_end_line": b,
        "proposed_start_line": c + 1,
        "proposed_end_line": d,
        "removed_lines": b - a,
        "added_lines": d - c,
    } for tag, a, b, c, d in matcher.get_opcodes() if tag != "equal"]
    unified = "".join(difflib.unified_diff(
        old_lines, new_lines,
        fromfile="sealed/hhs_pass205_continuation_bridge.py",
        tofile="proposed/hhs_pass205_continuation_bridge.py",
    ))
    return {
        "scope_matches_proposal": not reasons,
        "original_line_count": len(old_lines),
        "proposed_line_count": len(new_lines),
        "original_top_level_declarations": len(old_nodes),
        "proposed_top_level_declarations": len(new_nodes),
        "changed_declarations": changed,
        "repair_function_signatures": signatures,
        "changed_hunks": hunks,
        "unified_patch": unified,
        "reasons": sorted(set(reasons)),
    }


def collect(root: Path, contract: dict[str, Any], *, source_head: str) -> dict[str, Any]:
    if contract.get("schema") != "HHS_PR914_PASS205_BRIDGE_SUCCESSION_CANDIDATE_V1":
        raise ValueError("PASS205_SCOPE_INVALID_CONTRACT")
    if not OID.fullmatch(source_head):
        raise ValueError("PASS205_SCOPE_INVALID_SOURCE_HEAD")
    frozen_ref = contract["sealed_predecessor_commit"]
    path = contract["canonical_bridge_path"]
    original_id = _git(root, "rev-parse", frozen_ref + ":" + path)
    # Candidate scope is evaluated at its preserved historical commit. The
    # active source head is now required to hold the exact frozen bridge.
    archived_candidate_ref = contract.get("diagnostic_head") or source_head
    proposed_id = _git(root, "rev-parse", archived_candidate_ref + ":" + path)
    source_head_id = _git(root, "rev-parse", source_head + ":" + path)
    checked_out_id = _git(root, "rev-parse", "HEAD:" + path)
    tested = _git(root, "rev-parse", "HEAD")
    original = _git(root, "show", frozen_ref + ":" + path)
    proposed = _git(root, "show", archived_candidate_ref + ":" + path)
    analysis = compare_sources(original, proposed)
    reasons = list(analysis["reasons"])
    if original_id != contract["sealed_bridge_blob"]:
        reasons.append("PASS205_SCOPE_SEALED_BLOB_IDENTITY_MISMATCH")
    if proposed_id != contract["proposed_bridge_blob"]:
        reasons.append("PASS205_SCOPE_PROPOSED_BLOB_IDENTITY_MISMATCH")
    restoration = contract.get("restoration") or {}
    expected_current = restoration.get("expected_restored_blob", proposed_id)
    if checked_out_id != expected_current:
        reasons.append("PASS205_SCOPE_TESTED_TREE_BRIDGE_NOT_FROZEN")
    if source_head_id != checked_out_id:
        reasons.append("PASS205_SCOPE_SOURCE_AND_TESTED_BRIDGE_DIFFER")
    rev = subprocess.run(["git", "--no-replace-objects", "-C", str(root), "merge-base", "--is-ancestor",
                          source_head, tested], capture_output=True, check=False)
    if rev.returncode not in (0, 1):
        raise RuntimeError("PASS205_SCOPE_SOURCE_HEAD_UNAVAILABLE")
    if rev.returncode:
        reasons.append("PASS205_SCOPE_TESTED_TREE_NOT_DESCENDANT_OF_SOURCE")
    return {
        "schema": SCHEMA,
        "sealed_predecessor": frozen_ref,
        "source_head": source_head,
        "tested_checkout": tested,
        "bridge_path": path,
        "sealed_blob": original_id,
        "proposed_blob": proposed_id,
        "archived_candidate_ref": archived_candidate_ref,
        "active_source_head_bridge_blob": source_head_id,
        "expected_active_bridge_blob": expected_current,
        "active_bridge_frozen": bool(restoration and checked_out_id == contract["sealed_bridge_blob"]),
        "tested_checkout_bridge_blob": checked_out_id,
        "frozen_source_sha256": hashlib.sha256(original.encode("utf-8")).hexdigest(),
        "proposed_source_sha256": hashlib.sha256(proposed.encode("utf-8")).hexdigest(),
        "scope_analysis": analysis,
        "identity_and_scope_ok": not reasons,
        "reasons": sorted(set(reasons)),
        "successor_approved": False,
        "pass206_membrane_overridden": False,
        "promotion_authorized": False,
        "main_merge_authorized": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, default=Path.cwd())
    parser.add_argument("--contract", type=Path)
    parser.add_argument("--pr-head", default=os.environ.get("HHS_PR_SOURCE_HEAD", ""))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.repository.resolve()
    record = json.loads((args.contract or root / CONTRACT_PATH).read_text(encoding="utf-8"))
    head = args.pr_head or _git(root, "rev-parse", "HEAD")
    result = collect(root, record, source_head=str(head))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "schema": SCHEMA,
        "identity_and_scope_ok": result["identity_and_scope_ok"],
        "sealed_blob": result["sealed_blob"],
        "proposed_blob": result["proposed_blob"],
        "changed_declarations": result["scope_analysis"]["changed_declarations"],
        "changed_hunks": result["scope_analysis"]["changed_hunks"],
        "reasons": result["reasons"],
        "successor_approved": False,
    }, sort_keys=True, indent=2))
    raise SystemExit(0 if result["identity_and_scope_ok"] else 1)


if __name__ == "__main__":
    main()
