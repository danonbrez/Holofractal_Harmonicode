"""Exercise the real native controller with only the ledger path redirected."""
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch

import hhs_python.runtime.hhs_runtime_controller as ctrl
from hhs_python.runtime.hhs_vm81_recovery import RecoveryHold
from hhs_runtime import hhs_pass219_vm81_admission_bridge_v1 as bridge
from hhs_runtime.hhs_authority_gate_v1 import HHSAuthorityViolation
from hhs_runtime.hhs_unified_hash72_ledger_v1 import verify_unified_ledger
from hhs_runtime.hhs_unified_hash72_ledger_v1 import _raw_entries
from tools.pass219.verify_vm81_tick_atomicity import (
    _action, _epistemic, all_pass_invariants, observe,
)


class TickIsolation(unittest.TestCase):
    def test_bridge_matrix(self):
        for case in ("deny", "success", "audit_1", "audit_2", "flux"):
            with self.subTest(case=case):
                result = observe(case)
                self.assertTrue(result["passed"], result)

    def controller(self, approved=None):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "ledger.json"
        redirect = patch.object(ctrl, "append_payload",
                                partial(ctrl.append_payload, ledger_path=self.path))
        redirect.start()
        self.addCleanup(redirect.stop)
        return ctrl.HHSRuntimeController(authorized_action=approved)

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


    def test_retained_handles_follow_publication_and_rejection(self):
        c = self.controller()
        original = c.runtime
        state, tensor, receipt = original.state, original.tensor, original.receipt
        for step in (1, 2):
            c.step()
            self.assertIs(c.runtime, original)
            self.assertIs(c.runtime.state, state)
            self.assertIs(c.runtime.tensor, tensor)
            self.assertIs(c.runtime.receipt, receipt)
            self.assertEqual((original.step, state.step, receipt.step), (step,) * 3)
        tensor.transport = 1
        with self.assertRaises(HHSAuthorityViolation):
            c.step()
        self.assertEqual((original.step, state.step, receipt.step), (2, 2, 2))
        tensor.transport = 0
        self.assertEqual(c.step()["step"], 3)

    def test_action_commitment_survives_ledger_reload(self):
        action = replace(_action(), external_effect_set=("relay.cooling",))
        c = self.controller(action)
        for n in range(2):
            result = bridge.admit_and_execute_local(
                action, all_pass_invariants(), _epistemic(), controller=c)
            receipt = result["vm81_execution"]["receipt"]
            binding = receipt["admission_binding"]
            self.assertEqual(len(binding["semantic_root_hash72"]), 72)
            self.assertEqual(binding["prior_step"], n)
            self.assertEqual(binding["receipt_hash72"], c.runtime.receipt_hash72)
            self.assertEqual(binding["trace"], result["ethical_trace"]["trace_receipt_hash72"])
            self.assertEqual(len(binding["binding_hash72"]), 72)
            self.assertTrue(verify_unified_ledger(self.path)["ok"])
            entry = _raw_entries(self.path)[-1]
            self.assertEqual(entry["payload"]["admission_binding"], binding)
            if n:
                self.assertEqual(previous["post"], binding["pre"])
                self.assertEqual(previous["receipt_hash72"], binding["prior_receipt"])
            previous = binding

    def test_reject_label_effect_and_substituted_action(self):
        c = self.controller(_action())
        inputs = (_action(), tuple(all_pass_invariants()), _epistemic(), (), ())
        expected = bridge.evaluate_action_v2(*inputs)
        with self.assertRaises(ValueError):
            c.authorized_tick("HHS_PASS219_ETHICAL_ADMISSION:" + expected.trace_receipt_hash72)
        with self.assertRaises(bridge.VM81AdmissionBridgeError):
            bridge.admit_and_execute_local(
                replace(_action(), external_effect_set=("other",)),
                inputs[1], inputs[2], controller=c)
        with self.assertRaises(bridge.VM81AdmissionBridgeError):
            c.authorized_action_tick(
                inputs=(replace(_action(), action_id="other"), *inputs[1:]), expected=expected)
        self.assertEqual(c.runtime.step, 0)
        self.assertEqual(verify_unified_ledger(self.path)["entry_count"], 0)

    def test_self_consistent_rewrites_never_step(self):
        c = self.controller(_action())
        with patch.object(type(c.runtime), "runtime_step") as step, patch.object(
                ctrl, "append_payload") as append:
            for change in (dict(intent="different"), dict(originating_context="other"),
                           dict(authority_source_ids=("other",)), dict(reversible=False),
                           dict(external_effect_set=("relay.cooling",)),
                           dict(continuation_conditions=("retry",))):
                inputs = (replace(_action(), **change), tuple(all_pass_invariants()),
                          _epistemic(), (), ())
                expected = bridge.evaluate_action_v2(*inputs)
                with self.subTest(change=change), self.assertRaisesRegex(
                        bridge.VM81AdmissionBridgeError, "semantic root"):
                    c.authorized_action_tick(inputs=inputs, expected=expected)
            with self.assertRaisesRegex(bridge.VM81AdmissionBridgeError, "semantic root"):
                bridge.admit_and_execute_local(_action(), all_pass_invariants(),
                                              _epistemic(), controller=ctrl.HHSRuntimeController())
            step.assert_not_called()
            append.assert_not_called()
        self.assertEqual(c.execution_history, [])
        self.assertEqual(c.replay_cache, [])

    def test_authority_drift_and_plain_step_cannot_commit(self):
        c = self.controller(_action())
        with self.assertRaisesRegex(ValueError, "structured admission"):
            c.step()
        gate = ctrl.assert_runtime_authorized

        def drift(*args, **kwargs):
            result = gate(*args, **kwargs)
            c._authorized_root = None
            return result

        with patch.object(ctrl, "assert_runtime_authorized", drift), patch.object(
                ctrl, "append_payload") as append:
            with self.assertRaisesRegex(RuntimeError, "semantic root changed"):
                bridge.admit_and_execute_local(
                    _action(), all_pass_invariants(), _epistemic(), controller=c)
            append.assert_not_called()
        self.assertEqual(c.runtime.step, 0)

    def test_prestate_drift_blocks_commit(self):
        c = self.controller(_action())
        gate = ctrl.assert_runtime_authorized

        def drift(*args, **kwargs):
            audit = gate(*args, **kwargs)
            c.runtime.tensor.transport += 1
            return audit

        with patch.object(ctrl, "assert_runtime_authorized", drift):
            with self.assertRaisesRegex(RuntimeError, "pre-state changed"):
                bridge.admit_and_execute_local(
                    _action(), all_pass_invariants(), _epistemic(), controller=c)
        self.assertEqual(c.runtime.step, 0)
        self.assertEqual(verify_unified_ledger(self.path)["entry_count"], 0)


