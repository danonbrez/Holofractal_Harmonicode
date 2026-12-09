"""Pass205 bridge proposal is identity-bound, read-only, and never self-authorizing."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
from unittest import TestCase, mock

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools/hhs_pr914_pass205_bridge_succession_probe_v1.py"
CONTRACT = ROOT / "contracts/architecture/HHS_PR914_PASS205_BRIDGE_SUCCESSION_CANDIDATE_V1.json"
spec = importlib.util.spec_from_file_location("pass205_bridge_succession_probe", SOURCE)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class SuccessionProbeTest(TestCase):
    def setUp(self):
        self.contract = json.loads(CONTRACT.read_text())
        self.assertEqual(self.contract["authorization"]["separate_authorizing_record_present"], False)

    def run_observation(self, modified=None, *, current=None, ancestral=True):
        record = copy.deepcopy(modified or self.contract)
        def identity(_root, *arguments):
            if arguments == ("rev-parse", "HEAD"):
                return "a" * 40
            target = arguments[-1].split(":", 1)[0]
            for commit_key, blob_key in (
                ("grounding_baseline_commit", "baseline_bridge_blob"),
                ("sealed_predecessor_commit", "sealed_bridge_blob"),
                ("approved_repair_merge_commit", "approved_merge_bridge_blob"),
            ):
                if target == record[commit_key]:
                    return record[blob_key]
            if target == record["diagnostic_head"]:
                return record["proposed_bridge_blob"]
            if target == "HEAD":
                return current or record["restoration"]["expected_restored_blob"]
            raise AssertionError(arguments)
        process = mock.Mock(returncode=0 if ancestral else 1)
        with mock.patch.object(probe, "git", side_effect=identity), \
             mock.patch.object(subprocess, "run", return_value=process):
            return probe.observe(ROOT, record)

    def test_exact_history_is_not_succession_authorization(self):
        receipt = self.run_observation()
        self.assertTrue(receipt["historic_identities_exact"])
        self.assertTrue(receipt["approved_repair_ancestral"])
        self.assertFalse(receipt["authorization_observed"])
        self.assertFalse(receipt["promotion_authorized"])
        self.assertIn("PASS205_BRIDGE_SUCCESSION_NOT_AUTHORIZED", receipt["blockers"])
        self.assertTrue(receipt["restoration_observed"])
        self.assertTrue(receipt["archived_successor_not_applied"])
        self.assertNotIn("PASS205_FULL_ENFORCEMENT_DIAGNOSTIC_MISSING", receipt["blockers"])

    def test_changed_current_bridge_fails_identity(self):
        receipt = self.run_observation(current="f" * 40)
        self.assertFalse(receipt["historic_identities_exact"])
        self.assertIn("PASS205_CURRENT_BRIDGE_NOT_FROZEN_BLOB", receipt["blockers"])

    def test_unapproved_repair_lineage_is_not_silently_accepted(self):
        receipt = self.run_observation(ancestral=False)
        self.assertIn("PASS205_APPROVED_REPAIR_NOT_ANCESTRAL", receipt["blockers"])

    def test_frozen_history_contract_remains_unchanged(self):
        self.assertEqual(self.contract["baseline_bridge_blob"], self.contract["sealed_bridge_blob"])
        self.assertEqual(self.contract["sealed_bridge_blob"], self.contract["approved_merge_bridge_blob"])
        self.assertNotEqual(self.contract["proposed_bridge_blob"], self.contract["sealed_bridge_blob"])
        self.assertFalse(self.contract["authorization"]["main_merge_authorized"])
        self.assertFalse(self.contract["authorization"]["permission_to_bypass_membrane"])
        self.assertTrue(self.contract["reported_reasons_exhaustive"])
        self.assertEqual(self.contract["restoration"]["expected_restored_blob"], self.contract["sealed_bridge_blob"])
