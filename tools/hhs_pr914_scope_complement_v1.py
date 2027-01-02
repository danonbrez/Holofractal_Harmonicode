#!/usr/bin/env python3
"""PR914 operation-local Git-tree mutation/complement evidence (not release authority).

Compares complete committed Git trees, including blobs, executable modes,
symlinks, and gitlinks. The caller supplies explicit path-level attention,
activation, and authorization domains; this tool does not grant authorization.
History/receipt claims are recorded but never exempt changes without independent admission.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

OID = re.compile(r"^[0-9a-f]{40,64}$")
STATUS = "HHS_PR914_SCOPE_COMPLEMENT_OBSERVATION_V1"


class ScopeError(ValueError):
    pass


def _git(repo: Path, *args: str) -> bytes:
    p = subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *args], capture_output=True)
    if p.returncode:
        raise ScopeError("SCOPE_GIT_COLLECTION_FAILED: " + p.stderr.decode("utf-8", "replace")[:500])
    return p.stdout


def _sha(repo: Path, ref: str) -> str:
    result = _git(repo, "rev-parse", "--verify", f"{ref}^{{commit}}").decode("ascii").strip()
    if not OID.fullmatch(result):
        raise ScopeError("SCOPE_COMMIT_IDENTITY_INVALID")
    return result


def _parents(repo: Path, sha: str) -> list[str]:
    fields = _git(repo, "rev-list", "--parents", "-n", "1", sha).decode("ascii").strip().split()
    if not fields or fields[0] != sha or any(not OID.fullmatch(p) for p in fields):
        raise ScopeError("SCOPE_PARENT_GRAPH_INVALID")
    if len(set(fields[1:])) != len(fields[1:]):
        raise ScopeError("SCOPE_PARENT_GRAPH_DUPLICATE")
    return fields[1:]


def _tree(repo: Path, sha: str) -> tuple[str, dict[str, dict]]:
    tree_oid = _git(repo, "rev-parse", f"{sha}^{{tree}}").decode("ascii").strip()
    if not OID.fullmatch(tree_oid):
        raise ScopeError("SCOPE_TREE_IDENTITY_INVALID")
    records = {}
    # -z preserves tabs, newlines, non-ASCII and Git-quoted special paths.
    for record in _git(repo, "ls-tree", "-rz", "--full-tree", sha).split(b"\0"):
        if not record:
            continue
        try:
            header, name = record.split(b"\t", 1)
            mode, kind, oid = header.decode("ascii").split(" ")
            # surrogateescape is a reversible representation of arbitrary Git path bytes.
            path = name.decode("utf-8", "surrogateescape")
        except (ValueError, UnicodeDecodeError) as exc:
            raise ScopeError("SCOPE_TREE_RECORD_MALFORMED") from exc
        if path in records or kind not in {"blob", "commit"} or not OID.fullmatch(oid):
            raise ScopeError("SCOPE_TREE_RECORD_INVALID")
        records[path] = {"mode": mode, "type": kind, "oid": oid}
    return tree_oid, records


def _paths(value: object, field: str) -> set[str]:
    if not isinstance(value, list):
        raise ScopeError("SCOPE_DOMAIN_INVALID:" + field)
    if any(not isinstance(x, str) or not x or "\0" in x for x in value):
        raise ScopeError("SCOPE_DOMAIN_INVALID:" + field)
    if len(set(value)) != len(value):
        raise ScopeError("SCOPE_DOMAIN_DUPLICATE:" + field)
    return set(value)


def evaluate(repo: Path, operation: dict) -> dict:
    if not isinstance(operation, dict) or not isinstance(operation.get("operation_id"), str) or not operation["operation_id"]:
        raise ScopeError("SCOPE_OPERATION_ID_REQUIRED")
    before = _sha(repo, operation["before_commit"])
    after = _sha(repo, operation["after_commit"])
    parents = _parents(repo, after)
    before_tree, old = _tree(repo, before)
    after_tree, new = _tree(repo, after)
    attention = _paths(operation.get("attention_scope_A_t"), "attention")
    authorized = _paths(operation.get("authorized_free_parameters_Theta_auth_t"), "authorization")
    activated = _paths(operation.get("activated_parameters_Theta_act_t"), "activation")
    expected_eff = _paths(operation.get("effective_mutable_scope_Theta_eff_t"), "effective")
    if not activated <= attention:
        raise ScopeError("SCOPE_ATTENTION_AUTHORITY_CONFLATED")
    effective = activated & authorized
    if effective != expected_eff:
        raise ScopeError("SCOPE_EFFECTIVE_MUTATION_UNDECLARED")
    history_paths = _paths(operation.get("append_only_history_receipt_paths"), "history")
    if history_paths & effective:
        raise ScopeError("SCOPE_HISTORY_MUTATION_DOMAIN_OVERLAP")
    # None of the present-tree scope domains can be interpreted as an implicit glob.
    all_paths = set(old) | set(new)
    if not (attention | authorized | activated | history_paths) <= all_paths:
        raise ScopeError("SCOPE_DOMAIN_HAS_UNKNOWN_PATH")
    changes = []
    complement = []
    blocked = []
    history_changes = []
    if before not in parents:
        blocked.append("SCOPE_OPERATION_PARENT_MISMATCH")
    if len(parents) > 1:
        # Observation of each edge does not itself establish full-resolution
        # recovery of the ordered histories and transformation payload.
        blocked.append("SCOPE_MULTI_PARENT_RECOVERY_UNVERIFIED")

    # Every merge parent is independently compared to the exact resulting tree.
    # The ordinary operation fields remain the requested before->after edge.
    # An unobserved parent can never be silently treated as identical.
    parent_observations = []
    for index, parent_sha in enumerate(parents):
        parent_tree, parent_entries = _tree(repo, parent_sha)
        edge_changes = []
        edge_complement = []
        edge_history = []
        edge_paths = set(parent_entries) | set(new)
        edge_blockers = []
        for name in sorted(edge_paths):
            prior, later = parent_entries.get(name), new.get(name)
            identical = prior == later
            record = {"path": name, "before": prior, "after": later}
            if name in history_paths:
                if prior is not None or later is None:
                    edge_blockers.append("SCOPE_HISTORY_APPEND_ONLY_VIOLATION")
                if not identical:
                    edge_history.append(record)
                    edge_blockers.append("SCOPE_HISTORY_DESIGNATION_UNVERIFIED")
            if name not in effective:
                edge_complement.append({**record, "identical": identical})
                if not identical:
                    edge_blockers.append("SCOPE_COMPLEMENT_MUTATED")
            if not identical:
                edge_changes.append({**record, "in_effective_scope": name in effective})
        edge_blockers = sorted(set(edge_blockers))
        blocked.extend(edge_blockers)
        parent_observations.append({
            "parent_order_index": index,
            "parent_commit": parent_sha,
            "parent_tree": parent_tree,
            "path_universe_count": len(edge_paths),
            "before_path_count": len(parent_entries),
            "after_path_count": len(new),
            "complement_manifest": edge_complement,
            "mutation_support": edge_changes,
            "append_only_history_changes": edge_history,
            "blockers": edge_blockers,
        })

    # Preserve the explicitly requested edge evidence even for incorrect,
    # non-parent before commits so mismatched history can be diagnosed.
    for name in sorted(all_paths):
        prior, later = old.get(name), new.get(name)
        identical = prior == later
        record = {"path": name, "before": prior, "after": later}
        if name in history_paths:
            if prior is not None or later is None:
                blocked.append("SCOPE_HISTORY_APPEND_ONLY_VIOLATION")
            if not identical:
                history_changes.append(record)
                blocked.append("SCOPE_HISTORY_DESIGNATION_UNVERIFIED")
        if name not in effective:
            complement.append({**record, "identical": identical})
            if not identical:
                blocked.append("SCOPE_COMPLEMENT_MUTATED")
        if not identical:
            changes.append({**record, "in_effective_scope": name in effective})
    if not isinstance(operation.get("scope_authority_reference"), str) or not operation["scope_authority_reference"]:
        blocked.append("SCOPE_AUTHORITY_REFERENCE_MISSING")
    # Declared provenance != independently verified authorization or recovery.
    blocked = sorted(set(blocked))
    result = {
        "schema": STATUS,
        "operation_id": operation["operation_id"],
        "before_commit": before, "after_commit": after,
        "after_parent_commits_ordered": parents,
        "before_is_direct_parent": before in parents,
        "ordered_parent_observations": parent_observations,
        "all_parent_tree_edges_observed": len(parent_observations) == len(parents) and bool(parents),
        "before_tree": before_tree, "after_tree": after_tree,
        "attention_scope_A_t": sorted(attention),
        "authorized_free_parameters_Theta_auth_t": sorted(authorized),
        "activated_parameters_Theta_act_t": sorted(activated),
        "effective_mutable_scope_Theta_eff_t": sorted(effective),
        "scope_authority_reference": operation.get("scope_authority_reference"),
        "path_universe_count": len(all_paths),
        "before_path_count": len(old), "after_path_count": len(new),
        "complement_manifest": complement,
        "mutation_support": changes,
        "append_only_history_changes": history_changes,
        "history_designation_independently_verified": False,
        "blockers": blocked,
        "scope_complement_observed": not blocked,
        "authorization_independently_verified": False,
        "full_resolution_recovery_verified": False,
        "g1_complete": False, "g2_complete": False,
        "candidate_composed": False,
        "promotion_authorized": False,
    }
    canonical = json.dumps(result, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    result["observation_sha256"] = hashlib.sha256(canonical).hexdigest()
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, default=Path.cwd())
    parser.add_argument("--operation", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    op = json.loads(args.operation.read_text(encoding="utf-8"))
    result = evaluate(args.repository, op)
    output = json.dumps(result, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")
    if result["blockers"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
