"""Pass205 bridge-succession scope: frozen code and ABI surface remain exact."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools/hhs_pr914_pass205_bridge_scope_attestation_v1.py"
spec = importlib.util.spec_from_file_location("pass205_bridge_scope", TOOL)
scope = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scope)
PATH = "hhs_python/runtime/hhs_pass205_continuation_bridge.py"
FROZEN = "2fe770d68f6e1da172d2c7992a90e31d69577b90"


def _source(revision):
    return subprocess.check_output(
        ["git", "-C", str(ROOT), "show", revision + ":" + PATH], text=True,
    )


class BridgeScopeAttestationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frozen = _source(FROZEN)
        cls.proposed = _source("2da1b2187c7fcec3099880025ba4f9b234129261")

    def test_active_bridge_is_exact_frozen_blob(self):
        self.assertEqual((ROOT / PATH).read_text(encoding="utf-8"), self.frozen)
        current_blob = subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD:" + PATH],
            text=True,
        ).strip()
        self.assertEqual(current_blob, "d91e4a0905d450d28397a2ec02952c36624f69ac")

    def test_current_candidate_only_changes_build_and_load_functions(self):
        result = scope.compare_sources(self.frozen, self.proposed)
        self.assertTrue(result["scope_matches_proposal"], result["reasons"])
        self.assertEqual(result["changed_declarations"],
                         ["FunctionDef:build_native_library", "FunctionDef:_load_library"])
        self.assertEqual(len(result["changed_hunks"]), 3)
        self.assertEqual(
            set(result["repair_function_signatures"]),
            {"build_native_library", "_load_library"},
        )
        self.assertTrue(all(x["unchanged"] for x in result["repair_function_signatures"].values()))
        self.assertIn('"-lcrypto"', result["unified_patch"])
        self.assertIn("ensure_pass205_native_freshness", result["unified_patch"])

    def test_ctypes_native_abi_structure_change_rejected(self):
        changed = self.proposed.replace(
            'class HHSHash72(Structure):',
            'class HHSHash72(Structure):\n    _unauthorized_extra_layout = 1',
            1,
        )
        result = scope.compare_sources(self.frozen, changed)
        self.assertFalse(result["scope_matches_proposal"])
        self.assertIn("PASS205_BRIDGE_NONFUNCTION_DECLARATION_CHANGED:ClassDef:HHSHash72",
                      result["reasons"])

    def test_additional_function_change_rejected(self):
        changed = self.proposed.replace(
            'def state_to_words(state: HHSPass205State) -> list[int]:',
            'def state_to_words(state: HHSPass205State) -> list[int]:\n    print("unauthorized")',
            1,
        )
        result = scope.compare_sources(self.frozen, changed)
        self.assertFalse(result["scope_matches_proposal"])
        self.assertIn("PASS205_BRIDGE_UNAPPROVED_FUNCTION_CHANGE:FunctionDef:state_to_words",
                      result["reasons"])

    def test_unapproved_function_signature_change_rejected(self):
        changed = self.proposed.replace(
            'def build_native_library(*, force: bool = False) -> pathlib.Path:',
            'def build_native_library(*, force: bool = False, new_authority=False) -> pathlib.Path:',
            1,
        )
        result = scope.compare_sources(self.frozen, changed)
        self.assertFalse(result["scope_matches_proposal"])
        self.assertIn("PASS205_BRIDGE_CALL_SIGNATURE_CHANGED:build_native_library", result["reasons"])

    def test_source_without_explicit_libcrypto_rejected(self):
        changed = self.proposed.replace(
            'str(source), str(hash_source), "-o", str(output), "-lcrypto"',
            'str(source), str(hash_source), "-o", str(output)',
            1,
        )
        result = scope.compare_sources(self.frozen, changed)
        self.assertFalse(result["scope_matches_proposal"])
        self.assertIn("PASS205_BRIDGE_LIBCRYPTO_SCOPED_CHANGE_NOT_PRESENT", result["reasons"])


if __name__ == "__main__":
    unittest.main()
