"""Crash and replay integration tests against the actual C runtime and ledger."""
from dataclasses import replace
from multiprocessing import get_context
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from hhs_python.runtime.hhs_runtime_controller import HHSRuntimeController
from hhs_python.runtime.hhs_vm81_events import ACK, DurableInbox
from hhs_python.runtime.hhs_vm81_recovery import RecoveryHold
from hhs_runtime import hhs_unified_hash72_ledger_v1 as ledger
from tools.pass219.verify_vm81_recovery_boundary import tick
from tools.pass219.verify_vm81_tick_atomicity import _action, _epistemic, all_pass_invariants


def resume(path, count, consumers=("sink",), lineage="lineage-1", cursor=None):
    pin = ledger.verify_unified_ledger(path)
    return HHSRuntimeController.recover(
        authorized_action=_action(),
        ledger_path=path, checkpoint=pin, event_lineage=lineage,
        event_consumers=consumers, events_reconciled_through=cursor,
        replay_inputs=[(_action(), all_pass_invariants(), _epistemic())] * count)


def crash(path, sink, point):
    c = resume(path, 0)
    tick(c)
    if point == "commit":
        os._exit(81)
    original = ledger.append_unified_entry

    def append(path, entry):
        result = original(path, entry)
        if point == "ack" and entry.kind == ACK:
            os._exit(83)
        return result

    def deliver(item):
        key = DurableInbox(sink)(item)
        if point == "effect":
            os._exit(82)
        return key

    with patch.object(ledger, "append_unified_entry", append):
        c.deliver_pending({"sink": deliver})
    raise AssertionError("missed crash point")


def race(path, sink, barrier):
    c = resume(path, 1)
    inbox = DurableInbox(sink)

    def handler(item):
        if item.ordinal == 0:
            barrier.wait(timeout=20)
        return inbox(item)

    try:
        c.deliver_pending({"sink": handler})
    except RecoveryHold:
        raise SystemExit(84)


class EventDelivery(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "runtime.json"
        self.sink = Path(tmp.name) / "inbox.json"

    def receipts(self, path):
        self.assertTrue(ledger.verify_unified_ledger(path)["ok"])
        return ledger._raw_entries(path)

    def check_crash(self, point, code, applied, pending):
        worker = get_context("spawn").Process(target=crash, args=(self.path, self.sink, point))
        worker.start()
        worker.join(45)
        if worker.is_alive():
            worker.terminate()
            worker.join()
            self.fail("crash worker stalled")
        self.assertEqual(worker.exitcode, code)
        self.assertEqual(len(self.receipts(self.sink)), applied)
        first = self.receipts(self.path)
        c = resume(self.path, 1)
        self.assertEqual(first, self.receipts(self.path))
        self.assertEqual(len(c.pending_deliveries), pending)
        inbox = DurableInbox(self.sink)
        self.assertEqual(c.deliver_pending({"sink": inbox}), pending)
        self.assertEqual(c.runtime.step, 1)
        d = resume(self.path, 1)
        self.assertEqual(d.deliver_pending({}), 0)
        self.assertEqual(d.commit_receipt(), c.commit_receipt())
        rows = self.receipts(self.path)
        self.assertEqual([r["kind"] for r in rows], ["RUNTIME_RECEIPT", ACK, ACK])
        self.assertEqual([r["payload"]["identity"] for r in self.receipts(self.sink)],
                         [r["payload"]["identity"] for r in rows[1:]])
        tick(d)
        self.assertEqual(d.runtime.step, 2)
        self.assertEqual(d.deliver_pending({"sink": inbox}), 2)
        self.assertEqual(len(self.receipts(self.sink)), 4)
        self.assertEqual(resume(self.path, 2).pending_deliveries, ())

    def test_after_commit_before_call(self):
        self.check_crash("commit", 81, 0, 2)

    def test_after_effect_before_ack(self):
        self.check_crash("effect", 82, 1, 2)

    def test_after_ack_before_return(self):
        self.check_crash("ack", 83, 1, 1)

    def test_two_dispatchers_share_one_logical_inbox(self):
        tick(resume(self.path, 0))
        context = get_context("spawn")
        barrier = context.Barrier(2)
        workers = [context.Process(target=race, args=(self.path, self.sink, barrier))
                   for _ in range(2)]
        for worker in workers:
            worker.start()
        try:
            for worker in workers:
                worker.join(45)
                self.assertFalse(worker.is_alive())
            self.assertEqual(sorted(worker.exitcode for worker in workers), [0, 84])
        finally:
            for worker in workers:
                if worker.is_alive():
                    worker.terminate()
                    worker.join()
        self.assertEqual(len(self.receipts(self.sink)), 2)
        self.assertEqual(len(self.receipts(self.path)), 3)
        self.assertEqual(resume(self.path, 1).pending_deliveries, ())

    def test_order_and_consumer_specific_retry(self):
        c = resume(self.path, 0, ("b", "a"))
        tick(c)
        keys = c.pending_deliveries
        self.assertEqual(len(set(keys)), 4)
        with self.assertRaises(RecoveryHold):
            c.deliver_pending({"a": lambda e: e.identity, "b": lambda e: keys[0]})
        with self.assertRaises(RecoveryHold):
            tick(c)
        d = resume(self.path, 1, ("a", "b"))
        self.assertEqual(d.pending_deliveries, keys[1:])
        with self.assertRaises(OSError):
            d.deliver_pending({"b": lambda e: self.raise_error()})
        self.assertEqual(d.pending_deliveries, keys[1:])
        seen = []

        def handler(item):
            seen.append((item.consumer, item.kind))
            return item.identity

        self.assertEqual(d.deliver_pending({"a": handler, "b": handler}), 3)
        self.assertEqual(seen, [("b", "runtime_step"), ("a", "receipt_commit"),
                                ("b", "receipt_commit")])

    @staticmethod
    def raise_error():
        raise OSError("consumer offline")

    def test_identity_rebinding_and_cursor_override_rejected(self):
        c = resume(self.path, 0)
        tick(c)
        for changes in ({"lineage": "other"}, {"consumers": ("other",)}, {"cursor": 1}):
            with self.assertRaises(RecoveryHold):
                resume(self.path, 1, **changes)
        with self.assertRaises(RecoveryHold):
            resume(self.path, 1, None, None, 1)

    def test_valid_ledger_with_out_of_order_ack_rejected(self):
        c = resume(self.path, 0)
        tick(c)
        ledger.append_payload(ACK, ACK, {"identity": c.pending_deliveries[-1]},
                              ledger_path=self.path)
        self.assertTrue(ledger.verify_unified_ledger(self.path)["ok"])
        with self.assertRaises(RecoveryHold):
            resume(self.path, 1)

    def test_stale_dispatch_and_conflicting_inbox_payload(self):
        c = resume(self.path, 0)
        tick(c)
        other = resume(self.path, 1)
        inbox = DurableInbox(self.sink)
        seen = []

        def handler(item):
            seen.append(item)
            return inbox(item)

        c.deliver_pending({"sink": handler})
        with self.assertRaises(RecoveryHold):
            other.deliver_pending({"sink": handler})
        self.assertEqual(len(seen), 2)
        with self.assertRaises(RecoveryHold):
            inbox(replace(seen[0], payload={"step": 99}))


if __name__ == "__main__":
    unittest.main()
