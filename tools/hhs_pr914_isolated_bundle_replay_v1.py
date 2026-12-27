#!/usr/bin/env python3
"""PR914 preregistered multi-ref replay, without access to original source data.

Inputs are a previously retained JSON registration and a previously retained
Git bundle. No source repository argument exists. This observation DOES NOT
establish independently witnessed environment isolation, durable provenance,
external transformation recovery, or G1/G2 admission.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

RECOVERY = Path(__file__).with_name("hhs_pr914_git_state_recovery_v1.py")
spec = importlib.util.spec_from_file_location("pr914_source_recovery", RECOVERY)
if not spec or not spec.loader:
    raise RuntimeError("RECOVERY_IMPLEMENTATION_MISSING")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

HEX = re.compile(r"^[0-9a-f]{64}$")
SCHEMA = "HHS_PR914_PREREGISTERED_MULTIREF_REPLAY_OBSERVATION_V1"


def fail(code: str):
    raise mod.RecoveryError(code)


def run(*cmd: str) -> bytes:
    # Prevent Git from inheriting object alternate and config backfill settings.
    env = {**os.environ}
    for name in list(env):
        if (name.startswith("GIT_") or name in {"SSH_ASKPASS", "GIT_ASKPASS"}):
            env.pop(name, None)
    env.update({"GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0",
                "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "file"})
    p = subprocess.run((cmd[0], "--no-replace-objects", *cmd[1:]), stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    if p.returncode:
        fail("RECOVERY_REPLAY_GIT_FAILURE:" + p.stderr.decode("utf-8", "replace")[:200])
    return p.stdout


def hash_file(path: Path) -> tuple[str, int]:
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
            size += len(chunk)
    return h.hexdigest(), size


def validate_registration(reg: object) -> None:
    if not isinstance(reg, dict) or reg.get("schema") != "HHS_PR914_PREREGISTERED_MULTIREF_EXPECTATIONS_V1":
        fail("RECOVERY_PREREGISTRATION_MISSING_OR_STALE")
    artifact = reg.get("retained_artifact")
    if not isinstance(artifact, dict) or not HEX.fullmatch(str(artifact.get("sha256", ""))) or type(artifact.get("size_bytes")) is not int or artifact["size_bytes"] <= 0:
        fail("RECOVERY_RETAINED_ARTIFACT_IDENTITY_MISMATCH")
    refs = reg.get("refs")
    states = reg.get("states")
    if not isinstance(refs, dict) or not refs or not isinstance(states, dict) or not states:
        fail("RECOVERY_UNIVERSE_INCOMPLETE")
    if any(not isinstance(k, str) or not (k.startswith("refs/") or k == "HEAD") or not re.fullmatch(r"[0-9a-f]{40,64}", str(v)) for k,v in refs.items()):
        fail("RECOVERY_REF_DOMAIN_MISMATCH")
    for sha, state in states.items():
        if not re.fullmatch(r"[0-9a-f]{40,64}", sha) or not isinstance(state, dict):
            fail("RECOVERY_STATE_DOMAIN_MISMATCH")
        if not re.fullmatch(r"[0-9a-f]{40,64}", str(state.get("tree", ""))):
            fail("RECOVERY_ORIGINAL_OBJECT_OR_RAW_PATH_MISMATCH")
        if not isinstance(state.get("parents_ordered"), list) or any(not re.fullmatch(r"[0-9a-f]{40,64}", str(p)) for p in state["parents_ordered"]):
            fail("RECOVERY_ORDERED_ANCESTRY_MISMATCH")
        if not HEX.fullmatch(str(state.get("observation_sha256", ""))):
            fail("RECOVERY_PREREGISTRATION_MISSING_OR_STALE")
    if not set(refs.values()) <= set(states):
        fail("RECOVERY_STATE_DOMAIN_MISMATCH")


def replay(bundle_path: Path, registration_path: Path,
           expected_registration_sha256: str) -> dict:
    # An expectation file cannot serve as its own independent identity anchor.
    if not isinstance(expected_registration_sha256, str) or not HEX.fullmatch(expected_registration_sha256):
        fail("RECOVERY_PREREGISTRATION_ANCHOR_MISSING")
    registered_sha, _ = hash_file(registration_path)
    if registered_sha != expected_registration_sha256:
        fail("RECOVERY_PREREGISTRATION_IDENTITY_MISMATCH")
    # No source-repository parameter or source-derived expectations.
    reg = json.loads(registration_path.read_text(encoding="utf-8"))
    validate_registration(reg)
    bundle = bundle_path.resolve(strict=True)
    actual_sha, actual_size = hash_file(bundle)
    artifact = reg["retained_artifact"]
    if (actual_sha, actual_size) != (artifact["sha256"], artifact["size_bytes"]):
        fail("RECOVERY_RETAINED_ARTIFACT_IDENTITY_MISMATCH")
    # Bundle registration must include explicit names for all registered refs.
    # Verify the bundle's refs without consulting a source remote.
    listed = run("git", "bundle", "list-heads", str(bundle)).decode("ascii").splitlines()
    bundle_refs = {}
    for line in listed:
        fields = line.split(" ", 1)
        if len(fields) != 2 or fields[1] in bundle_refs:
            fail("RECOVERY_REF_DOMAIN_MISMATCH")
        bundle_refs[fields[1]] = fields[0]
    if bundle_refs != reg["refs"]:
        fail("RECOVERY_REF_DOMAIN_MISMATCH")
    with tempfile.TemporaryDirectory(prefix="pr914-retained-only-") as temp:
        store = Path(temp) / "clean.git"
        run("git", "init", "--bare", "-q", str(store))
        # No remotes: import all registered bundle refs into a blank object DB.
        for ref in sorted(x for x in bundle_refs if x.startswith("refs/")):
            run("git", "-C", str(store), "-c", "protocol.file.allow=always",
                "fetch", "--no-tags", "--no-write-fetch-head", str(bundle),
                f"+{ref}:{ref}")
        # Reject unexpected refs and alternates, not just mismatched heads.
        result_refs = {}
        out = run("git", "-C", str(store), "for-each-ref",
                  "--format=%(refname) %(objectname)").decode("ascii")
        for line in out.splitlines():
            k, v = line.split(" ", 1)
            result_refs[k] = v
        if result_refs != {k: v for k, v in reg["refs"].items() if k.startswith("refs/")}:
            fail("RECOVERY_REF_DOMAIN_MISMATCH")
        if (store / "objects" / "info" / "alternates").exists():
            fail("RECOVERY_SOURCE_OBJECT_BACKFILL_DETECTED")
        run("git", "-C", str(store), "fsck", "--full", "--no-reflogs")
        recovered = {}
        for sha in sorted(set(bundle_refs.values())):
            observation = mod.recover_ancestry(store, sha)
            for state in observation["states"]:
                recovered[state["commit"]] = {
                    "tree": state["tree"],
                    "parents_ordered": state["parents_ordered"],
                    "observation_sha256": state["observation_sha256"],
                }
        if set(recovered) != set(reg["states"]):
            fail("RECOVERY_STATE_DOMAIN_MISMATCH")
        for sha, expected in reg["states"].items():
            if recovered[sha] != expected:
                fail("RECOVERY_ORIGINAL_OBJECT_OR_RAW_PATH_MISMATCH")
    result = {
        "schema": SCHEMA,
        "retained_bundle_sha256": actual_sha,
        "retained_bundle_size_bytes": actual_size,
        "registration_sha256": registered_sha,
        "expected_registration_sha256": expected_registration_sha256,
        "registration_identity_matches_supplied_anchor": True,
        "registration_anchor_independently_authenticated": False,
        "registered_refs": reg["refs"],
        "registered_state_count": len(reg["states"]),
        "recovered_state_count": len(recovered),
        "registered_refs_exact": True,
        "registered_states_exact": True,
        "preregistered_expectations_only_in_replay_code": True,
        "clean_store_reconstruction_verified": True,
        "source_unavailable_enforced": False,
        "retention_provenance_independently_verified": False,
        "registered_transformations_exact": False,
        "external_payloads_recovered": False,
        "authorization_independently_verified": False,
        "complete_corpus_coverage_verified": False,
        "full_resolution_recovery_verified": False,
        "g1_complete": False, "g2_complete": False,
        "promotion_authorized": False,
        "blockers": ["RECOVERY_SOURCE_ISOLATION_NOT_ENFORCED",
                     "RECOVERY_RETENTION_PROVENANCE_UNVERIFIED",
                     "RECOVERY_G1_G2_LEDGER_BINDING_INCOMPLETE"],
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retained-bundle", type=Path, required=True)
    parser.add_argument("--preregistered-expectations", type=Path, required=True)
    parser.add_argument("--expected-registration-sha256", required=True,
                        help="SHA-256 from an independent preregistration record")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    receipt = replay(args.retained_bundle, args.preregistered_expectations,
                     args.expected_registration_sha256)
    rendered = json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    # Preserve the diagnostic receipt, but never translate an incomplete
    # recovery/admission observation into a successful process exit.
    blockers = receipt.get("blockers")
    if not isinstance(blockers, list) or blockers or receipt.get("promotion_authorized") is not True:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
