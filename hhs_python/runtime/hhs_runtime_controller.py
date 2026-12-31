# ============================================================================
# hhs_python/runtime/hhs_runtime_controller.py
# HARMONICODE / HHS
# CANONICAL RUNTIME CONTROLLER
#
# PURPOSE
# -------
# Authoritative runtime execution controller for:
#
#   - deterministic VM execution
#   - receipt-chain ownership
#   - graph ingestion
#   - replay execution
#   - websocket streaming
#   - sandbox execution
#   - multimodal orchestration
#
# ALL runtime execution MUST flow through this controller.
#
# ============================================================================

from __future__ import annotations

import ctypes
import time
import uuid
import threading

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable, Any

from hhs_python.runtime.hhs_ctypes_bridge import (
    HHSRuntimeBridge
)
from hhs_runtime.hhs_authority_gate_v1 import assert_runtime_authorized
from hhs_runtime.hhs_unified_hash72_ledger_v1 import append_payload

# ============================================================================
# RUNTIME EVENTS
# ============================================================================

EVENT_RUNTIME_STEP = "runtime_step"
EVENT_RUNTIME_HALT = "runtime_halt"
EVENT_RECEIPT_COMMIT = "receipt_commit"
EVENT_CONVERGENCE = "runtime_convergence"
EVENT_ORBIT = "runtime_orbit"

# ============================================================================
# SANDBOX
# ============================================================================

@dataclass
class HHSSandbox:
    sandbox_id: str
    created_at: float
    runtime: HHSRuntimeBridge
    active: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)

# ============================================================================
# RUNTIME CONTROLLER
# ============================================================================

