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
        self.default_branch = self.git("branch", "--show-current").strip()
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

    def test_replacement_commit_cannot_hide_protected_edit(self):
        (self.repo / "manuscript.md").write_bytes(b"altered manuscript\n")
        child = self.commit()
        expected = self.assess()
        self.assertIn("SCOPE_COMPLEMENT_MUTATED", expected["blockers"])
        sibling = self.git("commit-tree", self.before + "^{tree}", "-p", self.before,
                           "-m", "unchanged sibling").strip()
        self.git("replace", child, sibling)
        self.assertEqual(self.assess(), expected)
        self.assertEqual(self.git("rev-parse", "refs/replace/" + child).strip(), sibling)

    def test_replacement_tree_cannot_hide_protected_deletion(self):
        (self.repo / "manuscript.md").unlink()
        child = self.commit()
        expected = self.assess()
        self.assertIn("SCOPE_COMPLEMENT_MUTATED", expected["blockers"])
        self.git("replace", child + "^{tree}", self.before + "^{tree}")
        self.assertEqual(self.assess(), expected)

    def test_replacement_cannot_collapse_ordered_merge_parents(self):
        self.git("checkout", "-qb", "other")
        (self.repo / "manuscript.md").write_bytes(b"other branch\n")
        other = self.commit()
        self.git("checkout", "-q", self.default_branch)
        (self.repo / "native.c").write_bytes(b"int x = 2;\n")
        first = self.commit()
        self.git("merge", "--no-ff", "-qm", "merge", "other")
        merge = self.git("rev-parse", "HEAD").strip()
        expected = self.assess(before_commit=first)
        self.assertEqual(expected["after_parent_commits_ordered"], [first, other])
        substitute = self.git("commit-tree", merge + "^{tree}", "-p", first,
                              "-m", "single parent").strip()
        self.git("replace", merge, substitute)
        self.assertEqual(self.assess(before_commit=first), expected)

    def test_other_collectors_preserve_original_tree_and_object_bytes(self):
        from tools import hhs_pr914_git_state_recovery_v1 as recovery
        from tools import hhs_pr914_git_bundle_reconstruction_v1 as reconstruction
        from tools import hhs_pr914_isolated_bundle_replay_v1 as replay
        from tools import hhs_pr914_pass205_bridge_ordered_history_v1 as history
        from tools import hhs_pr914_pass205_bridge_scope_attestation_v1 as attestation
        from tools import hhs_pr914_pass205_bridge_succession_probe_v1 as succession
        from tools import hhs_pr914_pass206_live_diagnostic_receipt_v1 as diagnostic

        (self.repo / "manuscript.md").write_bytes(b"changed manuscript\n")
        child = self.commit()
        expected = self.git("rev-parse", child + ":manuscript.md").strip()
        sibling = self.git("commit-tree", self.before + "^{tree}", "-p", self.before,
                           "-m", "unchanged sibling").strip()
        self.git("replace", child, sibling)
        for read in (history._run, attestation._git, succession.git, diagnostic._git,
                     recovery.git, reconstruction._run, replay.run):
            with self.subTest(collector=read.__module__):
                prefix = ("git", "-C", str(self.repo)) if read in (reconstruction._run, replay.run) else (self.repo,)
                observed = read(*prefix, "rev-parse", child + ":manuscript.md")
                if isinstance(observed, bytes):
                    observed = observed.decode("ascii")
                self.assertEqual(observed.strip(), expected)
        algorithm = self.git("rev-parse", "--show-object-format").strip()
        self.assertTrue(recovery.verify_object(self.repo, child, "commit", algorithm)["exact_bytes_rehashed"])
        self.assertEqual(self.git("rev-parse", "refs/replace/" + child).strip(), sibling)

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
        self.assertFalse(r["scope_complement_observed"])
        self.assertIn("SCOPE_HISTORY_DESIGNATION_UNVERIFIED", r["blockers"])
        self.assertIn("SCOPE_COMPLEMENT_MUTATED", r["blockers"])
        self.assertEqual(len(r["append_only_history_changes"]), 1)
        self.assertTrue(any(x["path"] == "receipt.json" for x in r["mutation_support"]))
        self.assertFalse(r["history_designation_independently_verified"])

    def test_history_cannot_rewrite_existing_record(self):
        (self.repo / "manuscript.md").write_text("changed")
        self.commit()
        r = self.assess(append_only_history_receipt_paths=["manuscript.md"])
        self.assertIn("SCOPE_HISTORY_APPEND_ONLY_VIOLATION", r["blockers"])

    def test_history_label_cannot_hide_arbitrary_added_file(self):
        (self.repo / "unexpected.json").write_text("not a receipt")
        self.commit()
        r = self.assess(append_only_history_receipt_paths=["unexpected.json"])
        self.assertIn("SCOPE_HISTORY_DESIGNATION_UNVERIFIED", r["blockers"])
        self.assertIn("SCOPE_COMPLEMENT_MUTATED", r["blockers"])
        self.assertEqual(r["mutation_support"][0]["path"], "unexpected.json")

    def test_symlink_target_changes_are_detected(self):
        import os
        target = self.repo / "document.link"
        os.symlink("manuscript.md", target)
        self.commit("symlink base")
        base = self.git("rev-parse", "HEAD").strip()
        target.unlink()
        os.symlink("native.c", target)
        self.commit("symlink target changed")
        r = self.assess(before_commit=base)
        rec = next(x for x in r["mutation_support"] if x["path"] == "document.link")
        self.assertEqual(rec["before"]["mode"], "120000")
        self.assertNotEqual(rec["before"]["oid"], rec["after"]["oid"])
        self.assertIn("SCOPE_COMPLEMENT_MUTATED", r["blockers"])

    def test_gitlink_changes_are_detected(self):
        # Populate two legitimate commit IDs as submodule gitlink targets.
        target_a = self.before
        (self.repo / "native.c").write_text("int x = 4;")
        target_b = self.commit("submodule target")
        self.git("update-index", "--add", "--cacheinfo", "160000", target_a, "vendor/module")
        self.git("commit", "-qm", "gitlink base")
        base = self.git("rev-parse", "HEAD").strip()
        self.git("update-index", "--add", "--cacheinfo", "160000", target_b, "vendor/module")
        self.git("commit", "-qm", "gitlink moved")
        r = self.assess(before_commit=base)
        rec = next(x for x in r["mutation_support"] if x["path"] == "vendor/module")
        self.assertEqual(rec["before"]["mode"], "160000")
        self.assertEqual(rec["before"]["type"], "commit")
        self.assertEqual(rec["after"]["oid"], target_b)
        self.assertIn("SCOPE_COMPLEMENT_MUTATED", r["blockers"])

    def test_non_utf8_git_filename_preserves_byte_identity(self):
        import os
        raw_name = b"invalid-\\xff.bin".replace(b"\\xff", bytes([255]))
        raw_path = os.fsencode(str(self.repo)) + b"/" + raw_name
        with open(raw_path, "wb") as fh:
            fh.write(b"source bytes")
        self.commit()
        r = self.assess()
        original = raw_name.decode("utf-8", "surrogateescape")
        rec = next(x for x in r["mutation_support"] if x["path"] == original)
        self.assertEqual(rec["after"]["mode"], "100644")
        self.assertIn("SCOPE_COMPLEMENT_MUTATED", r["blockers"])
        self.assertIn("observation_sha256", r)

    def test_skipped_intermediate_transition_fails_closed(self):
        (self.repo / "manuscript.md").unlink()
        intermediate = self.commit("temporary deletion")
        (self.repo / "manuscript.md").write_bytes(b"unchanged manuscript\n")
        self.commit("restoration")
        r = self.assess()
        self.assertIn("SCOPE_OPERATION_PARENT_MISMATCH", r["blockers"])
        self.assertFalse(r["before_is_direct_parent"])
        self.assertNotEqual(intermediate, self.before)

    def test_direct_parent_identity_is_recorded(self):
        (self.repo / "native.c").write_text("int x = 12;")
        self.commit()
        r = self.assess()
        self.assertTrue(r["before_is_direct_parent"])
        self.assertEqual(r["after_parent_commits_ordered"], [self.before])
        self.assertNotIn("SCOPE_OPERATION_PARENT_MISMATCH", r["blockers"])

    def test_merge_parent_order_preserved_and_requires_multi_parent_recovery(self):
        self.git("checkout", "-qb", "other")
        (self.repo / "side.txt").write_text("side")
        self.commit("side")
        self.git("checkout", "-q", self.default_branch)
        (self.repo / "native.c").write_text("int x = 9;")
        first_parent = self.commit("main-side")
        self.git("merge", "--no-ff", "-qm", "merge two parents", "other")
        r = self.assess(before_commit=first_parent)
        self.assertEqual(len(r["after_parent_commits_ordered"]), 2)
        self.assertEqual(r["after_parent_commits_ordered"][0], first_parent)
        self.assertIn("SCOPE_MULTI_PARENT_RECOVERY_UNVERIFIED", r["blockers"])
        self.assertIn("SCOPE_COMPLEMENT_MUTATED", r["blockers"])

    def test_merge_each_parent_has_independent_exact_tree_complement(self):
        self.git("checkout", "-qb", "other")
        (self.repo / "manuscript.md").write_text("other branch edits narrative")
        second_parent = self.commit("other modifies manuscript")
        self.git("checkout", "-q", self.default_branch)
        (self.repo / "native.c").write_text("int x = 123;")
        first_parent = self.commit("first modifies native")
        self.git("merge", "--no-ff", "-qm", "merge unrelated edits", "other")
        r = self.assess(before_commit=first_parent)
        self.assertTrue(r["all_parent_tree_edges_observed"])
        self.assertEqual(r["after_parent_commits_ordered"], [first_parent, second_parent])
        self.assertEqual([x["parent_commit"] for x in r["ordered_parent_observations"]],
                         [first_parent, second_parent])
        first, second = r["ordered_parent_observations"]
        self.assertIn("manuscript.md", [x["path"] for x in first["mutation_support"]])
        self.assertIn("native.c", [x["path"] for x in second["mutation_support"]])
        self.assertIn("SCOPE_COMPLEMENT_MUTATED", first["blockers"])
        # The second-parent edge changes native.c inside the declared effective
        # scope: record the mutation without inventing a complement violation.
        self.assertEqual(second["blockers"], [])
        self.assertTrue(any(x["path"] == "native.c" and x["in_effective_scope"]
                            for x in second["mutation_support"]))
        self.assertIn("SCOPE_MULTI_PARENT_RECOVERY_UNVERIFIED", r["blockers"])

    def test_hidden_second_parent_change_detected_despite_clean_first_edge(self):
        self.git("checkout", "-qb", "other")
        (self.repo / "manuscript.md").write_text("different in second parent")
        other = self.commit("other-only modified manuscript")
        self.git("checkout", "-q", self.default_branch)
        (self.repo / "native.c").write_text("int x = 42;")
        first = self.commit("first changes native")
        # Merge has a conflict on neither path, yielding other-branch manuscript.
        self.git("merge", "--no-ff", "-qm", "merge second-parent content", "other")
        r = self.assess(before_commit=first)
        self.assertEqual(r["after_parent_commits_ordered"], [first, other])
        self.assertTrue(any(x["path"] == "native.c"
                            for x in r["ordered_parent_observations"][1]["mutation_support"]))
        self.assertEqual(r["ordered_parent_observations"][1]["blockers"], [])
        self.assertTrue(any(x["path"] == "native.c" and x["in_effective_scope"]
                            for x in r["ordered_parent_observations"][1]["mutation_support"]))
        self.assertIn("SCOPE_MULTI_PARENT_RECOVERY_UNVERIFIED", r["blockers"])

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
