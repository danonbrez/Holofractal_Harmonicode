"""Compiled Pass205 replay with an isolated database and fixture admissions."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from hhs_backend.runtime.hhs_pass205_governed_continuation_v3 import GovernedPass205ContinuationRuntime
from tools.hhs_pr914_continuation_custody_v1 import ContinuationReader


class FakeAuthority:
    def __init__(self) -> None:
        self.calls = 0
        self.blocked = False

    def __call__(self, source: str):
        self.calls += 1
        digit = str(self.calls % 10)
        receipt = digit * 72
        return {
            "runtime": {
                "step": self.calls,
                "halted": False,
                "state_hash72": "S" * 72,
                "receipt_hash72": receipt,
            },
            "receipt": {
                "step": self.calls,
                "state_hash72": "S" * 72,
                "receipt_hash72": receipt,
            },
            "authority_audit": {
                "ok": not self.blocked,
                "source": source,
                "reasons": ["blocked for test"] if self.blocked else [],
            },
            "authority_state": "QUARANTINED" if self.blocked else "ADMITTED",
        }


def fixture(directory):
    runtime = GovernedPass205ContinuationRuntime(
        Path(directory) / "pass205.sqlite3", authority_provider=FakeAuthority())
    first = runtime.advance(parent_root216=runtime.genesis_root216,
                            events=[dict(cell=2, xor_mask=4, control_g=72)])
    second = runtime.advance(parent_root216=first["continuation_root216"],
                             events=[dict(cell=70, xor_mask=8, control_g=216)])
    replay = runtime.replay(second["continuation_root216"])
    binding = {k: replay[k] for k in ("ordered_roots216", "ordered_receipts_hash72")}
    return runtime, binding


class ContinuationTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.runtime, binding = fixture(directory.name)
        self.review = dict(operation_id="op", authorized=True, staged_source={"owner": "owner"},
                           pass205=deepcopy(binding))
        self.live = dict(binding, revoked_roots216=[])
        self.read = ContinuationReader(self.runtime, "owner", lambda *_: self.review,
                                       lambda *_: self.live)

    def test_current_path_read_only(self):
        before = self.runtime.status()["snapshot_count"]
        self.assertEqual(self.read("op"), self.review)
        self.assertEqual(self.runtime.status()["snapshot_count"], before)

    def test_owner_and_operation(self):
        self.assertFalse(self.read("different"))
        self.review["staged_source"]["owner"] = "different"
        self.assertFalse(self.read("op"))

    def test_revoked_ancestor(self):
        self.live["revoked_roots216"] = [self.live["ordered_roots216"][1]]
        self.assertFalse(self.read("op"))

    def test_missing_revocation_state(self):
        del self.live["revoked_roots216"]
        self.assertFalse(self.read("op"))

    def test_valid_but_stale_parent(self):
        for values in self.review["pass205"].values():
            values.pop()
        self.assertFalse(self.read("op"))

    def test_forged_intermediate_receipt(self):
        for record in (self.review["pass205"], self.live):
            record["ordered_receipts_hash72"][1] = "X" * 72
        self.assertFalse(self.read("op"))

    def test_repeated_root(self):
        for record in (self.review["pass205"], self.live):
            record["ordered_roots216"][1] = self.runtime.genesis_root216
        self.assertFalse(self.read("op"))

    def test_live_parent_changes_during_replay(self):
        sequence = iter([self.live, {}])
        self.read.current = lambda *_: next(sequence)
        self.assertFalse(self.read("op"))

    def test_tampered_intermediate_state(self):
        root = self.live["ordered_roots216"][1]
        words = list(self.runtime.snapshot(root)["state_words"])
        words[2] ^= 1
        with self.runtime._transaction() as conn:
            conn.execute("UPDATE snapshots SET state_json=? WHERE continuation_root216=?",
                         (json.dumps(words), root))
        self.assertFalse(self.read("op"))
