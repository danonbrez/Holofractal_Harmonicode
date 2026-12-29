"""Receipt-backed VM81 events. Consumers commit by identity before responding."""
from collections import deque
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
import os

from hhs_runtime import hhs_unified_hash72_ledger_v1 as ledger
from hhs_python.runtime.hhs_vm81_recovery import RecoveryHold, locked_prefix

ACK = "VM81_EVENT_ACK_V1"
INBOX = "VM81_EVENT_INBOX_V1"


@dataclass(frozen=True)
class Delivery:
    lineage: str
    consumer: str
    entry_count: int
    entry_hash72: str
    ordinal: int
    kind: str
    payload: dict

    @property
    def identity(self):
        # Retain the entire tuple, including the position within the receipt.
        return ledger._canonical_payload([
            "VM81_EVENT_V1", self.lineage, self.consumer, self.entry_count,
            self.entry_hash72, self.ordinal, self.kind,
        ])


class EventStream:
    def __init__(self, lineage, consumers):
        if not isinstance(lineage, str) or not lineage.strip():
            raise ValueError("a stable lineage identifier is required")
        if not isinstance(consumers, (tuple, list)) or not consumers or not all(
                isinstance(name, str) and name.strip() for name in consumers):
            raise ValueError("supply a nonempty sequence of consumer IDs")
        if len(set(consumers)) != len(consumers):
            raise ValueError("duplicate consumer")
        self.lineage = lineage
        self.consumers = tuple(sorted(consumers))
        self.pending = deque()
        self.busy = False

    def plan(self, kinds):
        if self.pending:
            raise RecoveryHold("prior tick has pending deliveries")
        return dict(version=1, lineage=self.lineage, consumers=list(self.consumers), kinds=kinds)

    def enqueue(self, runtime, receipt):
        metadata = receipt["unified_ledger"]
        for ordinal, kind in enumerate(receipt["admission_binding"]["events"]["kinds"]):
            for name in self.consumers:
                self.pending.append(Delivery(
                    self.lineage, name, metadata["entry_count"], metadata["tip_hash72"],
                    ordinal, kind, deepcopy(receipt if kind == "receipt_commit" else runtime),
                ))

    def replay_ack(self, entry):
        if (not self.pending or entry["source"] != ACK or
                entry["payload"] != {"identity": self.pending[0].identity}):
            raise RecoveryHold("unexpected, duplicate or reordered event acknowledgement")
        self.pending.popleft()

    def drain(self, target, handlers):
        if self.busy:
            raise RecoveryHold("recursive delivery is not permitted")
        self.busy = True
        delivered = 0
        try:
            while self.pending:
                item = self.pending[0]
                with target.verified():
                    pass  # Recheck ownership before calling out, then release file locks.
                # An exception or a lost reply leaves this identity pending.
                reply = handlers[item.consumer](deepcopy(item))
                if type(reply) is not str or reply != item.identity:
                    raise RecoveryHold("consumer did not acknowledge the exact delivery")
                target.append(ACK, ACK, {"identity": item.identity})
                self.pending.popleft()
                delivered += 1
            return delivered
        finally:
            self.busy = False


class DurableInbox:
    """Reference consumer. Its logical effect is one verified inbox entry per ID."""

    def __init__(self, path):
        self.path = Path(path).resolve()

    def __call__(self, delivery):
        key = delivery.identity
        body = {"identity": key, "payload": delivery.payload}
        with locked_prefix(self.path) as (data, directory):
            found = False
            for entry in data["entries"]:
                if entry["kind"] != INBOX or entry["source"] != INBOX:
                    raise RecoveryHold("inbox requires its own ledger")
                if entry["payload"]["identity"] == key:
                    if found or ledger._canonical_payload(entry["payload"]) != ledger._canonical_payload(body):
                        raise RecoveryHold("conflicting inbox delivery")
                    found = True
            if not found:
                record = ledger.make_unified_entry(INBOX, INBOX, body, data["tip_hash72"])
                ledger.append_unified_entry(self.path, record)
            os.fsync(directory)
        return key
