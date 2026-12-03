"""Multi-ref retained-only replay; no claim of environment-enforced isolation."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "tools" / "hhs_pr914_isolated_bundle_replay_v1.py"
spec = importlib.util.spec_from_file_location("replay_probe", SOURCE)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class RetainedReplayTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / "source"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Replay Test")
        (self.repo / "novel.md").write_bytes(b"original full resolution\n")
        self.commit("initial")
        self.initial = self.git("rev-parse", "HEAD").strip()
        self.main = self.git("branch", "--show-current").strip()

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args],
                              check=True, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE).stdout.decode().strip()

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD").strip()

    def anchor(self, registration):
        return hashlib.sha256(registration.read_bytes()).hexdigest()

    def prepare(self):
        # Registration is deliberately generated BEFORE source removal.
        self.git("checkout", "-qb", "unmerged")
        (self.repo / "branch.txt").write_bytes(b"branch-only")
        self.commit("unmerged state")
        self.git("checkout", "-q", self.main)
        (self.repo / "novel.md").write_bytes(b"intermediate with \0 byte")
        self.commit("intermediate")
        (self.repo / "novel.md").write_bytes(b"original full resolution\n")
        self.commit("restored")
        self.git("tag", "historical-snapshot", self.initial)
        bundle = self.root / "retained.bundle"
        self.git("bundle", "create", str(bundle), "--all")
        raw_refs = subprocess.run(["git", "bundle", "list-heads", str(bundle)],
                                  check=True, capture_output=True).stdout.decode("ascii").splitlines()
        refs = dict((line.split(" ", 1)[1], line.split(" ", 1)[0]) for line in raw_refs)
        states = {}
        for sha in set(refs.values()):
            observation = probe.mod.recover_ancestry(self.repo, sha)
            for item in observation["states"]:
                states[item["commit"]] = {
                    "tree": item["tree"],
                    "parents_ordered": item["parents_ordered"],
                    "observation_sha256": item["observation_sha256"],
                }
        reg = {"schema": "HHS_PR914_PREREGISTERED_MULTIREF_EXPECTATIONS_V1",
               "retained_artifact": {"sha256": probe.hash_file(bundle)[0],
                                     "size_bytes": bundle.stat().st_size},
               "refs": refs, "states": states}
        registration = self.root / "registration.json"
        registration.write_text(json.dumps(reg), encoding="utf-8")
        return bundle, registration, reg

    def test_source_deleted_before_replay_and_multiple_refs_restore(self):
        bundle, registration, reg = self.prepare()
        # Freeze the expectation identity before making the source unavailable.
        anchored = self.anchor(registration)
        shutil.rmtree(self.repo)
        result = probe.replay(bundle, registration, anchored)
        self.assertTrue(result["registered_states_exact"])
        self.assertTrue(result["registered_refs_exact"])
        self.assertEqual(result["registered_state_count"], len(reg["states"]))
        self.assertGreaterEqual(result["registered_state_count"], 4)
        self.assertFalse(result["source_unavailable_enforced"])
        self.assertFalse(result["complete_corpus_coverage_verified"])
        self.assertFalse(result["promotion_authorized"])

    def test_cli_returns_failure_and_retains_stdout_diagnostic_receipt(self):
        bundle, registration, _ = self.prepare()
        proc = subprocess.run(
            ["python", str(SOURCE), "--retained-bundle", str(bundle),
             "--preregistered-expectations", str(registration),
             "--expected-registration-sha256", self.anchor(registration)],
            capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        receipt = json.loads(proc.stdout)
        self.assertTrue(receipt["registered_refs_exact"])
        self.assertTrue(receipt["registered_states_exact"])
        self.assertIn("RECOVERY_SOURCE_ISOLATION_NOT_ENFORCED", receipt["blockers"])
        self.assertFalse(receipt["promotion_authorized"])

    def test_cli_returns_failure_and_preserves_output_file_receipt(self):
        bundle, registration, _ = self.prepare()
        output = self.root / "recovery-receipt.json"
        proc = subprocess.run(
            ["python", str(SOURCE), "--retained-bundle", str(bundle),
             "--preregistered-expectations", str(registration),
             "--expected-registration-sha256", self.anchor(registration),
             "--output", str(output)],
            capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertTrue(output.is_file())
        receipt = json.loads(output.read_text(encoding="utf-8"))
        self.assertGreater(len(receipt["blockers"]), 0)
        self.assertFalse(receipt["full_resolution_recovery_verified"])
        self.assertFalse(receipt["g2_complete"])

    def test_modified_expectations_rejected_against_previous_anchor(self):
        bundle, registration, reg = self.prepare()
        anchored = self.anchor(registration)
        reg["states"][self.initial]["tree"] = "a" * 40
        registration.write_text(json.dumps(reg))
        with self.assertRaisesRegex(probe.mod.RecoveryError,
                                    "RECOVERY_PREREGISTRATION_IDENTITY_MISMATCH"):
            probe.replay(bundle, registration, anchored)

    def test_missing_registration_anchor_rejected(self):
        bundle, registration, _ = self.prepare()
        for invalid in ("", "a" * 40, "A" * 64):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(probe.mod.RecoveryError,
                                            "RECOVERY_PREREGISTRATION_ANCHOR_MISSING"):
                    probe.replay(bundle, registration, invalid)

    def test_cli_rejects_stale_anchor_before_reconstruction(self):
        bundle, registration, reg = self.prepare()
        stale = self.anchor(registration)
        reg["refs"].pop(next(iter(reg["refs"])))
        registration.write_text(json.dumps(reg))
        proc = subprocess.run(
            ["python", str(SOURCE), "--retained-bundle", str(bundle),
             "--preregistered-expectations", str(registration),
             "--expected-registration-sha256", stale],
            capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("RECOVERY_PREREGISTRATION_IDENTITY_MISMATCH", proc.stderr)

    def test_tampered_retained_bundle_rejected(self):
        bundle, registration, _ = self.prepare()
        with bundle.open("ab") as f:
            f.write(b"tampered")
        with self.assertRaisesRegex(probe.mod.RecoveryError,
                                    "RECOVERY_RETAINED_ARTIFACT_IDENTITY_MISMATCH"):
            probe.replay(bundle, registration, self.anchor(registration))

    def test_missing_registered_ref_fails_closed(self):
        bundle, registration, reg = self.prepare()
        reg["refs"].pop(next(iter(reg["refs"])))
        registration.write_text(json.dumps(reg))
        with self.assertRaisesRegex(probe.mod.RecoveryError,
                                    "RECOVERY_REF_DOMAIN_MISMATCH"):
            probe.replay(bundle, registration, self.anchor(registration))

    def test_unregistered_state_cannot_be_silently_omitted(self):
        bundle, registration, reg = self.prepare()
        reg["states"].pop(self.initial)
        registration.write_text(json.dumps(reg))
        with self.assertRaisesRegex(probe.mod.RecoveryError,
                                    "RECOVERY_STATE_DOMAIN_MISMATCH"):
            probe.replay(bundle, registration, self.anchor(registration))

    def test_missing_registration_cannot_be_regenerated(self):
        bundle, _, _ = self.prepare()
        shutil.rmtree(self.repo)
        with self.assertRaises(FileNotFoundError):
            probe.replay(bundle, self.root / "missing-registration.json", "a" * 64)

    def test_modified_expected_state_rejected(self):
        bundle, registration, reg = self.prepare()
        first = next(iter(reg["states"]))
        reg["states"][first]["tree"] = "a" * 40
        registration.write_text(json.dumps(reg))
        with self.assertRaisesRegex(probe.mod.RecoveryError,
                                    "RECOVERY_ORIGINAL_OBJECT_OR_RAW_PATH_MISMATCH"):
            probe.replay(bundle, registration, self.anchor(registration))


if __name__ == "__main__":
    unittest.main()