class Restart(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "restart.json"
        self.args = (_action(), all_pass_invariants(), _epistemic())
        self.empty = verify_unified_ledger(self.path)
        self.first = self.resume(self.empty, 0)
        self.tick(self.first)
        self.pin = verify_unified_ledger(self.path)

    def tick(self, controller):
        return bridge.admit_and_execute_local(*self.args, controller=controller)

    def resume(self, checkpoint, count):
        return ctrl.HHSRuntimeController.recover(
            authorized_action=_action(),
            ledger_path=self.path, checkpoint=checkpoint,
            replay_inputs=[self.args] * count, events_reconciled_through=count)

    def test_replay_requires_original_independent_authority(self):
        for root in (None, replace(_action(), intent="rewritten")):
            with self.assertRaisesRegex(RecoveryHold, "authorization"):
                ctrl.HHSRuntimeController.recover(
                    authorized_action=root, ledger_path=self.path, checkpoint=self.pin,
                    replay_inputs=[self.args], events_reconciled_through=1)
        self.assertEqual(verify_unified_ledger(self.path), self.pin)

    def test_repeat_restart_then_continue_once(self):
        self.tick(self.first)
        pin = verify_unified_ledger(self.path)
        snapshots = {p: p.read_bytes() for p in self.path.parent.iterdir()}
        with patch.object(ctrl.HHSRuntimeController, "emit_event") as event:
            a = self.resume(pin, 2)
            b = self.resume(pin, 2)
            event.assert_not_called()
        self.assertEqual(snapshots, {p: p.read_bytes() for p in self.path.parent.iterdir()})
        self.assertEqual(a.commit_receipt(), self.first.commit_receipt())
        self.assertEqual(a.execution_history, self.first.execution_history)
        self.assertEqual(a.replay_cache, self.first.replay_cache)
        self.tick(a)
        with self.assertRaises(RecoveryHold):
            self.tick(b)
        self.assertEqual(b.runtime.step, 2)
        self.assertEqual(verify_unified_ledger(self.path)["entry_count"], 3)
        self.assertEqual(self.resume(verify_unified_ledger(self.path), 3).runtime.step, 3)

    def test_incomplete_stale_or_substituted_evidence(self):
        other = (replace(self.args[0], action_id="other"), *self.args[1:])
        for inputs, cursor in (([], 1), ([self.args]*2, 1), ([other], 1), ([self.args], 0)):
            with self.assertRaises(RecoveryHold):
                ctrl.HHSRuntimeController.recover(
                    authorized_action=_action(),
                    ledger_path=self.path, checkpoint=self.pin,
                    replay_inputs=inputs, events_reconciled_through=cursor)
        with self.assertRaises(RecoveryHold):
            self.resume(self.empty, 0)
        self.assertEqual(verify_unified_ledger(self.path), self.pin)

    def test_uncertain_write_blocks_second_advance(self):
        from hhs_runtime import hhs_unified_hash72_ledger_v1 as ledger
        original = ledger.append_unified_entry

        def lost_response(*args):
            original(*args)
            raise OSError("lost acknowledgement")

        with patch.object(ledger, "append_unified_entry", lost_response):
            with self.assertRaises(OSError):
                self.tick(self.first)
        with self.assertRaises(RecoveryHold):
            self.tick(self.first)
        pin = verify_unified_ledger(self.path)
        self.assertEqual(pin["entry_count"], 2)
        self.assertEqual(self.resume(pin, 2).runtime.step, 2)

    def test_truncated_tail_blocks_resume_and_continuation(self):
        from hhs_runtime.hhs_unified_hash72_ledger_v1 import _journal_path
        with _journal_path(self.path).open("ab") as handle:
            handle.write(b'{"entry":')
        with self.assertRaises(RecoveryHold):
            self.resume(self.pin, 1)
        with self.assertRaises(RecoveryHold):
            self.tick(self.first)


if __name__ == "__main__":
    unittest.main()
