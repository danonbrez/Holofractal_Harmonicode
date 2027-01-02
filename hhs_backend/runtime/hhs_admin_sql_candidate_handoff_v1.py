"""Owner-scoped handoff between SQL staging, Lane 5 and the existing Pass 219 readers.

Only stable candidate observations go to private staging. Re-read the VM81
frame and the live environmental preflight on every request. Neither the
snapshot digest nor a mathematical association establishes parent lineage.
"""
from __future__ import annotations

import json
from pathlib import Path

from hhs_backend.runtime.hhs_admin_sql_lane5_continuation_v1 import continue_staged_to_lane5
from hhs_backend.runtime.hhs_admin_sql_lane5_readback_v1 import read_replayed_core_file
from hhs_backend.runtime.hhs_admin_sql_stream_staging_v1 import AdminStreamStaging, StagingError
from hhs_backend.runtime.hhs_admin_sql_typed_vm81_source_v1 import inspect_exact_typed_vm81_source
from hhs_backend.runtime.hhs_admin_sql_uqcel_source_association_v1 import (
    build_candidate_source_witness_association,
    replay_candidate_source_witness_association,
)
from hhs_backend.runtime.hhs_admin_sql_vm81_admission_preflight_v1 import inspect_staged_admission_prerequisites
from hhs_backend.runtime.hhs_pass220_lane5_enrs_core_source_discovery_v1 import (
    inspect_staged_core_source,
    replay_staged_core_source,
)

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "HHS_ADMIN_SQL_LANE5_CANDIDATE_HANDOFF_V1"


def _encode(value: dict) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def _check_source(record: dict, result: dict) -> None:
    if (result["upload_id"] != record["upload_id"]
            or result["source_sha256"] != record["source_sha256"]):
        raise StagingError("HANDOFF_SOURCE_IDENTITY_DRIFT")


def _result(staging, upload_id, owner, candidate, core, association, *, replay_key=None):
    typed = inspect_exact_typed_vm81_source(staging, upload_id, owner)
    preflight = inspect_staged_admission_prerequisites(staging, upload_id, owner)
    receipt = candidate["native_candidate_receipt"]
    for result in (core, typed, preflight):
        _check_source(candidate, result)
    if association is not None:
        _check_source(candidate, association)
    if core["source_bytes"] != receipt["workload_byte_count"] or core["source_bytes"] != preflight["received_bytes"]:
        raise StagingError("HANDOFF_BYTE_COUNT_DRIFT")

    # No raw frame, credential, live environment state or canonical proof in SQL.
    if replay_key is None:
        evidence = _encode({"schema": SCHEMA, "lane5": candidate, "core": core, "association": association})
        replay_key = staging.save_handoff(upload_id, owner, evidence)
        replayed = False
    else:
        replayed = True
    return {
        "schema": SCHEMA,
        "handoff_sha256": replay_key,
        "upload_id": upload_id,
        "source_sha256": candidate["source_sha256"],
        "source_bytes": core["source_bytes"],
        "replayed": replayed,
        "candidate_only": True,
        # Preserve the native integers across JSON.parse without exposing the witness.
        "selected_address": str(receipt["selected_address"]),
        "route_receipt_signature64": str(receipt["route_receipt_signature64"]),
        "matched_pillar": core["matched_pillar"],
        "repository_file": read_replayed_core_file(ROOT, core) if replayed else None,
        "core_inventory_complete": core["core_inventory_complete"],
        "typed_frame_recognized": typed["typed_frame_recognized"],
        "candidate_association_sha256": association["candidate_association_sha256"] if association else None,
        "native_uqcel_validated": association is not None,
        "source_to_witness_authorized_provenance": False,
        "admission": "OPEN",
        "preflight": preflight,
        "signed_vm81_admission_performed": False,
        "canonical_hash216_admitted": False,
    }


def create_candidate_handoff(staging: AdminStreamStaging, upload_id: str, owner: str, witness=None) -> dict:
    candidate = continue_staged_to_lane5(staging, upload_id, owner)
    core = inspect_staged_core_source(staging, upload_id, owner, ROOT)
    association = None
    if witness is not None:
        association = build_candidate_source_witness_association(staging, upload_id, owner, witness=witness)
    return _result(staging, upload_id, owner, candidate, core, association)


def replay_candidate_handoff(staging: AdminStreamStaging, upload_id: str, owner: str, key: str) -> dict:
    """Rerun native selection and inherited discovery/association replay before readback."""
    prior = json.loads(staging.read_handoff(upload_id, owner, key))
    if not isinstance(prior, dict) or prior.get("schema") != SCHEMA or set(prior) != {
        "schema", "lane5", "core", "association",
    }:
        raise StagingError("HANDOFF_SCHEMA_INVALID")
    candidate = continue_staged_to_lane5(staging, upload_id, owner)
    if _encode(candidate) != _encode(prior["lane5"]):
        raise StagingError("HANDOFF_LANE5_REPLAY_DRIFT")
    core = prior["core"]
    association = prior["association"]
    for record in (core, association):
        if record is not None and (not isinstance(record, dict) or record.get("upload_id") != upload_id):
            raise StagingError("HANDOFF_UPLOAD_MISMATCH")
    replay_staged_core_source(staging, owner, core, ROOT)
    if association is not None:
        validated = replay_candidate_source_witness_association(staging, owner, association)
        _check_source(candidate, validated)
    return _result(staging, upload_id, owner, candidate, core, association, replay_key=key)
