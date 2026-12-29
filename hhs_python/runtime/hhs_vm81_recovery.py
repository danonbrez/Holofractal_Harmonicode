"""Governed restart for a pinned VM81 lineage. No journal repair or event replay."""
from contextlib import contextmanager
from copy import deepcopy
import os
from pathlib import Path

from hhs_runtime import hhs_unified_hash72_ledger_v1 as ledger


class RecoveryHold(RuntimeError):
    """Keep this controller out of service until its lineage is reconciled."""


def _pin(data):
    return data["entry_count"], data["tip_hash72"], data["ledger_hash72"]


class GovernedLedger:
    def __init__(self, path, checkpoint):
        self.path = Path(path).resolve()
        if self.path != Path(checkpoint["ledger_path"]).resolve() or checkpoint["ok"] is not True:
            raise RecoveryHold("wrong ledger or unverified checkpoint")
        self.pin = _pin(checkpoint)
        self.historical = None
        self.image = None

    @contextmanager
    def verified(self):
        # Cooperating restart writers share a POSIX directory lock even across
        # snapshot replacement. The ordinary ledger lock protects local threads.
        import fcntl
        if os.getenv("HHS_LEDGER_FSYNC", "1").strip().lower() in {"0", "false", "no"}:
            raise RecoveryHold("durable writes disabled")
        fd = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            with ledger._lock_for(self.path):
                tail = ledger._journal_path(self.path)
                if tail.exists() and tail.stat().st_size:
                    with tail.open("rb") as stream:
                        stream.seek(-1, os.SEEK_END)
                        if stream.read() != b"\n":
                            raise RecoveryHold("unterminated journal record")
                data, errors = ledger._load_with_errors(self.path, force_reload=True)
                if errors or _pin(data) != self.pin:
                    raise RecoveryHold("invalid or stale durable prefix")
                if data["entries"] and data["snapshot_hash72_authority"] != ledger.HASH72_AUTHORITY:
                    raise RecoveryHold("legacy ledger requires separate reconciliation")
                yield data, fd
        finally:
            os.close(fd)

    def receipt(self, source, payload, before, after):
        if "admission_binding" not in payload or before != self.image:
            raise RecoveryHold("unbound transition or discontinuous VM81 image")
        if self.historical is not None:
            entry, metadata = self.historical
            if (source != entry["source"] or
                    ledger._canonical_payload(payload) != ledger._canonical_payload(entry["payload"])):
                raise RecoveryHold("reconstructed receipt differs from durable evidence")
            self.historical = None
        else:
            with self.verified() as (_, directory):
                # Keep the old pin on any ambiguous failure. A retry then fails
                # the prefix check if the previous write actually reached disk.
                record = ledger.make_unified_entry("RUNTIME_RECEIPT", source, payload, self.pin[1])
                result = ledger.append_unified_entry(self.path, record)
                os.fsync(directory)
                self.pin = _pin(result)
                metadata = {k: result[k] for k in ("entry_count", "tip_hash72", "ledger_hash72")}
        self.image = after
        payload["unified_ledger"] = metadata


def reconstruct(controller, path, checkpoint, replay_inputs, events_reconciled_through):
    """Replay one lineage from genesis. Only return a completely verified controller."""
    from hhs_runtime.hhs_pass219_vm81_admission_bridge_v1 import admit_and_execute_local

    target = GovernedLedger(path, checkpoint)
    supplied = deepcopy(tuple(replay_inputs))
    inputs = iter(supplied)
    with target.verified() as (data, _):
        entries = deepcopy(data["entries"])
    count = sum(e["kind"] == "RUNTIME_RECEIPT" for e in entries)
    if len(supplied) != count:
        raise RecoveryHold("one input bundle required per durable runtime receipt")
    if type(events_reconciled_through) is not int or events_reconciled_through != count:
        raise RecoveryHold("event reconciliation incomplete")
    controller._governed = target
    target.image = controller._image(controller.runtime)
    accumulator = ledger._empty_legacy_ledger_hash72()
    for index, entry in enumerate(entries, 1):
        tip = entry["entry_hash72"]
        accumulator, _, _ = ledger._ledger_transition(accumulator, index, tip)
        if entry["kind"] != "RUNTIME_RECEIPT":
            continue
        args = next(inputs, None)
        if args is None or "admission_binding" not in entry["payload"]:
            raise RecoveryHold("missing replay inputs or unbound receipt")
        target.historical = entry, dict(entry_count=index, tip_hash72=tip, ledger_hash72=accumulator)
        # Use the canonical admission, private native step and both audits.
        # Historical mode consumes one exact receipt without appending it.
        result = admit_and_execute_local(*args, controller=controller)
        if not result["canonical_vm81_mutation_performed"] or target.historical is not None:
            raise RecoveryHold("replay was not admitted")
    if controller.runtime.step != count or accumulator != target.pin[2]:
        raise RecoveryHold("incomplete replay or excess inputs")
    with target.verified():
        return controller
