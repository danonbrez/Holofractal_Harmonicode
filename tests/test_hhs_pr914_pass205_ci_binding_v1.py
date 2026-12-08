"""Pass205 CI source/history binding checks; never substitute missing history."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PRODUCTION = ROOT / ".github/workflows/pass205-production-runtime.yml"
MULTIMODAL = ROOT / ".github/workflows/pass205-multimodal-continuation-contract.yml"
FRESHNESS = ROOT / "tests/test_hhs_pass205_native_freshness_guard_v1.py"


class Pass205CIHistoryBinding(unittest.TestCase):
    def test_inherited_enforcement_resolves_original_git_history(self):
        workflow = PRODUCTION.read_text(encoding="utf-8")
        self.assertIn("fetch-depth: 0", workflow)
        self.assertIn("test_pass219_cumulative_pass205_membrane_i119.py", workflow)
        self.assertNotIn("git replace", workflow)

    def test_hosted_production_validation_uses_repository_import_root(self):
        for workflow_path in (PRODUCTION, MULTIMODAL):
            with self.subTest(workflow=workflow_path):
                source = workflow_path.read_text(encoding="utf-8")
                self.assertIn('PYTHONPATH="$PWD" python scripts/pass205_production_validation.py', source)

    def test_studio_contract_checks_effective_hosted_path(self):
        for workflow in (MULTIMODAL, PRODUCTION):
            with self.subTest(workflow=workflow):
                source = workflow.read_text(encoding="utf-8")
                self.assertIn('from hhs_backend.application_ide_server import app', source)
                self.assertIn('assert "/api/runtime/continuation/studio" in paths', source)
                self.assertNotIn("grep -Fq '/api/runtime/continuation/studio' hhs_backend/api/pass205_continuation_routes.py", source)

    def test_pass206_rejection_is_visible_and_membrane_still_authoritative(self):
        source = PRODUCTION.read_text(encoding="utf-8")
        # The full source decision, not a hand-selected subset, must be
        # captured before the unaltered inherited membrane executes.
        self.assertIn("tools/hhs_pr914_pass206_live_diagnostic_receipt_v1.py", source)
        self.assertIn("--output evidence/pass205-ci/PASS206_LIVE_ENFORCEMENT_DECISION.json", source)
        self.assertIn("HHS_PR_SOURCE_HEAD: ${{ github.event.pull_request.head.sha }}", source)
        self.assertIn("name: pass205-pass206-live-enforcement-", source)
        self.assertIn("if: always()", source)
        self.assertIn("path: |", source)
        self.assertIn("            evidence/pass205-ci/PASS206_LIVE_ENFORCEMENT_DECISION.json", source)
        self.assertIn("            evidence/pass205-ci/PASS205_BRIDGE_ORDERED_HISTORY.json", source)
        self.assertIn("tools/hhs_pr914_pass205_bridge_ordered_history_v1.py", source)
        self.assertIn("tools/hhs_pr914_pass205_bridge_scope_attestation_v1.py", source)
        self.assertIn("            evidence/pass205-ci/PASS205_BRIDGE_SCOPE_ATTESTATION.json", source)
        self.assertLess(source.index("PASS205_BRIDGE_SCOPE_ATTESTATION.json"),
                        source.index("Validate Pass 219 I119 kernel-derived membrane"))
        self.assertLess(source.index("Capture full Pass 206 enforcement decision"),
                        source.index("Validate Pass 219 I119 kernel-derived membrane"))
        self.assertIn("PYTHONPATH=\"$PWD\" python tests/pass219/test_pass219_cumulative_pass205_membrane_i119.py", source)
        self.assertNotIn("|| true", source.split("      - name: Validate Pass 219 I119 kernel-derived membrane", 1)[1].split("      - name:", 1)[0])

    def test_native_parity_and_security_receipts_precede_inherited_membrane(self):
        workflow = PRODUCTION.read_text(encoding="utf-8")
        evidence_step = workflow.index("Capture native Hash216 lineage parity and rejection evidence")
        inherited_membrane = workflow.index("Validate Pass 219 I119 kernel-derived membrane")
        self.assertLess(evidence_step, inherited_membrane)
        for source in (
            "tests/pass220/test_pass220_hash216_c_python_lineage_parity_v1.py",
            "tests/test_hhs_pass205_governed_continuation_v2.py",
            "tests/test_hhs_pass205_transport_and_retrieval_v1.py",
            "--junitxml=evidence/pass205-ci/PASS205_NATIVE_LINEAGE_REJECTION_JUNIT.xml",
            "readelf -d hhs_runtime/builds/libhhs_pass205_continuation.so",
            "grep -Eq 'NEEDED.*libcrypto[.]so'",
            "nm -D hhs_runtime/builds/libhhs_pass205_continuation.so",
        ):
            self.assertIn(source, workflow)
        retained = workflow.split(
            "      - name: Retain Pass 206 full diagnostic even when inherited membrane rejects",
            1,
        )[1]
        self.assertIn("if: always()", retained)
        for artifact in (
            "PASS205_NATIVE_LINEAGE_REJECTION_JUNIT.xml",
            "PASS205_NATIVE_DYNAMIC_DEPENDENCIES.txt",
            "PASS205_NATIVE_EXPORTED_SYMBOLS.txt",
        ):
            self.assertIn("evidence/pass205-ci/" + artifact, retained)
        self.assertNotIn("continue-on-error: true", workflow)

    def test_live_diagnostic_dependency_ownership_is_symmetric(self):
        text = PRODUCTION.read_text(encoding="utf-8")
        pull, push = text.split("  push:", 1)
        push = push.split("  workflow_dispatch:", 1)[0]
        for source in (pull, push):
            for path in (
                "tools/hhs_pr914_pass206_live_diagnostic_receipt_v1.py",
                "tools/hhs_pr914_pass205_bridge_ordered_history_v1.py",
                "tools/hhs_pr914_pass205_bridge_scope_attestation_v1.py",
                "tests/test_hhs_pr914_pass205_bridge_scope_attestation_v1.py",
                "contracts/architecture/HHS_PR914_PASS205_BRIDGE_SUCCESSION_CANDIDATE_V1.json",
                "hhs_runtime/hhs_pass206_cumulative_enforcement_v1.py",
                "hhs_runtime/hhs_pass219_cumulative_pass_membrane_i118_pass206.py",
                "hhs_runtime/hhs_pass219_cumulative_pass_membrane_i119_pass205.py",
                "tests/pass220/test_pass220_hash216_c_python_lineage_parity_v1.py",
                "hhs_runtime/pass219/lane5_penrose8_hash216_loshu_bridge.py",
                "hhs_runtime/src/hhs_hash216.c",
                "hhs_runtime/include/hhs_hash216.h",
                "tests/test_hhs_pass205_governed_continuation_v2.py",
                "tests/test_hhs_pass205_transport_and_retrieval_v1.py",
                "contracts/pass206/**",
                "artifacts/pass206/**",
            ):
                self.assertIn("'" + path + "'", source)

    def test_inherited_fixtures_represent_full_native_dependency_set(self):
        source = FRESHNESS.read_text(encoding="utf-8")
        self.assertIn("build_recipe = root /", source)
        self.assertIn('"hhs_pass205_continuation_bridge.py"', source)
        self.assertIn("os.utime(path", source)


if __name__ == "__main__":
    unittest.main()
