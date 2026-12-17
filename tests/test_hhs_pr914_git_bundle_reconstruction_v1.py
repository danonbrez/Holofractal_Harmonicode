"""Clean Git object-store reconstruction from supplied exact-source bundle."""
import hashlib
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

    def checksum(self, bundle):
        return hashlib.sha256(bundle.read_bytes()).hexdigest()

    def bundle(self):
        path = self.folder / "retained.bundle"
        self.git("bundle", "create", str(path), "--all")
        return path

    def test_linear_history_reconstructs_exact_original_bytes(self):
        (self.repo / "novel.md").write_bytes(b"intermediate\0state\n")
        interim = self.commit("intermediate")
        (self.repo / "novel.md").write_bytes(b"original narrative bytes\n")
        latest = self.commit("restored")
        retained = self.bundle()
        r = bundle_recovery.reconstruct(self.repo, retained, latest, self.checksum(retained))
        self.assertTrue(r["clean_store_reconstruction_verified"])
        self.assertTrue(r["retained_bundle_checksum_matches"])
        self.assertFalse(r["bundle_checksum_authority_independently_verified"])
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
        retained = self.bundle()
        r = bundle_recovery.reconstruct(self.repo, retained, head, self.checksum(retained))
        self.assertTrue(r["clean_store_reconstruction_verified"])
        self.assertEqual(r["source_state_count"], 4)
        self.assertEqual(r["ordered_parent_states"][-1]["parents_ordered"], [first, other])

    def test_changed_bundle_bytes_are_rejected_before_reconstruction(self):
        retained = self.bundle()
        original = self.checksum(retained)
        with retained.open("ab") as handle:
            handle.write(b"tampering")
        with self.assertRaisesRegex(bundle_recovery.recovery.RecoveryError,
                                    "RECOVERY_RETAINED_BUNDLE_SHA256_MISMATCH"):
            bundle_recovery.reconstruct(self.repo, retained, self.root, original)

    def test_missing_or_malformed_checksum_fails_closed(self):
        retained = self.bundle()
        for expected in ("", "a" * 40, "not-a-sha256", "A" * 64):
            with self.subTest(expected=expected):
                with self.assertRaisesRegex(bundle_recovery.recovery.RecoveryError,
                                            "RECOVERY_EXPECTED_BUNDLE_SHA256_REQUIRED"):
                    bundle_recovery.reconstruct(self.repo, retained, self.root, expected)

    def test_missing_retained_bundle_fails_closed(self):
        with self.assertRaises((FileNotFoundError, bundle_recovery.recovery.RecoveryError)):
            bundle_recovery.reconstruct(self.repo, self.folder / "absent.bundle", self.root, "a" * 64)

    def test_bundle_missing_requested_head_fails_closed(self):
        old_bundle = self.bundle()
        (self.repo / "new.txt").write_text("new data")
        newer = self.commit("newer")
        with self.assertRaises(bundle_recovery.recovery.RecoveryError):
            bundle_recovery.reconstruct(self.repo, old_bundle, newer, self.checksum(old_bundle))


if __name__ == "__main__":
    unittest.main()
