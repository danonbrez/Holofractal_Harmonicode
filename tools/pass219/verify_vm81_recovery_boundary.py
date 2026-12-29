"""Exercise process death around a single known tick on isolated ledgers.

This checks replay from supplied inputs, not automated recovery of arbitrary
controllers. No tests or child processes write to the default ledger.
"""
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
    controller = ctrl.HHSRuntimeController()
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
    if fault == "before":
        return
    stored = _raw_entries(path)[0]["payload"]
    replay = directory / (fault + "-replay.json")
    original = ctrl.append_payload
    try:
        ctrl.append_payload = partial(original, ledger_path=replay)
        tick(ctrl.HHSRuntimeController())
    finally:
        ctrl.append_payload = original
    assert verify_unified_ledger(replay)["ok"]
    assert _raw_entries(replay)[0]["payload"] == stored
    assert verify_unified_ledger(path) == verified
    with _journal_path(path).open("ab") as handle:
        handle.write(b'{"entry":')
    assert not verify_unified_ledger(path)["ok"]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    if len(sys.argv) == 3:
        child(Path(sys.argv[1]), sys.argv[2])
    with TemporaryDirectory() as directory:
        for fault, code in (("before", 71), ("durable", 72), ("callback", 73)):
            probe(Path(directory), fault, code)
            print(fault, "PASS")
