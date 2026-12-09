"""Exercise the exact ancestry recorder with a real Git merge and blob changes."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/hhs_pr914_pass205_bridge_ordered_history_v1.py"
spec = importlib.util.spec_from_file_location("bridge_ordered_history", MODULE)
history = importlib.util.module_from_spec(spec)
spec.loader.exec_module(history)
BRIDGE = "hhs_python/runtime/hhs_pass205_continuation_bridge.py"


class OrderedBridgeHistoryTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "repo"
        self.root.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "hhs-test@example.invalid")
        self.git("config", "user.name", "HHS Test")
        self.file = self.root / BRIDGE
        self.file.parent.mkdir(parents=True)
        self.file.write_text("original\n", encoding="utf-8")
        self.git("add", "--", BRIDGE)
        self.git("commit", "-q", "-m", "sealed predecessor")
        self.sealed = self.git("rev-parse", "HEAD")
        self.sealed_blob = self.git("rev-parse", "HEAD:" + BRIDGE)

        self.file.write_text("linking update\n", encoding="utf-8")
        self.git("add", "--", BRIDGE)
        self.git("commit", "-q", "-m", "first bridge successor")
        self.first = self.git("rev-parse", "HEAD")
        self.git("checkout", "-q", "-b", "feature")
        self.file.write_text("linking and freshness update\n", encoding="utf-8")
        self.git("add", "--", BRIDGE)
        self.git("commit", "-q", "-m", "second bridge successor")
        self.side = self.git("rev-parse", "HEAD")

        self.git("checkout", "-q", "main")
        (self.root / "unrelated.txt").write_text("preserved\n")
        self.git("add", "--", "unrelated.txt")
        self.git("commit", "-q", "-m", "other work")
        self.git("merge", "-q", "--no-ff", "feature", "-m", "integrated history")
        self.head = self.git("rev-parse", "HEAD")
        self.final_blob = self.git("rev-parse", "HEAD:" + BRIDGE)

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-C", str(self.root), *args], text=True
        ).strip()

    def capture(self, proposed=None):
        return history.collect(
            self.root,
            baseline=self.sealed,
            source_head=self.head,
            path=BRIDGE,
            expected_baseline_blob=self.sealed_blob,
            expected_head_blob=proposed or self.final_blob,
        )

    def test_full_ancestry_and_ordered_merge_parents(self):
        receipt = self.capture()
        self.assertTrue(receipt["sealed_ancestor_of_source"])
        self.assertTrue(receipt["source_ancestor_of_tested_checkout"])
        self.assertEqual(receipt["commit_count"], 4)
        commits = [row["commit"] for row in receipt["ordered_commit_states"]]
        self.assertEqual(set(commits), {self.first, self.side, self.head,
                                        self.git("rev-parse", "HEAD^1")})
        for row in receipt["ordered_commit_states"]:
            for parent in row["ordered_parents"]:
                if parent in commits:
                    self.assertLess(commits.index(parent), commits.index(row["commit"]))
        merge = receipt["ordered_commit_states"][-1]
        self.assertEqual(merge["commit"], self.head)
        self.assertEqual(len(merge["ordered_parents"]), 2)
        self.assertEqual(merge["parent_bridge_blobs"][1], self.final_blob)
        self.assertEqual(merge["bridge_blob"], self.final_blob)
        self.assertTrue(merge["changed_from_parents"])

    def test_exact_blob_lineage_not_succession_authorization(self):
        receipt = self.capture()
        self.assertGreaterEqual(receipt["path_change_count"], 2)
        self.assertEqual(receipt["sealed_blob"], self.sealed_blob)
        self.assertEqual(receipt["proposed_blob"], self.final_blob)
        self.assertFalse(receipt["core_succession_authorized"])
        self.assertFalse(receipt["candidate_promotion_authorized"])
        self.assertEqual(receipt["blockers"], ["PASS205_BRIDGE_SUCCESSION_NOT_AUTHORIZED"])

    def test_mismatched_proposed_blob_fails_closed(self):
        receipt = self.capture(proposed="f" * 40)
        self.assertIn("PASS205_BRIDGE_PROPOSED_BLOB_MISMATCH", receipt["blockers"])
        self.assertFalse(receipt["candidate_promotion_authorized"])


if __name__ == "__main__":
    unittest.main()
