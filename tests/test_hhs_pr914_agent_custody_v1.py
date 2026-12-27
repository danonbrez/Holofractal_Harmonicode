"""PR914 agent custody, using the compiled Hash72 and Lane 5 runtime."""
from copy import deepcopy
import hashlib
import json
import os
import secrets
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import test_hhs_pr914_scope_complement_v1 as scope_tests
from hhs_backend.runtime.hhs_admin_sql_stream_staging_v1 import AdminStreamStaging
from hhs_backend.runtime.hhs_universal_artifact_pipeline_v1 import run_universal_artifact_pipeline
from hhs_backend.runtime.immutable_agent_sql_index_v1 import (
    HHSImmutableAgentAuditReader, HHSImmutableAgentSQLIndex,
)
from tools import hhs_pr914_agent_custody_v1 as custody


def digest(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class AgentCustodyTest(unittest.TestCase):
    def setUp(self):
        self.prepare("int x = 2;\n")

    def prepare(self, payload):
        git = scope_tests.ScopeComplementTest()
        self.addCleanup(git.doCleanups)
        git.setUp()
        self.payload = payload
        binary = isinstance(payload, bytes)
        (git.repo / "native.c").write_bytes(payload if binary else payload.encode())
        self.op = dict(git.base_op, after_commit=git.commit())
        run = run_universal_artifact_pipeline(
            project_id="review", source_name="native.c", payload=self.payload,
            source_modality="BINARY" if binary else "TEXT",
            projection_type="BYTE_MANIFEST_PROJECTION" if binary else "TEXT_PROJECTION",
            target_modality="HARMONICODE_SOURCE", target_artifact_type="HHS_SOURCE_DRAFT")
        self.assertTrue(run["ok"])
        self.record = r = run["lineage"]
        self.source = s = r["source_commitment_id"]
        p, = r["projection_ids"]
        t, a = r["transformation_plan_id"], r["artifact_id"]
        self.snapshot = {
            "operation_id": self.op["operation_id"], "revision": "independent-review-1",
            "authorized": True, "observation_sha256": git.assess()["observation_sha256"],
            "lineage_sha256": digest(r), "complete": True, "requested": ["receipt"],
            "nodes": [s, p, t, a, "receipt", "other", "sibling"],
            "edges": [[s, p], [p, t], [t, a], [a, "receipt"], ["other", "sibling"]],
            "records": {s: run["adaptation"]["source_commitment"], p: run["projection"],
                        t: run["transformation_plan"], a: run["artifact"]},
            "revoked": [],
        }
        self.reader = Mock(return_value=self.snapshot)
        self.host = custody.AgentCustody(git.repo, self.reader)
        self.git = git

    def check(self, status):
        result = self.host.inspect(self.op, self.record)
        self.assertEqual(result["status"], status)
        self.assertFalse(result["promotion_authorized"])
        self.assertFalse(result["canonical_hash216_admitted"])
        return result

    def test_audit_event_cannot_authorize(self):
        self.op["authorized"] = True
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "events.sqlite"
            writer = HHSImmutableAgentSQLIndex(path)
            try:
                writer.initialize()
                writer.append_agent_event("PROPOSAL", {"operation_id": self.op["operation_id"]},
                                          input_payload={"id": 1, "payload": "ABCDE"},
                                          output_payload={"id": 1, "payload": "     "})
            finally:
                writer.close()
            token = secrets.token_hex()
            with patch.dict(os.environ, HHS_AGENT_AUDIT_TOKEN_SHA256=hashlib.sha256(token.encode()).hexdigest()):
                audit = HHSImmutableAgentAuditReader.open(path, token)
                try:
                    chain = audit.verify_chains()
                finally:
                    audit.close()
            self.assertTrue(chain["ok"])
            self.reader.return_value = dict(chain, operation_id=self.op["operation_id"])
        self.check("AUTHORITY_UNBOUND")

    def test_same_length_changed_content_in_allowed_path(self):
        (self.git.repo / "native.c").write_text("int x = 3;\n")
        self.git.git("commit", "-qam", "changed", "--amend")
        self.op["after_commit"] = self.git.git("rev-parse", "HEAD").strip()
        self.check("MUTATION_UNBOUND")

    def test_guard_scope_cannot_expand(self):
        self.op["authorized_free_parameters_Theta_auth_t"].append("manuscript.md")
        self.check("MUTATION_UNBOUND")

    def test_unknown_revocation_and_unbound_request(self):
        self.snapshot["revoked"] = ["absent"]
        self.check("LINEAGE_UNBOUND")
        self.snapshot.update(revoked=[], requested=["absent"])
        self.check("LINEAGE_UNBOUND")

    def test_incomplete_or_disconnected_graph(self):
        self.snapshot["complete"] = False
        self.check("LINEAGE_UNBOUND")
        self.snapshot["complete"] = True
        self.snapshot["edges"].pop(0)
        self.check("LINEAGE_UNBOUND")

    def test_cycle(self):
        self.snapshot["edges"].append(["receipt", self.source])
        self.check("LINEAGE_UNBOUND")

    def test_transitive_hold_and_restore_does_not_release(self):
        self.snapshot["revoked"] = [self.source]
        for _ in range(2):
            result = self.check("QUARANTINE_PENDING_REVALIDATION")
            self.assertEqual(set(result["quarantine"]), set(self.snapshot["nodes"]) - {"other", "sibling"})

    def test_known_leaf_and_unaffected_sibling(self):
        self.snapshot["revoked"] = ["sibling"]
        self.assertEqual(self.check("CONTINUE_NATIVE_CHECKS")["quarantine"], ["sibling"])
        self.snapshot["revoked"] = ["receipt"]
        self.check("QUARANTINE_PENDING_REVALIDATION")

    def test_missing_lineage_identity_even_with_matching_digest(self):
        self.record.pop("lineage_id")
        self.snapshot["lineage_sha256"] = digest(self.record)
        self.check("LINEAGE_UNBOUND")

    def test_placeholder_root_and_changed_native_record(self):
        self.snapshot["records"][self.source]["source_name"] = "substitution.c"
        self.check("LINEAGE_UNBOUND")
        self.snapshot["records"][self.source]["source_name"] = "native.c"
        self.record["source_root_hash72"] = "0" * 72
        self.snapshot["lineage_sha256"] = digest(self.record)
        self.check("LINEAGE_UNBOUND")

    def test_changed_lineage_and_unrelated_request(self):
        self.snapshot["requested"] = ["sibling"]
        self.check("LINEAGE_UNBOUND")
        self.snapshot["requested"] = ["receipt"]
        self.record["lineage_id"] += "-drift"
        self.check("LINEAGE_UNBOUND")

    def stage(self, payload):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        store = AdminStreamStaging(Path(temp.name))
        self.addCleanup(store.close)
        uid = store.create("owner", "native.c")["upload_id"]
        raw = payload if isinstance(payload, bytes) else payload.encode()
        store.append(uid, "owner", 0, raw)
        store.finalize(uid, "owner")
        self.snapshot["staged_source"] = {
            "owner": "owner", "upload_id": uid, "source_commitment_id": self.source,
            "sha256": hashlib.sha256(self.payload if isinstance(self.payload, bytes) else self.payload.encode()).hexdigest(),
        }
        return dict(staging=store, owner="owner", upload_id=uid)

    def test_real_native_candidate_only(self):
        result = self.host.stage_candidate(self.op, self.record, **self.stage(self.payload))
        self.assertEqual(result["status"], "CANDIDATE_ONLY")
        self.assertTrue(result["candidate"]["native_candidate_receipt"]["candidate_only"])
        self.assertTrue(result["candidate"]["signed_vm81_admission_required"])
        self.assertFalse(result["promotion_authorized"])
        self.assertFalse(result["canonical_hash216_admitted"])

    def test_substitution_and_revocation_before_native_call(self):
        args = self.stage("int x = 3;\n")
        with patch.object(custody, "continue_staged_to_lane5") as bridge:
            self.assertEqual(self.host.stage_candidate(self.op, self.record, **args)["status"], "SOURCE_UNBOUND")
            self.snapshot["revoked"] = [self.source]
            self.assertEqual(self.host.stage_candidate(self.op, self.record, **args)["status"],
                             "QUARANTINE_PENDING_REVALIDATION")
            bridge.assert_not_called()

    def test_changed_custody_withholds_native_result(self):
        args = self.stage(self.payload)
        changed = deepcopy(self.snapshot)
        changed["revoked"] = [self.source]
        self.reader.side_effect = [self.snapshot, self.snapshot, changed]
        result = self.host.stage_candidate(self.op, self.record, **args)
        self.assertEqual(result["status"], "CUSTODY_CHANGED")
        self.assertNotIn("candidate", result)

    def test_authenticated_pass205_candidate(self):
        from fastapi import HTTPException, Request
        from hhs_backend.api import hhs_admin_source_stream_routes_v1 as routes
        from hhs_backend.runtime import hhs_pass205_governed_continuation_v3 as governed
        from test_hhs_pr914_continuation_custody_v1 import fixture
        from tools.hhs_pr914_continuation_custody_v1 import stage_authenticated_candidate

        args = self.stage(self.payload)
        with tempfile.TemporaryDirectory() as folder:
            runtime, binding = fixture(folder)
            self.snapshot["pass205"] = binding
            live = dict(binding, revoked_roots216=[])
            request = Request({"type": "http", "headers": []})
            kwargs = dict(repo=self.git.repo, read_review=self.reader,
                          read_current=lambda *_: live, operation=self.op,
                          lineage=self.record, upload_id=args["upload_id"])
            with patch.object(routes, "_STAGING", args["staging"]), patch.object(
                    governed, "GOVERNED_PASS205_CONTINUATION_RUNTIME", runtime):
                with self.assertRaises(HTTPException) as denied:
                    stage_authenticated_candidate(request, **kwargs)
                self.assertEqual(denied.exception.status_code, 403)
                self.reader.assert_not_called()
                request.scope["hhs_authenticated_principal"] = {
                    "subject": "owner", "admin_source_upload": True}
                result = stage_authenticated_candidate(request, **kwargs)
                self.assertEqual(result["status"], "CANDIDATE_ONLY")
                self.assertEqual(result["parent_root216"], binding["ordered_roots216"][-1])
                self.assertEqual(result["parent_receipt_hash72"], binding["ordered_receipts_hash72"][-1])
                self.assertFalse(result["canonical_hash216_admitted"])
                live["revoked_roots216"] = [binding["ordered_roots216"][1]]
                with patch.object(custody, "continue_staged_to_lane5") as bridge:
                    self.assertNotIn("candidate", stage_authenticated_candidate(request, **kwargs))
                    bridge.assert_not_called()

    def test_host_reader_and_authenticated_candidate(self):
        from fastapi import Request
        from hhs_backend.api import hhs_admin_source_stream_routes_v1 as routes
        from hhs_backend.runtime import hhs_pass205_governed_continuation_v3 as governed
        from test_hhs_pr914_continuation_custody_v1 import fixture, host_fixture

        args = self.stage(self.payload)
        with tempfile.TemporaryDirectory() as folder:
            runtime, binding = fixture(folder)
            self.snapshot["pass205"] = binding
            host, paths = host_fixture(self, self.snapshot, dict(binding, revoked_roots216=[]))
            request = Request({"type": "http", "headers": [], "hhs_authenticated_principal":
                               {"subject": "owner", "admin_source_upload": True}})
            kwargs = dict(operation=self.op, lineage=self.record, upload_id=args["upload_id"])
            with patch.object(routes, "_STAGING", args["staging"]), patch.object(
                    governed, "GOVERNED_PASS205_CONTINUATION_RUNTIME", runtime):
                result = host.stage(request, **kwargs)
                self.assertEqual(result["status"], "CANDIDATE_ONLY")
                self.assertFalse(result["promotion_authorized"])
                self.assertEqual(result["parent_root216"], binding["ordered_roots216"][-1])

                # Even an identical replacement invalidates the in-flight
                # candidate. The next request can independently bind it.
                native = custody.continue_staged_to_lane5

                def republish(*a, **kw):
                    candidate = native(*a, **kw)
                    temp = paths[1].with_suffix(".next")
                    temp.write_bytes(paths[1].read_bytes())
                    temp.chmod(0o600)
                    temp.replace(paths[1])
                    return candidate

                with patch.object(custody, "continue_staged_to_lane5", side_effect=republish) as bridge:
                    held = host.stage(request, **kwargs)
                    bridge.assert_called_once()
                    self.assertEqual(held["status"], "CUSTODY_CHANGED")
                    self.assertNotIn("candidate", held)
                self.assertEqual(host.stage(request, **kwargs)["status"], "CANDIDATE_ONLY")
                paths[1].unlink()
                with patch.object(custody, "continue_staged_to_lane5") as bridge:
                    self.assertNotIn("candidate", host.stage(request, **kwargs))
                    bridge.assert_not_called()

    def test_reviewed_typed_source_replayed_under_current_parent(self):
        from fastapi import Request
        from hhs_backend.api import hhs_admin_source_stream_routes_v1 as routes
        from hhs_backend.runtime import hhs_pass205_governed_continuation_v3 as governed
        from hhs_backend.runtime.hhs_admin_sql_uqcel_source_association_v1 import (
            build_candidate_source_witness_association,
        )
        from test_hhs_admin_sql_uqcel_source_association_v1 import WITNESS, build_execution_cases
        from test_hhs_pr914_continuation_custody_v1 import fixture, host_fixture

        self.prepare(build_execution_cases()[0]["raw_bytes"])
        args = self.stage(self.payload)
        record = build_candidate_source_witness_association(
            args["staging"], args["upload_id"], "owner", witness=WITNESS)
        request = Request({"type": "http", "headers": [], "hhs_authenticated_principal":
                           {"subject": "owner", "admin_source_upload": True}})
        kwargs = dict(operation=self.op, lineage=self.record, upload_id=args["upload_id"])
        with tempfile.TemporaryDirectory() as folder:
            runtime, binding = fixture(folder)
            self.snapshot["pass205"] = binding
            live = dict(binding, revoked_roots216=[])
            review = dict(association=record, expected_association_sha256=record["candidate_association_sha256"],
                          parent_generation=len(binding["ordered_roots216"]) - 1,
                          parent_root216=binding["ordered_roots216"][-1],
                          parent_receipt_hash72=binding["ordered_receipts_hash72"][-1])

            def stage(**change):
                self.snapshot["uqcel_review"] = dict(review, **change)
                host, _ = host_fixture(self, self.snapshot, live)
                return host.stage(request, **kwargs)

            with patch.object(routes, "_STAGING", args["staging"]), patch.object(
                    governed, "GOVERNED_PASS205_CONTINUATION_RUNTIME", runtime):
                result = stage()
                self.assertEqual(result["status"], "CANDIDATE_ONLY")
                self.assertEqual(result["admission"], "CANDIDATE_READY_ADMISSION_OPEN")
                replay = result["uqcel_replay"]
                self.assertTrue(replay["native_uqcel_revalidated"])
                self.assertFalse(replay["authorized_parent_hash216_bound"])
                self.assertFalse(replay["signed_vm81_admission_performed"])
                self.assertFalse(replay["canonical_hash216_admitted"])
                altered = dict(record, witness=dict(record["witness"], P=0))
                with patch.object(custody, "continue_staged_to_lane5") as bridge:
                    for change in (dict(parent_generation=0), dict(parent_root216="x"*216),
                                   dict(parent_receipt_hash72="y"*72), dict(association=altered),
                                   dict(expected_association_sha256="0"*64)):
                        self.assertNotIn("candidate", stage(**change))
                    bridge.assert_not_called()
