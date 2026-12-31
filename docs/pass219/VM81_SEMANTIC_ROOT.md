# Independent semantic authorization for local VM81 ticks

Orientation at 11da95f6a5a7b9f8cc365b8ed44392aa8b300b87 on PR #934

| Boundary | Source and responsibility |
| --- | --- |
| Native state | HARMONICODE_VM_RUNTIME.c and hhs_runtime_abi.c expose the runtime. The latter includes hhs_runtime_exact_abi.c. The exact aggregate carries the 1.30 cell wall, 1.31 signature boundary and 1.32 environmental recovery. The separate Pass 175 vm81_invariant_kernel.c is not evidence of a call from this tick. |
| Protected tick | hhs_pass219_vm81_admission_bridge_v1 → HHSRuntimeController.authorized_action_tick → _tick_locked → candidate.runtime_step → receipt staging and hhs_authority_gate_v1 → packet validation → unified Hash72 ledger → live buffer copy → events. Recovery reuses this path. |
| Service boundaries | The registry, gateway, SRCG, interposer, runtime contract, constraint enforcement and pure executor failure policy retain their own guards. No service registration supplies user semantics here. |
| Transport and time | runtime_transport_protocol, multimodal_workspace_ingress_v1, verbatim ingestion/database, projection orchestrator/manifold and Pass 220 shared root fabric carry lineage or projections. The reality translator and pass170_audio_native_abi_i179 audio witnesses do not authorize actions. |
| Rendering | Pass 220 holofractal relativistic game engine projection and floating point output remain outside admission. |
| Formal scope | AgentScopeBoundary.lean preserves Scope.semanticRoot and assumes Admission.semanticsMatch. This Python comparison supplies a local predicate. No Lean refinement or end-to-end signed environmental admission is inferred. |

The trusted controller owner supplies authorized_action at construction and
again independently on recover. Use the original approved ActionCandidate,
never a proposal, replay inputs, or the ledger as the source of approval.
One controller represents one fixed scope. An unconfigured controller can
still perform ordinary steps but cannot execute ethical actions. A controller
owner is trusted. This does not authenticate the owner or provision a publisher.

Compare the complete typed canonical action before staging and bind a
domain-separated Hash72 commitment through the existing admission binding.
Revalidate before append. Neither a matching evaluation nor a Hash72 string
alone authorizes execution. Older receipts without the binding fail closed
on replay. Run the atomicity, event delivery, bridge and recovery checks in
pass219-vm81-execution-atomic.yml with the native cell wall linked.
