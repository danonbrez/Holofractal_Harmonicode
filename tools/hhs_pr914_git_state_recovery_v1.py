#!/usr/bin/env python3
"""PR914 exact Git-state recovery probe; not G1/G2 or authorization admission.

Re-reads the committed tree and every local Git object reachable in that
snapshot, checks Git's object hash over exact bytes, and records ordered parent
commit identities. A gitlink is a reference to another repository: its source
bytes cannot be certified from this repository's Git object database.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

OID = re.compile(r"^[0-9a-f]{40,64}$")
SCHEMA = "HHS_PR914_EXACT_GIT_STATE_RECOVERY_OBSERVATION_V1"


class RecoveryError(ValueError):
    pass


def git(repo: Path, *args: str) -> bytes:
    process = subprocess.run(["git", "-C", str(repo), *args],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if process.returncode:
        raise RecoveryError("RECOVERY_GIT_OBJECT_UNAVAILABLE:" +
                            process.stderr.decode("utf-8", "replace")[:300])
    return process.stdout


def exact_oid(repo: Path, ref: str) -> str:
    oid = git(repo, "rev-parse", "--verify", ref).decode("ascii").strip()
    if not OID.fullmatch(oid):
        raise RecoveryError("RECOVERY_INVALID_OBJECT_ID")
    return oid


def verify_object(repo: Path, oid: str, kind: str, algorithm: str) -> dict:
    if not OID.fullmatch(oid) or kind not in ("commit", "tree", "blob"):
        raise RecoveryError("RECOVERY_INVALID_OBJECT_ID_OR_KIND")
    declared_type = git(repo, "cat-file", "-t", oid).decode("ascii").strip()
    if declared_type != kind:
        raise RecoveryError("RECOVERY_OBJECT_TYPE_MISMATCH")
    expected_size = int(git(repo, "cat-file", "-s", oid))
    # Hash original Git object representation, including type and byte length.
    # Stream exact bytes to avoid materializing large source files in RAM.
    digest = hashlib.new(algorithm)
    digest.update(f"{kind} {expected_size}\\0".encode("ascii"))
    process = subprocess.Popen(["git", "-C", str(repo), "cat-file", kind, oid],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    read = 0
    assert process.stdout is not None
    while True:
        chunk = process.stdout.read(1024 * 1024)
        if not chunk:
            break
        read += len(chunk)
        digest.update(chunk)
    stderr = process.stderr.read() if process.stderr is not None else b""
    if process.wait() != 0 or read != expected_size:
        raise RecoveryError("RECOVERY_OBJECT_READ_FAILED:" +
                            stderr.decode("utf-8", "replace")[:160])
    if digest.hexdigest() != oid:
        raise RecoveryError("RECOVERY_OBJECT_HASH_MISMATCH")
    return {"oid": oid, "type": kind, "size": read, "exact_bytes_rehashed": True}


def recover_state(repo: Path, commit: str) -> dict:
    sha = exact_oid(repo, f"{commit}^{{commit}}")
    algorithm = git(repo, "rev-parse", "--show-object-format").decode("ascii").strip()
    if algorithm not in ("sha1", "sha256"):
        raise RecoveryError("RECOVERY_UNSUPPORTED_HASH_FORMAT")
    shallow = git(repo, "rev-parse", "--is-shallow-repository").decode("ascii").strip()
    parents = git(repo, "rev-list", "--parents", "-n", "1", sha).decode("ascii").strip().split()
    if not parents or parents[0] != sha or any(not OID.fullmatch(x) for x in parents):
        raise RecoveryError("RECOVERY_PARENT_LIST_INVALID")
    tree = exact_oid(repo, f"{sha}^{{tree}}")
    # Include interior trees (-t) and leaf objects, using NUL delimiters
    # to preserve exact raw path bytes. Deduplicate Git objects by OID.
    discovered = {("commit", sha), ("tree", tree)}
    entries = []
    external_gitlinks = []
    raw = git(repo, "ls-tree", "-rtz", "--full-tree", sha)
    if raw and not raw.endswith(b"\\0"):
        raise RecoveryError("RECOVERY_UNTERMINATED_TREE_LIST")
    for record in raw.split(b"\\0"):
        if not record:
            continue
        try:
            header, path_bytes = record.split(b"\\t", 1)
            mode, kind, oid = header.decode("ascii").split(" ")
        except (ValueError, UnicodeDecodeError) as exc:
            raise RecoveryError("RECOVERY_TREE_RECORD_INVALID") from exc
        if not OID.fullmatch(oid) or kind not in ("blob", "tree", "commit"):
            raise RecoveryError("RECOVERY_TREE_RECORD_INVALID")
        path = path_bytes.decode("utf-8", "surrogateescape")
        entries.append({"path": path, "mode": mode, "type": kind, "oid": oid})
        if kind == "commit":
            external_gitlinks.append({"path": path, "mode": mode, "commit_oid": oid})
        else:
            discovered.add((kind, oid))
    object_receipts = []
    blockers = []
    for kind, oid in sorted(discovered):
        try:
            object_receipts.append(verify_object(repo, oid, kind, algorithm))
        except RecoveryError as exc:
            blockers.append(str(exc).split(":", 1)[0])
    if external_gitlinks:
        blockers.append("RECOVERY_EXTERNAL_GITLINK_CONTENT_UNVERIFIED")
    if shallow == "true":
        blockers.append("RECOVERY_SHALLOW_ANCESTRY_UNVERIFIED")
    elif shallow != "false":
        blockers.append("RECOVERY_SHALLOW_STATE_UNKNOWN")
    receipt = {
        "schema": SCHEMA,
        "commit": sha,
        "tree": tree,
        "parents_ordered": parents[1:],
        "git_object_format": algorithm,
        "shallow_repository": shallow == "true",
        "tree_entries": entries,
        "object_receipts": object_receipts,
        "external_gitlinks": external_gitlinks,
        "blockers": sorted(set(blockers)),
        "snapshot_object_bytes_recovered": not blockers,
        "complete_ancestral_history_recovered": False,
        "authorization_independently_verified": False,
        "g1_complete": False,
        "g2_complete": False,
        "promotion_authorized": False,
    }
    payload = json.dumps(receipt, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    receipt["observation_sha256"] = hashlib.sha256(payload.encode("ascii")).hexdigest()
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, default=Path.cwd())
    parser.add_argument("--commit", required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    receipt = recover_state(args.repository, args.commit)
    rendered = json.dumps(receipt, indent=2, sort_keys=True, ensure_ascii=True) + "\\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    if receipt["blockers"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
