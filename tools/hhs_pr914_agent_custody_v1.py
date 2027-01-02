"""Read-only preflight for agent proposals derived from Pass 050 artifacts.

The trusted host supplies a fresh, authenticated custody reader outside the
proposal channel. It must bind the review, complete inventory and revocations
in one consistent snapshot, and fence any subsequent use against that revision.
An audit event, an agent-supplied manifest or a previous result cannot serve as
the reader. No result from this module grants write, admission or replay rights.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Callable

from hhs_backend.runtime.hhs_admin_sql_lane5_continuation_v1 import continue_staged_to_lane5
from hhs_backend.runtime.hhs_artifact_lineage_registry_v1 import (
    LINEAGE_SCHEMA, validate_artifact_lineage_record,
)
from hhs_backend.runtime.hhs_cross_modal_transformation_plan_v1 import validate_cross_modal_transformation_plan
from hhs_backend.runtime.hhs_derived_artifact_pipeline_v1 import validate_derived_artifact_record
from hhs_backend.runtime.hhs_modality_projection_registry_v1 import validate_projection_record
from hhs_backend.runtime.hhs_modality_source_commitment_v1 import validate_source_commitment
from hhs_backend.runtime.runtime_workspace_object_v1 import hash72
from hhs_runtime.pass152.graph import TypedDependencyGraph
from hhs_runtime.pass152.model import EdgeType, OperationNode, Pass152Error
from tools.hhs_pr914_scope_complement_v1 import ScopeError, evaluate


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def _identifier(value):
    return isinstance(value, str) and bool(value.strip())


def _ids(values):
    if not isinstance(values, list) or not all(map(_identifier, values)):
        raise ValueError("unbound identity list")
    return set(values)


def _inventory(snapshot):
    if snapshot["complete"] is not True or not _identifier(snapshot["revision"]):
        raise ValueError("incomplete inventory")
    nodes = _ids(snapshot["nodes"])
    revoked = _ids(snapshot["revoked"])
    if not revoked <= nodes or not isinstance(snapshot["edges"], list):
        raise ValueError("unknown revocation or missing edges")
    graph = TypedDependencyGraph()
    for node in sorted(nodes):
        graph.add_node(OperationNode(node_id=node, operation_id=node))
    for edge in snapshot["edges"]:
        if not isinstance(edge, list) or len(edge) != 2:
            raise ValueError("invalid derivation")
        graph.add_edge(*edge, EdgeType.PROVENANCE_DEPENDS_ON)
    held = set(revoked)
    for root in revoked:
        held.update(graph.descendants(root))
    return graph, held


def _bound_record(record, graph, evidence):
    """Replay native roots against custodian-held records, preserving projection order."""
    if not isinstance(record, dict) or not validate_artifact_lineage_record(record)["ok"]:
        return False
    if (record["artifact_execution_authority_inferred"] is not False
            or record["source_not_replaced_by_projection"] is not True
            or record["projection_not_confused_with_artifact"] is not True):
        return False
    source = record["source_commitment_id"]
    plan = record["transformation_plan_id"]
    artifact = record["artifact_id"]
    projections = record["projection_ids"]
    roots = record["projection_root_hash72s"]
    if not _ids(projections) or not isinstance(roots, list) or len(roots) != len(projections):
        return False
    if not all(map(_identifier, (record["lineage_id"], source, plan, artifact))):
        return False
    if (not validate_source_commitment(evidence[source])["ok"]
            or not validate_cross_modal_transformation_plan(evidence[plan])["ok"]
            or not validate_derived_artifact_record(evidence[artifact])["ok"]
            or any(not validate_projection_record(evidence[p])["ok"] for p in projections)):
        return False
    if (evidence[source]["modality"] != record["source_modality"]
            or evidence[artifact]["execution_authorized"] is not False
            or evidence[artifact]["artifact_execution_authority_inferred"] is not False
            or evidence[artifact]["source_root_hash72s"] != evidence[plan]["source_root_hash72s"]
            or evidence[artifact]["projection_root_hash72s"] != evidence[plan]["projection_root_hash72s"]):
        return False
    pairs = [(source, "source_commitment_id", "source_root_hash72", record["source_root_hash72"]),
             (plan, "plan_id", "plan_root_hash72", record["transformation_plan_root_hash72"]),
             (artifact, "artifact_id", "artifact_root_hash72", record["artifact_root_hash72"])]
    pairs.extend((p, "projection_id", "projection_root_hash72", r)
                 for p, r in zip(projections, roots))
    for node, identity, key, root in pairs:
        body = dict(evidence[node])
        if (body[identity] != node or body.pop(key) != root
                or hash72(body["schema"], body) != root):
            return False
    if (evidence[artifact]["transformation_plan_id"] != plan
            or evidence[artifact]["transformation_plan_root_hash72"] != record["transformation_plan_root_hash72"]
            or set(evidence[plan]["projection_root_hash72s"]) != set(roots)
            or evidence[plan]["source_root_hash72s"] != [record["source_root_hash72"]]):
        return False
    for p in projections:
        if (evidence[p]["source_commitment_id"] != source
                or evidence[p]["source_root_hash72"] != record["source_root_hash72"]):
            return False
    # Missing edges cannot silently convert an affected artifact into a leaf.
    if not {source, *projections, plan, artifact} <= graph.nodes.keys():
        return False
    if (plan not in graph.dependencies(artifact)
            or any(source not in graph.dependencies(p) or p not in graph.dependencies(plan)
                   for p in projections)):
        return False
    payload = dict(record)
    expected = payload.pop("lineage_root_hash72")
    return hash72(LINEAGE_SCHEMA, payload) == expected


class AgentCustody:
    """Host-side composition of Git observations and independently replayed lineage.

    read_custody(operation_id) returns the independent review of the exact Git
    observation and canonical JSON lineage digest, Pass 050 records keyed by
    node ID, complete [parent, child] inventory, requested uses and current
    revoked IDs. For staged bytes the review also pins the owner, upload ID,
    SHA-256 and source commitment. The host must preserve revocations across
    source restorations. No cache or caller-provided clearance is consumed.
    """

    def __init__(self, repo: Path, read_custody: Callable[[str], dict]):
        self._repo = repo
        self._read = read_custody

    def inspect(self, operation: dict, lineage: dict) -> dict:
        return self._check(operation, lineage, None)

    def stage_candidate(self, operation, lineage, *, staging, upload_id, owner):
        """Call only from the trusted worker with its authenticated owner."""
        return self._check(operation, lineage, (staging, upload_id, owner))

    def _check(self, operation, lineage, staged):
        result = dict(status="AUTHORITY_UNBOUND", promotion_authorized=False,
                      canonical_hash216_admitted=False, signed_vm81_admission_performed=False)
        try:
            op = json.loads(_canonical(operation))
            record = json.loads(_canonical(lineage))
            identity = op["operation_id"]
            if not _identifier(identity):
                return result
            raw = _canonical(self._read(identity))
            snapshot = json.loads(raw)
            if snapshot["operation_id"] != identity or snapshot["authorized"] is not True:
                return result
            # Resolve only immutable commit IDs. Never accept proposal-supplied Git options.
            for key in ("before_commit", "after_commit"):
                if not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", op[key]):
                    return result
            report = evaluate(self._repo, op)
            result["observation_sha256"] = report["observation_sha256"]
            if report["blockers"] or report["observation_sha256"] != snapshot["observation_sha256"]:
                return dict(result, status="MUTATION_UNBOUND")
            result["status"] = "LINEAGE_UNBOUND"
            graph, held = _inventory(snapshot)
            result.update(revision=snapshot["revision"], quarantine=sorted(held))
            # The reviewed record digest is provided by the independent custodian,
            # never computed from the proposal as a substitute for its reference.
            if (hashlib.sha256(_canonical(record)).hexdigest() != snapshot["lineage_sha256"]
                    or not _bound_record(record, graph, snapshot["records"])):
                return result
            targets = _ids(snapshot["requested"])
            if not targets or not targets <= graph.nodes.keys():
                return result
            artifact = record["artifact_id"]
            if not targets <= {artifact, *graph.descendants(artifact)}:
                return result
            if (targets | {artifact}) & held:
                return dict(result, status="QUARANTINE_PENDING_REVALIDATION")
            candidate = None
            if staged is not None:
                staging, upload_id, owner = staged
                result["status"] = "SOURCE_UNBOUND"
                state = staging.status(upload_id, owner)
                expected = snapshot["staged_source"]
                if (state["state"] != "STAGED" or expected["owner"] != owner
                        or expected["upload_id"] != upload_id
                        or expected["source_commitment_id"] != record["source_commitment_id"]
                        or expected["sha256"] != state["source_sha256"]):
                    return result
                if raw != _canonical(self._read(identity)):
                    return dict(result, status="CUSTODY_CHANGED")
                candidate = continue_staged_to_lane5(staging, upload_id, owner)
                if candidate["source_sha256"] != expected["sha256"]:
                    return result
            if raw != _canonical(self._read(identity)):
                return dict(result, status="CUSTODY_CHANGED")
            if candidate is not None:
                return dict(result, status="CANDIDATE_ONLY", candidate=candidate)
            return dict(result, status="CONTINUE_NATIVE_CHECKS")
        except ScopeError:
            return dict(result, status="MUTATION_UNBOUND")
        except (KeyError, AttributeError, TypeError, ValueError, Pass152Error, OSError, RuntimeError):
            return result
