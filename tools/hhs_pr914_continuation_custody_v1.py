"""Authenticated host adapter for PR914 candidate-only custody.

The host owns the review lookup, live parent selection and revocation census.
Neither lookup accepts a proposed root. Invoke on the trusted worker, never
with a client-supplied reader. Recheck the revision before any later use.
"""
from copy import deepcopy
import sqlite3


def replay_bound_parent(runtime, binding):
    """Match the complete reviewed path, including each ancestor admission."""
    roots = binding["ordered_roots216"]
    receipts = binding["ordered_receipts_hash72"]
    if (not isinstance(roots, list) or not isinstance(receipts, list)
            or not roots or len(roots) != len(receipts)
            or not all(isinstance(x, str) and len(x) == 216 for x in roots)
            or not all(isinstance(x, str) and len(x) == 72 for x in receipts)
            or len(set(roots)) != len(roots) or roots[0] != runtime.genesis_root216):
        return False
    # Check bounded parent links before asking V3 to walk the persisted path.
    for generation, root in enumerate(roots):
        row = runtime.snapshot(root)
        if (row["generation"] != generation or row["continuation_root216"] != root
                or row["receipt_hash72"] != receipts[generation]):
            return False
        if generation and (row["parent_root216"] != roots[generation - 1]
                           or row["parent_receipt_hash72"] != receipts[generation - 1]):
            return False
        if runtime.verify(root)["ok"] is not True:
            return False
    replay = runtime.replay(roots[-1])
    return (replay["ok"] is True and replay["failures"] == []
            and replay["reconstructed_from_ordered_deltas"] is True
            and replay["target_root216"] == roots[-1]
            and replay["ordered_roots216"] == roots
            and replay["ordered_receipts_hash72"] == receipts)


class ContinuationReader:
    """Supply a new owner-scoped snapshot on every AgentCustody read.

    read_review(owner, operation_id) returns the independent custody record
    with a pass205 binding. read_current(owner, operation_id) returns the
    authoritative ordered roots, receipts and revoked_roots216 for this lane.
    A valid historical replay alone cannot establish currency.
    """

    def __init__(self, runtime, owner, read_review, read_current):
        self.runtime = runtime
        self.owner = owner
        self.review = read_review
        self.current = read_current
        self.last_binding = None

    def __call__(self, operation_id):
        self.last_binding = None
        try:
            if not isinstance(self.owner, str) or not self.owner.strip():
                return {}
            key = self.owner, operation_id
            snapshot = deepcopy(self.review(*key))
            if (snapshot["operation_id"] != operation_id or snapshot["authorized"] is not True
                    or snapshot["staged_source"]["owner"] != self.owner):
                return {}
            binding = snapshot["pass205"]
            live = deepcopy(self.current(*key))
            if any(binding[k] != live[k] for k in ("ordered_roots216", "ordered_receipts_hash72")):
                return {}
            revoked = live["revoked_roots216"]
            if (not isinstance(revoked, list)
                    or not all(isinstance(x, str) and len(x) == 216 for x in revoked)
                    or set(revoked).intersection(binding["ordered_roots216"])):
                return {}
            if not replay_bound_parent(self.runtime, binding):
                return {}
            if self.current(*key) != live or self.review(*key) != snapshot:
                return {}
            self.last_binding = deepcopy(binding)
            return snapshot
        except (KeyError, TypeError, ValueError, RuntimeError, OSError, sqlite3.Error):
            return {}


def stage_authenticated_candidate(request, *, repo, read_review, read_current,
                                  operation, lineage, upload_id):
    """Internal worker entry. Authenticate via the existing admin transport.

    Upload permission only identifies the owner. The independent review and
    live continuation remain mandatory. No public endpoint or VM81 write.
    """
    from hhs_backend.api.hhs_admin_source_stream_routes_v1 import _principal, _staging
    from hhs_backend.runtime.hhs_pass205_governed_continuation_v3 import (
        GOVERNED_PASS205_CONTINUATION_RUNTIME,
    )
    from tools.hhs_pr914_agent_custody_v1 import AgentCustody

    owner = _principal(request)
    reader = ContinuationReader(GOVERNED_PASS205_CONTINUATION_RUNTIME, owner,
                                read_review, read_current)
    result = AgentCustody(repo, reader).stage_candidate(
        operation, lineage, staging=_staging(), upload_id=upload_id, owner=owner)
    if result["status"] == "CANDIDATE_ONLY":
        result["parent_root216"] = reader.last_binding["ordered_roots216"][-1]
        result["parent_receipt_hash72"] = reader.last_binding["ordered_receipts_hash72"][-1]
    return result
