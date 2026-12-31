# VM81 local tick recovery invariant

This contract extends the baseline in VM81_TICK_COMPOSITION_AND_ROLLBACK.md. It applies to a controller-owned lineage. A process must identify that lineage independently of a source label before selecting a restart point. The unified ledger can contain other kinds of records and other producers.

## Decision at restart

Let D be the last contiguous verified durable prefix for the selected lineage and V the externally visible runtime image. A successful recovery requires V = replay(D), including tensor, receipt, step, state identity and parent receipt. A running process must never advertise a successful restart based solely on a matching step counter.

| Fault point | Required restart action |
| --- | --- |
| Before durable append | Discard the candidate. Resume the previous verified image. |
| Unknown write outcome, partial record or invalid chain | Stop publication. Verify the journal and its snapshot independently. Do not blindly repeat or truncate a write. |
| Complete durable append before in-memory copy | Reconstruct the committed successor once and verify its complete native image against the binding. Never advance the ledger a second time. |
| During state copy or before callbacks | Discard volatile memory. Use the same durable successor. |
| During event delivery | Resume only unacknowledged events using a durable identity composed of lineage, entry identity, event kind and ordinal. Consumers must deduplicate. |

If the prior image, verified replay inputs, authority evidence or event acknowledgement state cannot be recovered, hold the affected lineage for reconciliation. A digest alone cannot reconstruct the image. No caller may infer successful delivery from a durable receipt alone. A ledger configured without durable flush does not certify this boundary.

## What this revision implements

The canonical local ethical bridge re-evaluates a private copy of the inputs under the runtime lock. The local effect labels must belong to the effective scope. The candidate can advance only one step. Before append, the controller compares the live state, tensor and receipt byte-for-byte to the captured pre-state. The unified ledger entry includes a native Hash72 commitment to the evaluation, action, scope, declared effects and transition. The ledger binds the parent under its append lock. Raw narrative and native image bytes are not added to the receipt.

This is a structural binding to the supplied authority evidence. It does not authenticate an external issuer, reconcile arbitrary device effects with scope names, or make an injected legacy controller authoritative. A source label cannot grant admission. Direct runtime maintenance ticks retain their original API outside the ethical provenance namespace.

The bridge and all three ctypes buffers keep their identities. Use runtime_lock for consistent multi-field reads and any direct mutation. Unsynchronized native writers are outside the controller protocol. Plain ticks retain their receipt format. Bound ethical receipts intentionally extend the ledger payload.

## Verification boundary

The Lean model proves rejection silence, accepted publication and protected-field preservation for finite paths under supplied validation flags. Its recovery view assumes a verified durable state. The model does not implement a storage engine. The Python tests check live handles, drift, rejection, successful durable reload and continuity across two admitted ticks. The original model leaves process recovery to the implementation. The governed restart protocol below covers cooperating writers and bound local receipts. Keep the PR in draft.

## Governed restart entry point

Call HHSRuntimeController.recover with the following keyword arguments in a POSIX process. The original constructor still starts a new runtime. A host resuming an existing lineage must use recover and must not fall back to the constructor after an error.

- ledger_path selects a controller-owned ledger in an existing directory. All runtime receipts on that path must belong to one uninterrupted local ethical lineage from genesis. Other record kinds participate in ledger verification.
- checkpoint is an independently approved verify_unified_ledger result for this exact path. The count, tip and accumulator must agree with a forced reload. Trusting the latest local file without an independent checkpoint cannot establish freshness.
- replay_inputs supplies one ordered tuple of original positional arguments to admit_and_execute_local per committed tick. Retain these in authorized storage outside the receipt. The host must recover the original authority evidence before calling this entry point.
- events_reconciled_through is the externally confirmed runtime step through which prior events have been reconciled. Pass zero for an empty lineage. The host owns acknowledgements and must hold an uncertain lineage. The argument is a caller assertion, not a delivery proof.

The controller privately re-evaluates the supplied inputs using the existing VM81 path. Each generated receipt must match the corresponding canonical payload and source exactly. Replay consumes no new ledger entries and emits no historical callbacks. On success the controller contains the native image, receipt observations, history and caches. Register new listeners only after successful return.

