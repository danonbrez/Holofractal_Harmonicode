"""Focused exact Git-object recovery tests; no admission or release claims."""
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

MOD = Path(__file__).resolve().parents[1] / "tools" / "hhs_pr914_git_state_recovery_v1.py"
spec = importlib.util.spec_from_file_location("git_state_recovery", MOD)
recovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recovery)


class ExactRecoveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Git Recovery Test")
        self.git("config", "user.email", "test@example.invalid")
        (self.repo / "novel.md").write_bytes(b"original narrative bytes\n")
        self.commit("initial")
        self.base = self.git("rev-parse", "HEAD").strip()
        self.default_branch = self.git("branch", "--show-current").strip()

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.decode("utf-8")

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD").strip()

    def test_exact_blob_tree_and_commit_are_read_back(self):
        receipt = recovery.recover_state(self.repo, self.base)
        self.assertTrue(receipt["snapshot_object_bytes_recovered"])
        self.assertEqual(receipt["parents_ordered"], [])
        self.assertEqual([e["path"] for e in receipt["tree_entries"]], ["novel.md"])
        self.assertEqual({r["type"] for r in receipt["object_receipts"]},
                         {"commit", "tree", "blob"})
        self.assertTrue(all(r["exact_bytes_rehashed"] for r in receipt["object_receipts"]))
        self.assertFalse(receipt["complete_ancestral_history_recovered"])
        self.assertFalse(receipt["authorization_independently_verified"])

    def test_ordered_merge_parent_identities_retained(self):
        self.git("checkout", "-qb", "other")
        (self.repo / "other.txt").write_text("other")
        other = self.commit("other")
        self.git("checkout", "-q", self.default_branch)
        (self.repo / "native.c").write_text("int x = 1;")
        first = self.commit("first")
        self.git("merge", "--no-ff", "-qm", "merge", "other")
        merged = self.git("rev-parse", "HEAD").strip()
        receipt = recovery.recover_state(self.repo, merged)
        self.assertEqual(receipt["parents_ordered"], [first, other])
        self.assertTrue(receipt["snapshot_object_bytes_recovered"])
        self.assertFalse(receipt["complete_ancestral_history_recovered"])

    def test_symlink_blob_bytes_recovered_without_following_target(self):
        os.symlink("novel.md", self.repo / "link")
        head = self.commit("symlink")
        receipt = recovery.recover_state(self.repo, head)
        entry = next(x for x in receipt["tree_entries"] if x["path"] == "link")
        self.assertEqual(entry["mode"], "120000")
        self.assertTrue(receipt["snapshot_object_bytes_recovered"])

    def test_gitlink_is_an_external_unverified_recovery_dependency(self):
        self.git("update-index", "--add", "--cacheinfo", "160000", self.base, "vendor/module")
        self.git("commit", "-qm", "add external gitlink")
        head = self.git("rev-parse", "HEAD").strip()
        receipt = recovery.recover_state(self.repo, head)
        self.assertIn("RECOVERY_EXTERNAL_GITLINK_CONTENT_UNVERIFIED", receipt["blockers"])
        self.assertFalse(receipt["snapshot_object_bytes_recovered"])
        self.assertEqual(receipt["external_gitlinks"][0]["path"], "vendor/module")

    def test_raw_non_utf8_path_keeps_exact_byte_identity(self):
        path = os.fsencode(str(self.repo)) + b"/raw-\xff.bin"
        with open(path, "wb") as handle:
            handle.write(b"raw")
        head = self.commit("raw name")
        receipt = recovery.recover_state(self.repo, head)
        entry = next(x for x in receipt["tree_entries"] if x["path"].startswith("raw-"))
        self.assertEqual(os.fsencode(entry["path"]), b"raw-\xff.bin")
        self.assertTrue(receipt["snapshot_object_bytes_recovered"])

    def test_unrecoverable_local_object_fails_closed(self):
        original = recovery.verify_object
        def missing(repo, oid, kind, algorithm):
            if kind == "blob":
                raise recovery.RecoveryError("RECOVERY_GIT_OBJECT_UNAVAILABLE:simulated")
            return original(repo, oid, kind, algorithm)
        with mock.patch.object(recovery, "verify_object", side_effect=missing):
            receipt = recovery.recover_state(self.repo, self.base)
        self.assertIn("RECOVERY_GIT_OBJECT_UNAVAILABLE", receipt["blockers"])
        self.assertFalse(receipt["snapshot_object_bytes_recovered"])

    def test_recursive_linear_history_preserves_every_state(self):
        (self.repo / "novel.md").write_bytes(b"intermediate, full-resolution text")
        middle = self.commit("revision")
        (self.repo / "novel.md").write_bytes(b"original narrative bytes\n")
        final = self.commit("restoration")
        r = recovery.recover_ancestry(self.repo, final)
        self.assertEqual(r["ancestry_order"], [self.base, middle, final])
        self.assertEqual(r["state_count"], 3)
        self.assertTrue(r["source_database_ancestry_objects_verified"])
        self.assertTrue(r["all_ordered_parent_states_observed"])
        self.assertFalse(r["independent_durable_reconstruction_verified"])
        self.assertFalse(r["authorization_independently_verified"])
        self.assertFalse(r["g2_complete"])
        states = {v["commit"]: v for v in r["states"]}
        self.assertNotEqual(states[middle]["tree"], states[final]["tree"])

    def test_recursive_merge_preserves_parent_order_and_shared_ancestors(self):
        self.git("checkout", "-qb", "other")
        (self.repo / "other.txt").write_text("other")
        other = self.commit("branch")
        self.git("checkout", "-q", self.default_branch)
        (self.repo / "native.c").write_text("int x = 2;")
        first = self.commit("first")
        self.git("merge", "--no-ff", "-qm", "merge", "other")
        merged = self.git("rev-parse", "HEAD").strip()
        r = recovery.recover_ancestry(self.repo, merged)
        self.assertEqual(r["state_count"], 4)
        self.assertEqual(set(r["ancestry_order"]), {self.base, other, first, merged})
        self.assertEqual(r["states"][-1]["parents_ordered"], [first, other])
        self.assertTrue(r["source_database_ancestry_objects_verified"])
        self.assertEqual(r["states"][0]["commit"], self.base)

    def test_recursive_gitlink_preserves_external_dependency_blocker(self):
        self.git("update-index", "--add", "--cacheinfo", "160000", self.base, "vendor/module")
        # Preserve the staged gitlink: a generic git add -A without a checked
        # out submodule would otherwise remove the synthetic index entry.
        self.git("commit", "-qm", "external dependency")
        head = self.git("rev-parse", "HEAD").strip()
        r = recovery.recover_ancestry(self.repo, head)
        self.assertIn("RECOVERY_EXTERNAL_GITLINK_CONTENT_UNVERIFIED", r["blockers"])
        self.assertFalse(r["source_database_ancestry_objects_verified"])

    def test_recursive_missing_parent_fails_closed(self):
        (self.repo / "next.txt").write_text("next")
        head = self.commit("next")
        original = recovery._raw_ordered_parents
        def altered(repo, sha):
            if sha == head:
                return ["a" * 40]
            return original(repo, sha)
        with mock.patch.object(recovery, "_raw_ordered_parents", side_effect=altered):
            with self.assertRaises(recovery.RecoveryError):
                recovery.recover_ancestry(self.repo, head)

    def test_recursive_duplicate_parent_rejected(self):
        with mock.patch.object(recovery, "_raw_ordered_parents",
                               return_value=[self.base, self.base]):
            with self.assertRaisesRegex(recovery.RecoveryError, "RECOVERY_ANCESTRY_CYCLE"):
                recovery.recover_ancestry(self.repo, self.base)

    def test_external_git_object_directory_cannot_supply_missing_commit(self):
        # A clean repository has no local objects. Inheriting
        # GIT_OBJECT_DIRECTORY from the original would silently backfill it.
        empty = self.repo.parent / "empty-object-store"
        subprocess.run(["git", "init", "--bare", "-q", str(empty)], check=True)
        with mock.patch.dict(os.environ, {
            "GIT_OBJECT_DIRECTORY": str(self.repo / ".git" / "objects"),
            "GIT_ALTERNATE_OBJECT_DIRECTORIES": str(self.repo / ".git" / "objects"),
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "extensions.partialClone",
            "GIT_CONFIG_VALUE_0": "origin",
        }):
            with self.assertRaisesRegex(
                    recovery.RecoveryError, "RECOVERY_GIT_OBJECT_UNAVAILABLE"):
                recovery.recover_state(empty, self.base)

    def test_git_object_reads_ignore_poisoned_inherited_git_settings(self):
        with mock.patch.dict(os.environ, {
            "GIT_OBJECT_DIRECTORY": str(self.repo / "no-such-objects"),
            "GIT_ALTERNATE_OBJECT_DIRECTORIES": str(self.repo / "no-such-alternates"),
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "core.repositoryformatversion",
            "GIT_CONFIG_VALUE_0": "99",
        }):
            result = recovery.recover_state(self.repo, self.base)
        self.assertTrue(result["snapshot_object_bytes_recovered"])

    def test_missing_commit_fails_closed(self):
        with self.assertRaises(recovery.RecoveryError):
            recovery.recover_state(self.repo, "a" * 40)


if __name__ == "__main__":
    unittest.main()
