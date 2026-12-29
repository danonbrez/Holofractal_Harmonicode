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

The Lean model proves rejection silence, accepted publication and protected-field preservation for finite paths under supplied validation flags. Its recovery view assumes a verified durable state. The model does not implement a storage engine. The Python tests check live handles, drift, rejection, successful durable reload and continuity across two admitted ticks. Automated process restart, recovery of historical unbound entries, durable event acknowledgements and cross-process writer coordination remain unverified. Keep the PR in draft.
