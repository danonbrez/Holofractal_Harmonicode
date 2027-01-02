#!/usr/bin/env python3
"""PR914 independent clean-store reconstruction from a supplied retained bundle.

Does not produce the bundle, declare external storage durable, or authorize any
operation. Requires matching exact-source and reconstructed historical receipts.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

MODULE = Path(__file__).with_name("hhs_pr914_git_state_recovery_v1.py")
spec = importlib.util.spec_from_file_location("pr914_git_recovery", MODULE)
if spec is None or spec.loader is None:
    raise RuntimeError("RECOVERY_MODULE_UNAVAILABLE")
recovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recovery)


def _run(*args: str) -> bytes:
    result = subprocess.run((args[0], "--no-replace-objects", *args[1:]), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        raise recovery.RecoveryError("RECOVERY_BUNDLE_RECONSTRUCTION_FAILED:" +
                                     result.stderr.decode("utf-8", "replace")[:300])
    return result.stdout


def _bundle_sha256(bundle: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    count = 0
    with bundle.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
            count += len(chunk)
    return digest.hexdigest(), count


def reconstruct(source_repo: Path, bundle: Path, head: str,
                expected_bundle_sha256: str) -> dict:
    source_repo = source_repo.resolve(strict=True)
    bundle = bundle.resolve(strict=True)
    if not bundle.is_file():
        raise recovery.RecoveryError("RECOVERY_RETAINED_BUNDLE_NOT_FILE")
    if (not isinstance(expected_bundle_sha256, str)
            or len(expected_bundle_sha256) != 64
            or any(c not in "0123456789abcdef" for c in expected_bundle_sha256)):
        raise recovery.RecoveryError("RECOVERY_EXPECTED_BUNDLE_SHA256_REQUIRED")
    observed_bundle_sha256, bundle_size = _bundle_sha256(bundle)
    if observed_bundle_sha256 != expected_bundle_sha256:
        raise recovery.RecoveryError("RECOVERY_RETAINED_BUNDLE_SHA256_MISMATCH")
    source = recovery.recover_ancestry(source_repo, head)
    with tempfile.TemporaryDirectory(prefix="hhs-pr914-recovery-") as location:
        isolated = Path(location) / "objects"
        # --no-local precludes a local-object hardlink optimization. The bundle
        # is the sole Git data source of this newly created repository.
        _run("git", "clone", "--no-local", "--no-checkout", "--quiet",
             str(bundle), str(isolated))
        # A bundle-backed clone can have a detached HEAD; resolve the exact
        # requested object by SHA rather than its default branch name.
        restored = recovery.recover_ancestry(isolated, source["root_commit"])
        _run("git", "-C", str(isolated), "fsck", "--full", "--no-reflogs")
        identical = (
            source["ancestry_order"] == restored["ancestry_order"]
            and [s["observation_sha256"] for s in source["states"]]
            == [s["observation_sha256"] for s in restored["states"]]
            and source["source_database_ancestry_objects_verified"]
            and restored["source_database_ancestry_objects_verified"]
        )
        blockers = sorted(set(source["blockers"] + restored["blockers"] +
                              ([] if identical else ["RECOVERY_RECONSTRUCTED_STATE_MISMATCH"])))
        result = {
            "schema": "HHS_PR914_CLEAN_GIT_BUNDLE_RECONSTRUCTION_OBSERVATION_V1",
            "source_head": source["root_commit"],
            "retained_bundle_sha256": observed_bundle_sha256,
            "expected_bundle_sha256": expected_bundle_sha256,
            "retained_bundle_size_bytes": bundle_size,
            "retained_bundle_checksum_matches": True,
            "bundle_checksum_authority_independently_verified": False,
            "source_ancestry_observation_sha256": source["observation_sha256"],
            "reconstructed_ancestry_observation_sha256": restored["observation_sha256"],
            "source_and_clean_ancestry_match": identical,
            "source_state_count": source["state_count"],
            "reconstructed_state_count": restored["state_count"],
            "ordered_parent_states": [
                {"commit": r["commit"], "parents_ordered": r["parents_ordered"]}
                for r in restored["states"]
            ],
            "blockers": blockers,
            "clean_store_reconstruction_verified": not blockers and identical,
            "retained_bundle_storage_durability_verified": False,
            "external_transformation_payloads_verified": False,
            "independent_authorization_verified": False,
            "g1_complete": False,
            "g2_complete": False,
            "promotion_authorized": False,
        }
        canonical = json.dumps(result, sort_keys=True, ensure_ascii=True,
                               separators=(",", ":")).encode("ascii")
        result["observation_sha256"] = hashlib.sha256(canonical).hexdigest()
        return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-repository", type=Path, required=True)
    parser.add_argument("--retained-bundle", type=Path, required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--expected-bundle-sha256", required=True,
                        help="SHA256 independently retained before reconstruction")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    receipt = reconstruct(args.source_repository, args.retained_bundle, args.head,
                          args.expected_bundle_sha256)
    output = json.dumps(receipt, sort_keys=True, indent=2, ensure_ascii=True) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")
    if receipt["blockers"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
