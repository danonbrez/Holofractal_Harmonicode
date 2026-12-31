"""Exercise process death around a single known tick on isolated ledgers.

This checks replay from supplied inputs, not automated recovery of arbitrary
controllers. No tests or child processes write to the default ledger.
"""
import multiprocessing
import os
import subprocess
import sys
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory

import hhs_python.runtime.hhs_runtime_controller as ctrl
from hhs_runtime.hhs_unified_hash72_ledger_v1 import (
    _journal_path, _raw_entries, verify_unified_ledger,
)
from tools.pass219.verify_vm81_tick_atomicity import (
    _action, _epistemic, all_pass_invariants, admit_and_execute_local,
)


def tick(controller):
    return admit_and_execute_local(
        _action(), all_pass_invariants(), _epistemic(), controller=controller)


def child(path, fault):
    controller = ctrl.HHSRuntimeController(authorized_action=_action())
    original = ctrl.append_payload

    def append(*args):
        if fault == "before":
            os._exit(71)
        result = original(*args, ledger_path=path)
        if fault == "durable":
            os._exit(72)
        return result

    ctrl.append_payload = append
    controller.add_listener(ctrl.EVENT_RUNTIME_STEP, lambda _: os._exit(73))
    tick(controller)
    raise AssertionError("fault point not reached")


def probe(directory, fault, code):
    path = directory / (fault + ".json")
    run = subprocess.run(
        [sys.executable, __file__, str(path), fault],
        env=dict(os.environ, HHS_LEDGER_FSYNC="1"), timeout=60,
    )
    assert run.returncode == code, run.returncode
    verified = verify_unified_ledger(path)
    assert verified["ok"] and verified["entry_count"] == int(fault != "before")
    args = (_action(), all_pass_invariants(), _epistemic())
    restored = ctrl.HHSRuntimeController.recover(
        authorized_action=_action(),
        ledger_path=path, checkpoint=verified,
        replay_inputs=[args] * verified["entry_count"],
        events_reconciled_through=verified["entry_count"],
    )
    assert restored.runtime.step == verified["entry_count"]
    assert verify_unified_ledger(path) == verified
    if fault == "before":
        tick(restored)
        assert verify_unified_ledger(path)["entry_count"] == 1
        return
    stored = _raw_entries(path)[0]["payload"]
    replay = directory / (fault + "-replay.json")
    original = ctrl.append_payload
    try:
        ctrl.append_payload = partial(original, ledger_path=replay)
        reference = ctrl.HHSRuntimeController(authorized_action=_action())
        tick(reference)
        assert restored._image(restored.runtime) == reference._image(reference.runtime)
        assert restored.commit_receipt() == reference.commit_receipt()
    finally:
        ctrl.append_payload = original
    assert verify_unified_ledger(replay)["ok"]
    assert _raw_entries(replay)[0]["payload"] == stored
    assert verify_unified_ledger(path) == verified
    with _journal_path(path).open("ab") as handle:
        handle.write(b'{"entry":')
    assert not verify_unified_ledger(path)["ok"]


def contender(path, pin, ready):
    from hhs_python.runtime.hhs_vm81_recovery import RecoveryHold

    controller = ctrl.HHSRuntimeController.recover(
        authorized_action=_action(),
        ledger_path=path, checkpoint=pin, replay_inputs=[], events_reconciled_through=0)
    ready.wait(timeout=30)
    try:
        tick(controller)
    except RecoveryHold:
        assert controller.runtime.step == 0
        sys.exit(74)
    assert controller.runtime.step == 1


def concurrent_resume(directory):
    path = directory / "contended.json"
    pin = verify_unified_ledger(path)
    context = multiprocessing.get_context("spawn")
    ready = context.Barrier(2)
    workers = [context.Process(target=contender, args=(path, pin, ready)) for _ in range(2)]
    for worker in workers:
        worker.start()
    try:
        for worker in workers:
            worker.join(timeout=45)
            assert not worker.is_alive()
        assert sorted(w.exitcode for w in workers) == [0, 74]
        verified = verify_unified_ledger(path)
        assert verified["ok"] and verified["entry_count"] == 1
    finally:
        for worker in workers:
            if worker.is_alive():
                worker.terminate()
                worker.join()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    if len(sys.argv) == 3:
        child(Path(sys.argv[1]), sys.argv[2])
    with TemporaryDirectory() as directory:
        for fault, code in (("before", 71), ("durable", 72), ("callback", 73)):
            probe(Path(directory), fault, code)
            print(fault, "PASS")
        concurrent_resume(Path(directory))
        print("concurrent resume PASS")
