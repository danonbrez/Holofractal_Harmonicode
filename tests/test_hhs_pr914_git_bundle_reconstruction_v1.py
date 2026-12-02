"""Clean Git object-store reconstruction from supplied exact-source bundle."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

MOD = Path(__file__).resolve().parents[1] / "tools" / "hhs_pr914_git_bundle_reconstruction_v1.py"
spec = importlib.util.spec_from_file_location("bundle_reconstruction", MOD)
bundle_recovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bundle_recovery)


class BundleReconstructionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.repo = self.folder / "source"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Recovery Test")
        (self.repo / "novel.md").write_bytes(b"original narrative bytes\n")
        self.commit("initial")
        self.root = self.git("rev-parse", "HEAD").strip()
        self.branch = self.git("branch", "--show-current").strip()

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args],
                              check=True, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE).stdout.decode("utf-8").strip()

    def commit(self, msg):
        self.git("add", "-A")
        self.git("commit", "-qm", msg)
        return self.git("rev-parse", "HEAD")

    def bundle(self):
        path = self.folder / "retained.bundle"
        self.git("bundle", "create", str(path), "--all")
        return path

    def test_linear_history_reconstructs_exact_original_bytes(self):
        (self.repo / "novel.md").write_bytes(b"intermediate\0state\n")
        interim = self.commit("intermediate")
        (self.repo / "novel.md").write_bytes(b"original narrative bytes\n")
        latest = self.commit("restored")
        r = bundle_recovery.reconstruct(self.repo, self.bundle(), latest)
        self.assertTrue(r["clean_store_reconstruction_verified"])
        self.assertEqual(r["source_state_count"], 3)
        self.assertEqual(r["reconstructed_state_count"], 3)
        self.assertEqual(r["ordered_parent_states"][-1]["parents_ordered"], [interim])
        self.assertEqual(r["blockers"], [])
        self.assertFalse(r["retained_bundle_storage_durability_verified"])
        self.assertFalse(r["g2_complete"])

    def test_merge_reconstructs_ordered_parent_states(self):
        self.git("checkout", "-qb", "other")
        (self.repo / "other.txt").write_text("other branch")
        other = self.commit("other")
        self.git("checkout", "-q", self.branch)
        (self.repo / "native.c").write_text("int x = 2;")
        first = self.commit("first")
        self.git("merge", "--no-ff", "-qm", "merge", "other")
        head = self.git("rev-parse", "HEAD")
        r = bundle_recovery.reconstruct(self.repo, self.bundle(), head)
        self.assertTrue(r["clean_store_reconstruction_verified"])
        self.assertEqual(r["source_state_count"], 4)
        self.assertEqual(r["ordered_parent_states"][-1]["parents_ordered"], [first, other])

    def test_missing_retained_bundle_fails_closed(self):
        with self.assertRaises((FileNotFoundError, bundle_recovery.recovery.RecoveryError)):
            bundle_recovery.reconstruct(self.repo, self.folder / "absent.bundle", self.root)

    def test_bundle_missing_requested_head_fails_closed(self):
        old_bundle = self.bundle()
        (self.repo / "new.txt").write_text("new data")
        newer = self.commit("newer")
        with self.assertRaises(bundle_recovery.recovery.RecoveryError):
            bundle_recovery.reconstruct(self.repo, old_bundle, newer)


if __name__ == "__main__":
    unittest.main()
