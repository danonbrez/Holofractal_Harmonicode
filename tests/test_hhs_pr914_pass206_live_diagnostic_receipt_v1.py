"""The Pass206 live diagnostic is complete, Git-bound, and non-authoritative."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
from unittest import TestCase, mock

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools/hhs_pr914_pass206_live_diagnostic_receipt_v1.py"
spec = importlib.util.spec_from_file_location("pass206_receipt", SOURCE)
receipt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(receipt)


class Pass206DiagnosticTest(TestCase):
    def setUp(self):
        self.decision = {
            "schema": "HHS_PASS_206_CUMULATIVE_ENFORCEMENT_DECISION_V1",
            "ok": False,
            "status": "REJECT_PASS206_CUMULATIVE_ENFORCEMENT",
            "checks": [
                {"name": "artifact_integrity", "ok": True, "reasons": []},
                {"name": "core_identity_and_repair_lineage", "ok": False,
                 "reasons": ["PASS206_REPAIR_TOUCHED_FROZEN_CORE",
                             "UNAPPROVED_CORE_DRIFT:hhs_python/runtime/hhs_pass205_continuation_bridge.py"]},
            ],
            "reasons": ["PASS206_REPAIR_TOUCHED_FROZEN_CORE",
                        "UNAPPROVED_CORE_DRIFT:hhs_python/runtime/hhs_pass205_continuation_bridge.py"],
            "unknown_future_enforcement_field": {"must": "survive exact serialization"},
        }

    def _capture(self, *, ancestral=True, pr_head="b" * 40):
        def git(_root, *args):
            if args == ("rev-parse", "HEAD"):
                return "a" * 40
            if args[0] == "rev-parse":
                return "c" * 40
            raise AssertionError(args)
        process = mock.Mock(returncode=0 if ancestral else 1)
        with mock.patch.object(receipt, "_git", side_effect=git), \
             mock.patch.object(receipt.subprocess, "run", return_value=process):
            return receipt.capture(ROOT, self.decision, pull_request_head=pr_head,
                                   workflow_run_id="47675088547")

    def test_full_decision_preserved_including_unknown_fields(self):
        result = self._capture()
        self.assertEqual(result["source_decision"], self.decision)
        self.assertIsNot(result["source_decision"], self.decision)
        self.assertEqual(result["source_decision"]["unknown_future_enforcement_field"],
                         {"must": "survive exact serialization"})
        canonical = json.dumps(self.decision, sort_keys=True, separators=(",", ":"),
                               ensure_ascii=False).encode("utf-8")
        self.assertEqual(result["source_decision_sha256"],
                         hashlib.sha256(canonical).hexdigest())
        self.assertTrue(result["source_head_binding_ok"])
        self.assertEqual(result["workflow_run_id"], "47675088547")

    def test_rejection_is_never_converted_into_authorization(self):
        result = self._capture()
        self.assertFalse(result["pass206_enforcement_ok"])
        for key in ("successor_authorization_granted", "candidate_promotion_authorized",
                    "main_merge_authorized", "production_deployment_authorized"):
            self.assertIs(result[key], False)
        self.assertEqual(result["membrane_execution_result"], "SEPARATELY_REQUIRED")

    def test_mismatched_pull_request_head_is_recorded(self):
        result = self._capture(ancestral=False)
        self.assertFalse(result["source_head_binding_ok"])
        self.assertFalse(result["candidate_promotion_authorized"])

    def test_incomplete_or_wrong_enforcement_decision_rejected(self):
        with self.assertRaisesRegex(ValueError, "SCHEMA_MISMATCH"):
            receipt.capture(ROOT, {"schema": "invented", "checks": [], "reasons": []})
        with self.assertRaisesRegex(ValueError, "INCOMPLETE"):
            receipt.capture(ROOT, {"schema": self.decision["schema"]})

    def test_decision_witness_is_not_modified(self):
        before = json.loads(json.dumps(self.decision))
        self._capture()
        self.assertEqual(before, self.decision)
