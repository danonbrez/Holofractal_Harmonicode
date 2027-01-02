#!/usr/bin/env python3
"""Record the COMPLETE live Pass206 enforcement decision; never authorize admission.

Observational only: this collector calls the repository's existing Pass206
enforcement source, preserves its entire returned decision, binds the Git
checkout and pull-request source head, and emits a durable diagnostic. It does
not modify the decision, frozen blobs, Pass219 membranes, or native authorities.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from typing import Any, Mapping

OID = re.compile(r"^[0-9a-f]{40}$")
BRIDGE = "hhs_python/runtime/hhs_pass205_continuation_bridge.py"
SCHEMA = "HHS_PR914_PASS206_LIVE_ENFORCEMENT_RECEIPT_V1"


def _git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(root), *args],
        capture_output=True, text=True, check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError("PASS206_RECEIPT_GIT_IDENTITY_UNAVAILABLE:" +
                           proc.stderr.strip()[:240])
    return proc.stdout.strip()


def capture(
    root: Path,
    decision: Mapping[str, Any],
    *,
    pull_request_head: str | None = None,
    workflow_run_id: str | None = None,
) -> dict[str, Any]:
    """Copy exact live decision without interpreting any reason as authorized."""
    if decision.get("schema") != "HHS_PASS_206_CUMULATIVE_ENFORCEMENT_DECISION_V1":
        raise ValueError("PASS206_RECEIPT_SOURCE_SCHEMA_MISMATCH")
    if not isinstance(decision.get("checks"), list) or not isinstance(decision.get("reasons"), list):
        raise ValueError("PASS206_RECEIPT_SOURCE_DECISION_INCOMPLETE")
    tested_commit = _git(root, "rev-parse", "HEAD")
    source_head = pull_request_head or tested_commit
    if not OID.fullmatch(source_head) or not OID.fullmatch(tested_commit):
        raise ValueError("PASS206_RECEIPT_INVALID_COMMIT_IDENTITY")
    ancestor_status = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(root), "merge-base", "--is-ancestor",
         source_head, tested_commit],
        capture_output=True, check=False,
    ).returncode
    if ancestor_status not in (0, 1):
        raise RuntimeError("PASS206_RECEIPT_CANNOT_VERIFY_SOURCE_HEAD")
    source = {
        "tested_checkout_commit": tested_commit,
        "pr_source_head": source_head,
        "pr_source_ancestral_to_tested_checkout": ancestor_status == 0,
        "tested_checkout_bridge_blob": _git(root, "rev-parse", "HEAD:" + BRIDGE),
        "source_head_bridge_blob": _git(root, "rev-parse", source_head + ":" + BRIDGE),
    }
    full = json.loads(json.dumps(decision))
    canonical = json.dumps(full, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return {
        "schema": SCHEMA,
        "source": source,
        "workflow_run_id": workflow_run_id or None,
        "source_decision_sha256": hashlib.sha256(canonical).hexdigest(),
        "source_decision_complete": True,
        "source_decision": full,
        "membrane_execution_result": "SEPARATELY_REQUIRED",
        "source_head_binding_ok": ancestor_status == 0,
        "pass206_enforcement_ok": full.get("ok") is True,
        "successor_authorization_granted": False,
        "candidate_promotion_authorized": False,
        "main_merge_authorized": False,
        "production_deployment_authorized": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pr-head", default=os.environ.get("HHS_PR_SOURCE_HEAD", ""))
    parser.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID", ""))
    args = parser.parse_args()
    root = args.repository.resolve()
    # The existing cumulative membrane remains the authority.
    from hhs_runtime.hhs_pass206_cumulative_enforcement_v1 import validate_pass206_enforcement
    result = capture(root, validate_pass206_enforcement(),
                     pull_request_head=args.pr_head or None,
                     workflow_run_id=args.run_id or None)
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(result, sort_keys=True, indent=2) + "\n"
    output.write_text(content, encoding="utf-8")
    print(content, end="")


if __name__ == "__main__":
    main()
