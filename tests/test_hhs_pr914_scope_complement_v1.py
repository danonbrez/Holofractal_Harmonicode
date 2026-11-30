"""Executable negative and positive cases for PR914 exact-tree scope checks."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

MODULE_PATH = Path(__file__).resolve().parents[1] / "tools" / "hhs_pr914_scope_complement_v1.py"
spec = importlib.util.spec_from_file_location("scope_complement", MODULE_PATH)
scope = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scope)


class ScopeComplementTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.repo = Path(self.dir.name)
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Scope Test")
        (self.repo / "manuscript.md").write_bytes(b"unchanged manuscript\n")
        (self.repo / "native.c").write_bytes(b"int x = 1;\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        self.before = self.git("rev-parse", "HEAD").strip()
        self.base_op = {
            "operation_id": "exact-tree-test",
            "before_commit": self.before,
            "after_commit": None,
            "attention_scope_A_t": ["native.c"],
            "authorized_free_parameters_Theta_auth_t": ["native.c"],
            "activated_parameters_Theta_act_t": ["native.c"],
            "effective_mutable_scope_Theta_eff_t": ["native.c"],
            "append_only_history_receipt_paths": [],
            "scope_authority_reference": "test-only:declaration",
        }

    def git(self, *args):
        p = subprocess.run(["git", "-C", str(self.repo), *args],
                           check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return p.stdout.decode("utf-8", "surrogateescape")

    def commit(self, msg="next"):
        self.git("add", "-A")
        self.git("commit", "-qm", msg)
        return self.git("rev-parse", "HEAD").strip()

    def assess(self, **kwargs):
        op = {**self.base_op, "after_commit": self.git("rev-parse", "HEAD").strip(), **kwargs}
        return scope.evaluate(self.repo, op)

    def test_authorized_mutation_preserves_full_complement(self):
        (self.repo / "native.c").write_bytes(b"int x = 2;\n")
        self.commit()
        r = self.assess()
        self.assertTrue(r["scope_complement_observed"])
        self.assertTrue(all(x["identical"] for x in r["complement_manifest"]))
        self.assertEqual([x["path"] for x in r["mutation_support"]], ["native.c"])
        self.assertFalse(r["authorization_independently_verified"])
        self.assertFalse(r["g2_complete"])

    def test_manuscript_deletion_is_blocked_even_if_not_attended(self):
        (self.repo / "manuscript.md").unlink()
        self.commit()
        r = self.assess()
        self.assertIn("SCOPE_COMPLEMENT_MUTATED", r["blockers"])
        self.assertEqual(r["mutation_support"][0]["path"], "manuscript.md")
        self.assertFalse(r["mutation_support"][0]["in_effective_scope"])

    def test_outside_addition_is_not_hidden_by_changed_file_focus(self):
        (self.repo / "extra.txt").write_text("extra")
        self.commit()
        self.assertIn("SCOPE_COMPLEMENT_MUTATED", self.assess()["blockers"])

    def test_mode_changes_are_detected(self):
        (self.repo / "manuscript.md").chmod(0o755)
        self.commit()
        self.assertIn("SCOPE_COMPLEMENT_MUTATED", self.assess()["blockers"])

    def test_newline_and_tab_paths_are_exact(self):
        name = "odd\tname\n.txt"
        (self.repo / name).write_bytes(b"data")
        self.commit()
        r = self.assess()
        self.assertIn(name, [x["path"] for x in r["mutation_support"]])
        self.assertIn("SCOPE_COMPLEMENT_MUTATED", r["blockers"])

    def test_history_append_is_separate_but_cannot_overwrite(self):
        (self.repo / "receipt.json").write_text('{"ok": true}')
        self.commit()
        r = self.assess(append_only_history_receipt_paths=["receipt.json"])
        self.assertTrue(r["scope_complement_observed"])
        self.assertEqual(len(r["append_only_history_changes"]), 1)
        self.assertFalse(any(x["path"] == "receipt.json" for x in r["mutation_support"]))

    def test_history_cannot_rewrite_existing_record(self):
        (self.repo / "manuscript.md").write_text("changed")
        self.commit()
        r = self.assess(append_only_history_receipt_paths=["manuscript.md"])
        self.assertIn("SCOPE_HISTORY_APPEND_ONLY_VIOLATION", r["blockers"])

    def test_activation_must_be_inside_attention(self):
        with self.assertRaisesRegex(scope.ScopeError, "SCOPE_ATTENTION_AUTHORITY_CONFLATED"):
            self.assess(attention_scope_A_t=[])

    def test_effective_scope_must_match_intersection(self):
        with self.assertRaisesRegex(scope.ScopeError, "SCOPE_EFFECTIVE_MUTATION_UNDECLARED"):
            self.assess(effective_mutable_scope_Theta_eff_t=[])

    def test_empty_or_unrecognized_domains_fail_closed(self):
        with self.assertRaisesRegex(scope.ScopeError, "SCOPE_DOMAIN_INVALID"):
            self.assess(attention_scope_A_t=None)
        with self.assertRaisesRegex(scope.ScopeError, "SCOPE_DOMAIN_HAS_UNKNOWN_PATH"):
            self.assess(activated_parameters_Theta_act_t=["unknown.txt"],
                        attention_scope_A_t=["unknown.txt"],
                        authorized_free_parameters_Theta_auth_t=["unknown.txt"],
                        effective_mutable_scope_Theta_eff_t=["unknown.txt"])


if __name__ == "__main__":
    unittest.main()
