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
