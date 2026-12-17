"""Pass205 PR821 residual: exact-ABI linker and dependency ownership receipts."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/pass205-production-runtime.yml"
BRIDGE = ROOT / "hhs_python/runtime/hhs_pass205_continuation_bridge.py"
GUARD = ROOT / "hhs_python/runtime/hhs_pass205_native_freshness_guard.py"


class Pass205PR821Linkage(unittest.TestCase):
    def test_inherited_pass219_exact_abi_link_is_dependency_scoped(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        step = text.split("      - name: Validate Pass 219 I119 inherited Pass 205 exact ABI", 1)[1]
        step = step.split("      - name:", 1)[0]
        self.assertIn("-ffunction-sections -fdata-sections", step)
        self.assertEqual(step.count("-Wl,--gc-sections"), 2)
        self.assertIn("pass205-c -lcrypto", step)
        self.assertIn("pass205-cpp -lcrypto", step)
        self.assertIn("test_pass219_inherited_pass205_1_19.c", step)
        self.assertIn("test_pass219_inherited_pass205_1_19.cpp", step)

    def test_hash216_recipe_and_bridge_trigger_both_events(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        pull, push = text.split("  push:", 1)
        push = push.split("  workflow_dispatch:", 1)[0]
        for part in (pull, push):
            for path in ("hhs_runtime/src/hhs_hash216.c",
                         "hhs_runtime/include/hhs_hash216_bytes.h",
                         "hhs_python/runtime/hhs_pass205_native_freshness_guard.py",
                         "hhs_python/runtime/hhs_pass205_continuation_bridge.py"):
                self.assertIn("'" + path + "'", part)

    def test_delivery_and_production_callers_never_force_frozen_unlinked_builder(self):
        required = "build_pass205_native_linked_library(force=True)"
        deprecated = "build_native_library(force=True)"
        for source_path in (
            "scripts/pass205_production_validation.py",
            "deployment/digitalocean/guarded_auto_update/validate-candidate.sh",
            ".github/workflows/hhs-runtime-os-deploy.yml",
            ".github/workflows/pass205-production-runtime.yml",
            ".github/workflows/pass205-multimodal-continuation-contract.yml",
            ".github/workflows/pass205-repair-validation-base.yml",
            "docs/pass205/PRODUCTION_IMPLEMENTATION.md",
        ):
            with self.subTest(source=source_path):
                source = (ROOT / source_path).read_text(encoding="utf-8")
                self.assertIn(required, source)
                self.assertNotIn(deprecated, source)

    def test_frozen_bridge_stays_exact_and_external_builder_links_libcrypto(self):
        bridge = BRIDGE.read_text(encoding="utf-8")
        linker = (ROOT / "hhs_python/runtime/hhs_pass205_native_linked_build_v1.py").read_text()
        preflight = (ROOT / "hhs_python/runtime/__init__.py").read_text()
        self.assertIn('str(source), str(hash_source), "-o", str(output)', bridge)
        self.assertNotIn('"-lcrypto"', bridge)
        self.assertIn('str(source), str(hash_source), "-o", str(temp_path), "-lcrypto"', linker)
        self.assertIn("build_pass205_native_linked_library()", preflight)
        guard = GUARD.read_text(encoding="utf-8")
        for source in ("hhs_pass205_continuation.c", "hhs_pass205_continuation.h",
                       "hhs_hash216.c", "hhs_hash216.h",
                       "hhs_pass205_continuation_bridge.py",
                       "hhs_pass205_native_linked_build_v1.py"):
            self.assertIn(source, guard)


if __name__ == "__main__":
    unittest.main()