A subsequent ethical tick must extend the same image and ledger pin. The governed path rechecks the complete prefix and uses the existing parent-checked append under both the ledger thread lock and a POSIX advisory lock on its containing directory. This serializes cooperating restart writers. Do not mix them with ordinary writers, external file replacements, or concurrent compaction. A lost append acknowledgement requires reconciliation before a new attempt. A new request after a successful restart is a new operation. Replay does not deduplicate arbitrarily resubmitted business requests.

No unbound maintenance ticks, native changes outside the replay inputs, missing grants, ambiguous event histories or incomplete journal tails can be used to resume a governed lineage. Hold on any exception. This API does not automatically select a lineage, authenticate the caller, store an acknowledgement log or reconstruct missing inputs. Recovery and guarded continuation perform full-prefix validation. The verifier exercises process death, not hardware power loss.

Run the existing verify_vm81_recovery_boundary.py and test_vm81_tick_atomicity.py suites. The process probe supplies its own known test evidence and confirmed event cursor. Production hosts must obtain both independently.

## Durable event mode (new governed lineages)

The cursor interface above remains available for legacy lineages. A new lineage can instead use the following protocol from its first ethical tick. The event plan is part of each admission binding before the runtime receipt is written. An event-enabled history cannot silently change consumers, switch lineage, remove the plan or override outstanding deliveries with an integer cursor.

```python
from hhs_python.runtime.hhs_runtime_controller import HHSRuntimeController
from hhs_python.runtime.hhs_vm81_events import DurableInbox

controller = HHSRuntimeController.recover(
    authorized_action=independently_approved_action,
    ledger_path=owned_ledger,
    checkpoint=approved_checkpoint,
    replay_inputs=approved_replay_inputs,
    event_lineage=stable_lineage_id,
    event_consumers=("local-observer",),
)
handlers = {"local-observer": DurableInbox(observer_ledger)}
controller.deliver_pending(handlers)
# After each successful admit_and_execute_local(..., controller=controller),
# call controller.deliver_pending(handlers) again before the next tick.
```

Each consumer must own a separate durable inbox path distinct from the controller ledger. Keep the path stable. Provision its directory and protect the data as runtime evidence. Use a unique owner-approved lineage identifier across deployments. Both ledgers require cooperating POSIX writers and durable flush.

1. Runtime step, optional convergence and halt, then receipt commit are ordered by ordinal. Consumer IDs are sorted within each ordinal. Replay reconstructs the event payloads privately from the verified tick and restores the ordered pending queue.
2. Delivery identity consists of version, lineage ID, consumer ID, runtime receipt entry position and Hash72, ordinal and kind. A handler receives a detached Delivery and must return its exact identity only after committing the logical effect. The reference inbox commits one entry per identity and verifies payload equality on retries.
3. A successful reply appends one VM81_EVENT_ACK_V1 record under the same verified controller ledger pin. An ACK advances the ledger tip without advancing VM81. Checkpoint counts include ACKs. Supply replay inputs only for runtime receipts. Recovery rejects stray, repeated or out-of-order acknowledgements and never calls handlers. A pending delivery holds the next tick for that lineage.
4. On an exception or lost reply, retry delivery with the same consumer and idempotency key. For ambiguous ledger writes, recover against a newly approved checkpoint first. Do not resubmit the action. The durable record of the receiving effect must survive across these attempts.
5. Existing add_listener callbacks remain transient observations without a delivery guarantee. Do not duplicate a durable effect through them. No handler should wait for another thread to acquire this controller's runtime lock. Independent consumers that require independent availability should use separate lineages.

The exactly-once property applies to the verified inbox entry. Calls may repeat. Arbitrary external services require their own atomic effect-and-key transaction, persistent deduplication, and authenticated replies. This protocol does not turn a callback return value into proof of an external effect. The reference path validates full ledgers and scans the inbox for a prior identity. Bounded-latency performance and hardware power loss are outside these tests.

### Regression record

Base 0b9890ec on PR #934. Changes touch the controller, governed recovery, event delivery module, event tests, hosted atomic workflow and this contract. Run `PYTHONPATH=. python tests/pass219/test_vm81_event_delivery.py -v` alongside the existing tick and restart probes. Process death is injected before the first call, after inbox commit and after ACK append. Two processes also race on one pending delivery. Other controls cover wrong replies, unavailable consumers, stale pins, changed lineage or consumers, invalid ACK ordering and conflicting inbox data.