class HHSRuntimeController:
    """Canonical runtime execution authority.

    Production state transitions are receipt-atomic.  Public ``step`` delegates
    to ``authorized_tick``; the unreceipted transition primitive is private.
    Public ``commit_receipt`` is retained only as a compatibility/read surface
    for the most recent already-authorized receipt and cannot create a detached
    receipt or mutate runtime state.
    """

    @staticmethod
    def _semantic_root(action):
        from dataclasses import fields
        from hhs_runtime.hhs_hash72_kernel_authority_v1 import canonical_payload
        from hhs_runtime.hhs_pass219_vm81_admission_bridge_v1 import (
            ActionCandidate, VM81AdmissionBridgeError,
        )

        if type(action) is not ActionCandidate:
            raise VM81AdmissionBridgeError("invalid semantic root action")
        # canonical_payload has a fallback string encoder. Do not let arbitrary
        # objects, floats or list aliases enter the authorization comparison.
        for field in fields(action):
            value = getattr(action, field.name)
            if field.name in ("action_id", "intent", "originating_context"):
                valid = type(value) is str
            elif field.name == "reversible":
                valid = type(value) is bool
            else:
                valid = type(value) is tuple and all(type(x) is str for x in value)
            if not valid:
                raise VM81AdmissionBridgeError("invalid semantic root field")
        return canonical_payload(action.to_dict())

    def __init__(self, *, authorized_action=None, audio_authorization=None):
        self._audio_authorization = audio_authorization
        self._authorized_root = (None if authorized_action is None
                                 else self._semantic_root(authorized_action))
        self.runtime = HHSRuntimeBridge()
        self.runtime_lock = threading.RLock()
        self.listeners: Dict[str, List[Callable]] = {}
        self.sandboxes: Dict[str, HHSSandbox] = {}
        self.execution_history = []
        self.replay_cache = []
        self.authority_audit_cache = []
        self._governed = None
        self._event_stream = None

    @classmethod
    def recover(cls, *, ledger_path, checkpoint, replay_inputs, events_reconciled_through=None,
                event_lineage=None, event_consumers=None, authorized_action=None,
                audio_authorization=None):
        """Resume an independently selected, verified local ethical tick lineage."""
        from hhs_python.runtime.hhs_vm81_recovery import reconstruct
        controller = cls(authorized_action=authorized_action, audio_authorization=audio_authorization)
        if event_lineage is not None or event_consumers is not None:
            from hhs_python.runtime.hhs_vm81_events import EventStream
            controller._event_stream = EventStream(event_lineage, event_consumers)
        return reconstruct(controller, ledger_path, checkpoint, replay_inputs, events_reconciled_through)

    def deliver_pending(self, handlers):
        """Explicit post-commit delivery. Retry this method, never the tick."""
        with self.runtime_lock:
            if self._event_stream is None:
                raise RuntimeError("durable delivery requires a governed event stream")
            return self._event_stream.drain(self._governed, handlers)

    @property
    def pending_deliveries(self):
        with self.runtime_lock:
            if self._event_stream is None:
                return ()
            return tuple(item.identity for item in self._event_stream.pending)

    # =====================================================================
    # EVENT SYSTEM
    # =====================================================================

    def add_listener(self, event_name: str, callback: Callable):
        if event_name not in self.listeners:
            self.listeners[event_name] = []
        self.listeners[event_name].append(callback)

    def emit_event(self, event_name: str, payload: Dict):
        listeners = self.listeners.get(event_name, [])
        for callback in listeners:
            try:
                callback(payload)
            except Exception as e:
                print(f"[HHS EVENT ERROR] {event_name}: {e}")

    # =====================================================================
    # EXECUTION
    # =====================================================================

    def step(self):
        """Advance exactly one production step with an inseparable receipt commit."""
        return self.authorized_tick(
            source="HHSRuntimeController.step"
        )["runtime"]

    def run_steps(self, count: int):
        results = []
        for _ in range(count):
            if self.runtime.halted:
                break
            results.append(self.step())
        return results

    def halt(self):
        with self.runtime_lock:
            self.runtime.runtime_halt()
            runtime_state = self.runtime.export_runtime_dict()
            self.emit_event(EVENT_RUNTIME_HALT, runtime_state)
            return runtime_state

    # =====================================================================
    # RECEIPTS
    # =====================================================================

    def _stage_receipt(self, candidate: HHSRuntimeBridge, source: str):
        """Seal and audit only the private candidate."""
        candidate.receipt_commit()
        receipt_data = {
            "step": candidate.step,
            "state_hash72": candidate.state_hash72,
            "receipt_hash72": candidate.receipt_hash72,
        }
        runtime_state = candidate.export_runtime_dict()
        authority_audit = assert_runtime_authorized(
            runtime_state,
            source=source,
            receipt=receipt_data,
            require_receipt=True,
        ).to_dict()
        receipt_data["authority_audit"] = authority_audit

        return receipt_data

    @staticmethod
    def _publish_receipt(source: str, receipt_data: Dict):
        unified_ledger = append_payload(
            "RUNTIME_RECEIPT",
            source,
            receipt_data,
        )
        receipt_data["unified_ledger"] = {
            "entry_count": unified_ledger.get("entry_count"),
            "tip_hash72": unified_ledger.get("tip_hash72"),
            "ledger_hash72": unified_ledger.get("ledger_hash72"),
        }

    def commit_receipt(self):
        """Return already-authorized receipt lineage without mutating runtime state.

        This compatibility method deliberately does *not* call
        ``runtime.receipt_commit``.  If the current state has no matching
        authorized receipt it returns a fail-closed observation instead of
        manufacturing a detached receipt.
        """
        with self.runtime_lock:
            runtime_state = self.runtime.export_runtime_dict()
            if self.replay_cache:
                latest = self.replay_cache[-1]
                if (
                    latest.get("step") == runtime_state.get("step")
                    and latest.get("state_hash72") == runtime_state.get("state_hash72")
                    and latest.get("receipt_hash72") == runtime_state.get("receipt_hash72")
                ):
                    observed = dict(latest)
                    observed["compatibility_observation_only"] = True
                    observed["detached_receipt_commit_allowed"] = False
                    return observed

            return {
                "step": runtime_state.get("step"),
                "state_hash72": runtime_state.get("state_hash72", ""),
                "receipt_hash72": runtime_state.get("receipt_hash72", ""),
                "compatibility_observation_only": True,
                "detached_receipt_commit_allowed": False,
                "authorized_receipt_available": False,
                "reason": "DETACHED_RECEIPT_COMMIT_FORBIDDEN",
            }

    @staticmethod
    def _image(runtime):
        return bytes(runtime.state), bytes(runtime.tensor), bytes(runtime.receipt)

    def _audio_feedback(self, action):
        """Consume an independently selected I179 receipt through signed read-only replay."""
        from hhs_runtime.hhs_pass219_vm81_admission_bridge_v1 import VM81AdmissionBridgeError

        scope = "pass170.audio_language.feedback"
        operation = "public.audio_language.feedback.run"
        if action.action_id != operation and scope not in action.effective_scope:
            return None
        if action.action_id != operation or scope not in action.effective_scope:
            raise VM81AdmissionBridgeError("audio operation and scope must agree")

        from fastapi import HTTPException
        from hhs_runtime.pass219.pass170_audio_transport_i178 import replay_audio_language_python

        receipt = action.originating_context
        if not receipt or not self._audio_authorization:
            raise VM81AdmissionBridgeError("audio receipt and capability required")
        try:
            replay = replay_audio_language_python(receipt, authorization=self._audio_authorization)
        except HTTPException as exc:
            raise VM81AdmissionBridgeError("audio replay denied") from exc

        original = replay["security_binding"]
        current = replay["native_replay_binding"]
        digest = original.get("harmonic_time_audio_ecc_digest72")
        binding = original.get("binding_hash72")
        if (replay["receipt_hash72"] != receipt or replay["reexecuted"] is not False
                or replay["canonical_vm81_mutated"] is not False
                or original.get("operation_id") != operation or original.get("required_scope") != scope
                or original.get("principal") != current["principal"]
                or original.get("harmonic_time_audio_ecc_valid") is not True
                or original.get("harmonic_time_audio_ecc_schema") !=
                    "HHS_HARMONIC_TIME_AUDIO_PHASE_ECC_WITNESS_V1"
                or type(digest) is not str or len(digest) != 72
                or current["original_binding_hash72"] != binding
                or binding not in action.authority_source_ids or digest not in action.authority_source_ids):
            raise VM81AdmissionBridgeError("audio ECC lineage mismatch")
        for record, expected in ((original, binding), (current, current["replay_binding_hash72"])):
            gate = record.get("native", {})
            if (gate.get("binding_hash72") != expected or any(gate.get(k) is not True for k in (
                    "admitted", "signed_capability_bound", "harmonic_time_audio_ecc_bound",
                    "raw5184_audio_hydration_bound", "receipt_replay_binding_bound",
                    "internal_pq_oriented_signal_bound", "auxiliary_persistence_only"))
                    or any(gate.get(k) is not False for k in (
                        "public_crypto_primitive", "standardized_pq_crypto_claim",
                        "independent_key_or_kem_authority", "canonical_vm81_mutation_authority",
                        "new_hash72_mint_authority", "hash216_persistence_authority",
                        "floating_point_canonical_authority"))):
                raise VM81AdmissionBridgeError("audio native boundary mismatch")
        # A renewed replay token for the same principal must not alter historical bytes.
        return {"receipt_hash72": receipt, "binding_hash72": binding,
                "harmonic_time_audio_ecc_digest72": digest}

    def authorized_action_tick(self, *, inputs, expected):
        """Re-evaluate frozen inputs against one protected local tick epoch."""
        from hhs_runtime.hhs_pass219_vm81_admission_bridge_v1 import (
            EthicalDecision, EvaluationPhase, VM81AdmissionBridgeError, evaluate_action_v2,
        )

        with self.runtime_lock:
            before = self._image(self.runtime)
            root = self._authorized_root
            if root is None or self._semantic_root(inputs[0]) != root:
                raise VM81AdmissionBridgeError("independent semantic root required")
            frozen = deepcopy(inputs)
            action = frozen[0]
            checked = evaluate_action_v2(*frozen, phase=EvaluationPhase.PROSPECTIVE)
            if (checked != expected or
                    checked.evaluation.decision is not EthicalDecision.EXECUTE_LOCAL_PROVISIONAL or
                    tuple(checked.evaluation.scope.effective_scope) != action.effective_scope):
                raise VM81AdmissionBridgeError("action or effective authority changed")
            if not set(action.external_effect_set).issubset(action.effective_scope):
                raise VM81AdmissionBridgeError("effect outside effective scope")
            source = "HHS_PASS219_ETHICAL_ADMISSION:" + checked.trace_receipt_hash72
            return self._tick_locked(source, before, (action, checked, root))

    def authorized_tick(self, source: str = "HHSRuntimeController.authorized_tick"):
        """Plain provenance cannot stand in for an evaluated action."""
        if source.startswith("HHS_PASS219_ETHICAL_ADMISSION:"):
            raise ValueError("ethical tick requires structured admission")
        with self.runtime_lock:
            return self._tick_locked(source, self._image(self.runtime))

    def _tick_locked(self, source, before, admission=None):
        from hhs_runtime.hhs_pass219_vm81_admission_bridge_v1 import (
            _validated_authorized_tick,
        )

        # The bridge owns value-only ctypes state, tensor and receipt.
        if admission is None and self._authorized_root is not None:
            raise ValueError("scoped controller requires structured admission")
        if admission is not None:
            action, checked, root = admission
            if root != self._authorized_root or root != self._semantic_root(action):
                raise RuntimeError("semantic root changed before execution")
            feedback = self._audio_feedback(action)
        candidate = deepcopy(self.runtime)
        candidate.runtime_step()
        runtime_state = candidate.export_runtime_dict()
        receipt_source = f"{source}.receipt"
        receipt_data = self._stage_receipt(candidate, receipt_source)
        authority_audit = assert_runtime_authorized(
            runtime_state,
            source=source,
            receipt=receipt_data,
            require_receipt=True,
        ).to_dict()
        packet = _validated_authorized_tick({
            "runtime": runtime_state,
            "receipt": receipt_data,
            "authority_audit": authority_audit,
        })

        if admission is not None:
            from hhs_runtime.hhs_hash72_kernel_authority_v1 import hash72_kernel_digest

            if candidate.step != self.runtime.step + 1:
                raise RuntimeError("admission requires exactly one VM81 transition")
            # Persist commitments, never raw narrative or native state bytes.
            binding = {
                "operation": "VM81_LOCAL_TICK_V1",
                "semantic_root_hash72": hash72_kernel_digest(
                    "VM81_AUTHORIZED_SEMANTIC_ROOT_V1", root, width=72),
                "trace": checked.trace_receipt_hash72,
                "action": hash72_kernel_digest("VM81_ACTION", action.to_dict(), width=72),
                "effects": hash72_kernel_digest("VM81_EFFECTS", {
                    "effective": list(action.effective_scope),
                    "external": list(action.external_effect_set),
                }, width=72),
                "evaluation": hash72_kernel_digest("VM81_EVALUATION", checked.to_dict(), width=72),
                "prior_step": self.runtime.step,
                "prior_receipt": self.runtime.receipt_hash72,
                "pre": hash72_kernel_digest("VM81_IMAGE", [x.hex() for x in before], width=72),
                "post": hash72_kernel_digest(
                    "VM81_IMAGE", [x.hex() for x in self._image(candidate)], width=72),
                "state_hash72": candidate.state_hash72,
                "receipt_hash72": candidate.receipt_hash72,
            }
            if feedback is not None:
                binding["pass170_audio_feedback"] = feedback
            if self._event_stream is not None:
                kinds = [EVENT_RUNTIME_STEP]
                if runtime_state["converged"]:
                    kinds.append(EVENT_CONVERGENCE)
                if runtime_state["halted"]:
                    kinds.append(EVENT_RUNTIME_HALT)
                binding["events"] = self._event_stream.plan(kinds + [EVENT_RECEIPT_COMMIT])
            binding["binding_hash72"] = hash72_kernel_digest("VM81_BOUND_TICK", binding, width=72)
            receipt_data["admission_binding"] = binding
        if admission is not None and (
                root != self._authorized_root or root != self._semantic_root(action)):
            raise RuntimeError("semantic root changed before commit")
        if before != self._image(self.runtime):
            raise RuntimeError("VM81 pre-state changed during evaluation")
        # Keep every retained bridge and ctypes reference live across publication.
        copies = [(dst, src, ctypes.sizeof(dst))
                  for dst, src in ((self.runtime.state, candidate.state),
                                   (self.runtime.tensor, candidate.tensor),
                                   (self.runtime.receipt, candidate.receipt))]

        historical = self._governed is not None and self._governed.historical is not None
        if self._governed is None:
            self._publish_receipt(receipt_source, receipt_data)
        else:
            self._governed.receipt(receipt_source, receipt_data, before, self._image(candidate))
        for dst, src, size in copies:
            ctypes.memmove(ctypes.byref(dst), ctypes.byref(src), size)
        self.execution_history.append(deepcopy(runtime_state))
        self.replay_cache.append(deepcopy(receipt_data))
        self.authority_audit_cache.append(deepcopy(receipt_data["authority_audit"]))

        if self._event_stream is not None:
            self._event_stream.enqueue(runtime_state, receipt_data)
        if historical:
            return packet

        # Listener writes must not change the accepted packet or replay data.
        self.emit_event(EVENT_RUNTIME_STEP, deepcopy(runtime_state))
        if runtime_state["converged"]:
            self.emit_event(EVENT_CONVERGENCE, deepcopy(runtime_state))
        if runtime_state["halted"]:
            self.emit_event(EVENT_RUNTIME_HALT, deepcopy(runtime_state))
        self.emit_event(EVENT_RECEIPT_COMMIT, deepcopy(receipt_data))
        return packet

    # =====================================================================
    # SANDBOXES
    # =====================================================================

    def create_sandbox(self, metadata: Optional[Dict] = None) -> HHSSandbox:
        sandbox_id = str(uuid.uuid4())
        sandbox = HHSSandbox(
            sandbox_id=sandbox_id,
            created_at=time.time(),
            runtime=HHSRuntimeBridge(),
            metadata=metadata or {},
        )
        self.sandboxes[sandbox_id] = sandbox
        return sandbox

    def destroy_sandbox(self, sandbox_id: str):
        if sandbox_id in self.sandboxes:
            self.sandboxes[sandbox_id].active = False
            del self.sandboxes[sandbox_id]

    def sandbox_step(self, sandbox_id: str):
        sandbox = self.sandboxes[sandbox_id]
        sandbox.runtime.runtime_step()
        sandbox.runtime.receipt_commit()

        runtime_state = sandbox.runtime.export_runtime_dict()
        receipt_data = {
            "step": sandbox.runtime.step,
            "state_hash72": sandbox.runtime.state_hash72,
            "receipt_hash72": sandbox.runtime.receipt_hash72,
        }

        authority_audit = assert_runtime_authorized(
            runtime_state,
            source="HHSRuntimeController.sandbox_step",
            receipt=receipt_data,
            require_receipt=True,
        ).to_dict()

        runtime_state["authority_audit"] = authority_audit
        runtime_state["receipt"] = receipt_data
        return runtime_state

    # =====================================================================
    # REPLAY
    # =====================================================================

    def replay_from_index(self, start_index: int):
        if start_index < 0:
            start_index = 0
        return self.execution_history[start_index:]

    def latest_runtime_state(self):
        return self.runtime.export_runtime_dict()

    # =====================================================================
    # GRAPH INGESTION
    # =====================================================================

    def export_graph_node(self):
        runtime_state = self.runtime.export_runtime_dict()
        return {
            "node_type": "runtime_state",
            "step": runtime_state["step"],
            "state_hash72": runtime_state["state_hash72"],
            "receipt_hash72": runtime_state["receipt_hash72"],
            "transport_flux": runtime_state["transport_flux"],
            "orientation_flux": runtime_state["orientation_flux"],
            "constraint_flux": runtime_state["constraint_flux"],
            "converged": runtime_state["converged"],
            "halted": runtime_state["halted"],
        }

    # =====================================================================
    # VECTOR CACHE
    # =====================================================================

    def export_vector_record(self):
        runtime_state = self.runtime.export_runtime_dict()
        hash72 = runtime_state["state_hash72"]
        vector = [ord(ch) / 255.0 for ch in hash72]
        return {
            "hash72": hash72,
            "vector": vector,
            "step": runtime_state["step"],
        }

    # =====================================================================
    # MULTIMODAL ENVELOPE
    # =====================================================================

    def export_multimodal_packet(self):
        runtime_state = self.runtime.export_runtime_dict()
        return {
            "runtime": runtime_state,
            "graph_node": self.export_graph_node(),
            "vector_record": self.export_vector_record(),
        }

# ============================================================================
# SELF TEST
# ============================================================================

def controller_self_test():
    controller = HHSRuntimeController()
    controller.run_steps(5)
    controller.commit_receipt()

    print()
    print("RUNTIME STATE")
    print(controller.latest_runtime_state())
    print()
    print("GRAPH NODE")
    print(controller.export_graph_node())
    print()
    print("VECTOR RECORD")
    print(controller.export_vector_record())

# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    controller_self_test()
