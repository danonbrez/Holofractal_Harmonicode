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

    def test_inherited_fixtures_represent_full_native_dependency_set(self):
        source = FRESHNESS.read_text(encoding="utf-8")
        self.assertIn("build_recipe = root /", source)
        self.assertIn('"hhs_pass205_continuation_bridge.py"', source)
        self.assertIn("os.utime(path", source)


if __name__ == "__main__":
    unittest.main()
