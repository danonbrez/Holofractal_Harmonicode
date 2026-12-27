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

    def _registry(self):
        import hashlib
        rows = [dict(position=i, tombstoned=False, identity_sha256=str(i+1)*64,
                     lineage_sha256=str(i+3)*64) for i in range(2)]
        self.live["hash216_registry"] = rows
        digest = hashlib.sha256(b"HHS-P219-VM81-HASH216-REGISTRY-V1")
        digest.update(len(rows).to_bytes(4, "big"))
        for row in rows:
            digest.update(row["position"].to_bytes(4, "big"))
            digest.update(bytes([row["tombstoned"]]))
            digest.update(bytes.fromhex(row["identity_sha256"] + row["lineage_sha256"]))
        self.review["hash216_parent_pin"] = dict(position=1, root_sha256=digest.hexdigest(),
                                                identity_sha256=rows[1]["identity_sha256"],
                                                lineage_sha256=rows[1]["lineage_sha256"])
        return rows, self.review["hash216_parent_pin"]

    def test_native_ordered_registry_reconciliation(self):
        rows, pin = self._registry()
        self.assertEqual(self.read("op"), self.review)
        rows[0]["lineage_sha256"] = "a"*64
        self.assertEqual(self.read("op"), {})
        self.assertIsNone(self.read.last_binding)
        rows, pin = self._registry()
        pin["root_sha256"] = "0"*64
        self.assertEqual(self.read("op"), {})

    def test_registry_requires_both_publications(self):
        self._registry()
        del self.review["hash216_parent_pin"]
        self.assertEqual(self.read("op"), {})
        self._registry()
        del self.live["hash216_registry"]
        self.assertEqual(self.read("op"), {})

    def test_registry_rejects_invalid_selection(self):
        for change in ({"position": True}, {"position": -1}, {"position": 2},
                       {"position": 0}, {"identity_sha256": "b"*64}, {"lineage_sha256": "c"*64}):
            rows, pin = self._registry()
            pin.update(change)
            self.assertEqual(self.read("op"), {})
        for change in ({"tombstoned": True}, {"tombstoned": 0}, {"position": 0},
                       {"identity_sha256": "?"*64}):
            rows, pin = self._registry()
            rows[1].update(change)
            self.assertEqual(self.read("op"), {})
        for rows in ([], None, [{}]*217):
            self.live["hash216_registry"] = rows
            self.assertEqual(self.read("op"), {})

    def _published_transition(self):
        import ctypes
        import hashlib
        from hhs_python.runtime.hhs_pass219_lane5_unbounded_workload_scaling_bridge import _load_runtime

        rows, pin = self._registry()
        genesis = _load_runtime().hhs_exact_pass219_vm81_pqc_hash216_genesis_reference
        genesis.argtypes = [ctypes.c_void_p]
        genesis.restype = ctypes.c_int
        buffer = (ctypes.c_uint32 * 4096)()
        self.assertEqual(genesis(buffer), 0)
        image = bytes(buffer)[:buffer[0]]
        self.live["hash216_transition"] = dict(pin, reference_hex=image.hex())
        pin["reference_sha256"] = hashlib.sha256(image).hexdigest()
        return self.live["hash216_transition"], pin

    def test_native_transition_requires_independent_pin_and_registry(self):
        publication, pin = self._published_transition()
        self.assertEqual(self.read("op"), self.review)
        for key in ("root_sha256", "identity_sha256", "lineage_sha256", "position"):
            original = publication[key]
            publication[key] = 0 if key == "position" else "f"*64
            self.assertFalse(self.read("op"))
            publication[key] = original
        del pin["reference_sha256"]
        self.assertFalse(self.read("op"))
        del self.review["hash216_parent_pin"]
        del self.live["hash216_registry"]
        self.assertFalse(self.read("op"))

    def test_native_transition_rechecks_even_repinned_image(self):
        import hashlib
        publication, pin = self._published_transition()
        image = bytearray.fromhex(publication["reference_hex"])
        image[8] ^= 1  # previous_hash72, leaving the ordered indexes unchanged
        publication["reference_hex"] = image.hex()
        self.assertFalse(self.read("op"))
        pin["reference_sha256"] = hashlib.sha256(image).hexdigest()
        self.assertFalse(self.read("op"))
        del self.live["hash216_transition"]
        self.assertFalse(self.read("op"))

    def test_registry_changes_during_transition_replay(self):
        self._published_transition()
        for key in ("hash216_registry", "hash216_transition"):
            changed = deepcopy(self.live)
            if key == "hash216_registry":
                changed[key][1]["tombstoned"] = True
            else:
                del changed[key]
            sequence = iter([self.live, changed])
            self.read.current = lambda *_: next(sequence)
            self.assertEqual(self.read("op"), {})
            self.assertIsNone(self.read.last_binding)
            self.assertIsNone(next(sequence, None))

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


