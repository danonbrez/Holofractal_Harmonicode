"""Exercise the real native controller with only the ledger path redirected."""
import unittest
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch

import hhs_python.runtime.hhs_runtime_controller as ctrl
from hhs_runtime import hhs_pass219_vm81_admission_bridge_v1 as bridge
from hhs_runtime.hhs_authority_gate_v1 import HHSAuthorityViolation
from hhs_runtime.hhs_unified_hash72_ledger_v1 import verify_unified_ledger
from tools.pass219.verify_vm81_tick_atomicity import observe


class TickIsolation(unittest.TestCase):
    def test_bridge_matrix(self):
        for case in ("deny", "success", "audit_1", "audit_2", "flux"):
            with self.subTest(case=case):
                result = observe(case)
                self.assertTrue(result["passed"], result)

    def controller(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "ledger.json"
        redirect = patch.object(ctrl, "append_payload",
                                partial(ctrl.append_payload, ledger_path=self.path))
        redirect.start()
        self.addCleanup(redirect.stop)
        return ctrl.HHSRuntimeController()

    def test_private_until_second_audit_and_retry(self):
        c = self.controller()
        c.step()
        before = c.latest_runtime_state()
        receipt = c.commit_receipt()
        ledger = verify_unified_ledger(self.path)
        entered, release = Event(), Event()
        gate = ctrl.assert_runtime_authorized

        def pause(state, **kwargs):
            if kwargs["source"] == "pending":
                entered.set()
                self.assertTrue(release.wait(10))
                state = dict(state, entropy_delta=1)
            return gate(state, **kwargs)

        with patch.object(ctrl, "assert_runtime_authorized", pause), ThreadPoolExecutor(1) as pool:
            future = pool.submit(c.authorized_tick, source="pending")
            try:
                self.assertTrue(entered.wait(10))
                self.assertEqual(c.latest_runtime_state(), before)
                self.assertEqual(c.replay_from_index(0), [before])
                self.assertEqual(verify_unified_ledger(self.path), ledger)
            finally:
                release.set()
            with self.assertRaises(HHSAuthorityViolation):
                future.result(timeout=10)
        self.assertEqual(c.commit_receipt(), receipt)
        self.assertEqual(c.step()["step"], 2)
        self.assertEqual(verify_unified_ledger(self.path)["entry_count"], 2)

    def test_packet_rejection_precedes_append(self):
        c = self.controller()
        with patch.object(bridge, "_validated_authorized_tick",
                          side_effect=bridge.VM81AdmissionBridgeError("mismatch")), \
                patch.object(ctrl, "append_payload") as append:
            with self.assertRaises(bridge.VM81AdmissionBridgeError):
                c.authorized_tick()
            append.assert_not_called()
        self.assertEqual(c.runtime.step, 0)
        self.assertEqual(c.execution_history, [])

    def test_ledger_refusal_before_write(self):
        c = self.controller()
        before = c.latest_runtime_state()
        with patch.object(ctrl, "append_payload", side_effect=OSError("refused")), \
                patch.object(c, "emit_event") as emit:
            with self.assertRaises(OSError):
                c.authorized_tick()
            emit.assert_not_called()
        self.assertEqual(c.latest_runtime_state(), before)
        self.assertFalse(c.execution_history or c.replay_cache or c.authority_audit_cache)

    def test_publication_isolated_from_observers(self):
        c = self.controller()
        seen = []

        def observer(data):
            seen.append(c.commit_receipt()["step"])
            data.clear()

        c.add_listener(ctrl.EVENT_RUNTIME_STEP, observer)
        c.add_listener(ctrl.EVENT_RECEIPT_COMMIT, observer)
        packet = c.authorized_tick()
        self.assertEqual(seen, [1, 1])
        self.assertEqual(c.replay_cache, [packet["receipt"]])
        self.assertEqual(c.execution_history, [packet["runtime"]])
        packet["receipt"]["authority_audit"].clear()
        self.assertTrue(c.commit_receipt()["authority_audit"]["ok"])


if __name__ == "__main__":
    unittest.main()