def host_fixture(case, review, live):
    import os
    import time
    from tools.hhs_pr914_host_custody_v1 import HostCustody, record_name

    folders = [tempfile.TemporaryDirectory() for _ in range(2)]
    for folder in folders:
        case.addCleanup(folder.cleanup)
    owner = review["staged_source"]["owner"]
    op = review["operation_id"]
    paths = []
    descriptors = []
    for folder, payload in zip(folders, (review, live)):
        fd = os.open(folder.name, os.O_RDONLY | os.O_DIRECTORY)
        case.addCleanup(os.close, fd)
        descriptors.append(fd)
        path = Path(folder.name) / record_name(owner, op)
        path.write_text(json.dumps(dict(owner=owner, operation_id=op,
                                        revision=review["revision"], expires_at=int(time.time()) + 600,
                                        payload=payload)))
        path.chmod(0o600)
        paths.append(path)
    return HostCustody(repo=case.git.repo if hasattr(case, "git") else Path(folders[0].name),
                       review_fd=descriptors[0], current_fd=descriptors[1]), paths


class HostCustodyTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        runtime, binding = fixture(directory.name)
        self.review = dict(operation_id="op", revision="r1", authorized=True,
                           staged_source={"owner": "owner"}, pass205=binding)
        live = dict(binding, revoked_roots216=[])
        self.host, self.paths = host_fixture(self, self.review, live)
        self.reader = ContinuationReader(runtime, "owner", self.host.read_review, self.host.read_current)

    def test_real_files_and_immediate_revocation(self):
        self.assertEqual(self.reader("op"), self.review)
        path = self.paths[1]
        record = json.loads(path.read_text())
        record["payload"]["revoked_roots216"] = record["payload"]["ordered_roots216"][:1]
        replacement = path.with_suffix(".tmp")
        replacement.write_text(json.dumps(record))
        replacement.chmod(0o600)
        replacement.replace(path)
        self.assertFalse(self.reader("op"))

    def test_unbound_envelopes(self):
        for path in self.paths:
            original = json.loads(path.read_text())
            for change in ({"owner": "other"}, {"operation_id": "elsewhere"},
                           {"expires_at": 0}, {"revision": "r2"}):
                with self.subTest(change=change, path=path):
                    path.write_text(json.dumps(dict(original, **change)))
                    self.assertFalse(self.reader("op"))
            path.write_text(json.dumps(original))

    def test_missing_and_symlinked_current(self):
        path = self.paths[1]
        original = path.with_suffix(".old")
        path.rename(original)
        self.assertFalse(self.reader("op"))
        path.symlink_to(original)
        self.assertFalse(self.reader("op"))

    def test_duplicate_keys_and_writable_file(self):
        path = self.paths[0]
        path.chmod(0o666)
        self.assertFalse(self.reader("op"))
        path.chmod(0o600)
        path.write_text('{"revision":"duplicate",' + path.read_text()[1:])
        self.assertFalse(self.reader("op"))

    def test_shared_directory_rejected(self):
        with self.assertRaises(ValueError):
            type(self.host)(repo=self.host.repo, review_fd=self.host.review_fd,
                            current_fd=self.host.review_fd)

    def test_directory_protection_rechecked_after_open(self):
        directory = self.paths[1].parent
        directory.chmod(0o770)
        self.assertFalse(self.reader("op"))

    def test_review_replaced_while_current_is_read(self):
        from unittest.mock import patch
        from tools import hhs_pr914_host_custody_v1 as host
        original = host._read

        def replace(directory, *args):
            value = original(directory, *args)
            if directory == self.host.current_fd:
                self._republish(self.paths[0])
            return value

        with patch.object(host, "_read", replace):
            with self.assertRaises(ValueError):
                self.host.read_review("owner", "op")

    def _republish(self, path):
        tmp = path.with_suffix(".next")
        tmp.write_bytes(path.read_bytes())
        tmp.chmod(0o600)
        tmp.replace(path)

    def test_identical_republication_during_native_work(self):
        from unittest.mock import patch
        from tools import hhs_pr914_host_custody_v1 as host

        def worker(request, *, read_review, read_current, **kwargs):
            reader = ContinuationReader(self.reader.runtime, "owner", read_review, read_current)
            self.assertTrue(reader("op"))
            self._republish(self.paths[1])
            return reader("op")

        with patch.object(host, "stage_authenticated_candidate", worker):
            for _ in range(2):
                self.assertFalse(self.host.stage(None, operation={}, lineage={}, upload_id="fixture"))
