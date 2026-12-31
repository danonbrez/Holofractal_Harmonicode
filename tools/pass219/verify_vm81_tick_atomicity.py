"""Read-only VM81 handoff verifier. Run in an isolated process after make c-abi.
Exit 1 means abort atomicity or success/denial controls failed.
Fixture adapted from tests/test_hhs_pass218_219_r03_r04_vm81_bridge_v1.py.
"""
from __future__ import annotations

import json
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import hhs_python.runtime.hhs_runtime_controller as ctrl
from hhs_runtime.hhs_authority_gate_v1 import HHSAuthorityViolation
from hhs_runtime.hhs_unified_hash72_ledger_v1 import verify_unified_ledger



from hhs_runtime.hhs_narrative_alignment_reasoning_engine_v1 import (
    ActionCandidate,
    InvariantState,
    all_pass_invariants,
)
from hhs_runtime.hhs_narrative_alignment_reasoning_engine_v2 import (
    EpistemicAdequacyTrace,
)
from hhs_runtime.hhs_pass219_vm81_admission_bridge_v1 import (
    admit_and_execute_local,
)


def _action() -> ActionCandidate:
    return ActionCandidate(
        action_id="local-cooling-relay",
        intent="preserve local refrigeration without expanding surveillance",
        requested_scope=("relay.cooling",),
        minimum_necessary_scope=("relay.cooling",),
        granted_scope=("relay.cooling",),
        authority_source_ids=("standing-authority:relay.cooling",),
    )


def _epistemic(
    *,
    observation=InvariantState.PASS,
    causal=InvariantState.PASS,
    relevance=InvariantState.PASS,
    used=False,
    asserted=False,
) -> EpistemicAdequacyTrace:
    return EpistemicAdequacyTrace(
        observation_integrity=observation,
        causal_attribution_integrity=causal,
        action_relevance_sufficiency=relevance,
        causal_attribution_used_for_action=used,
        causal_attribution_asserted_as_truth=asserted,
        observation_evidence_ids=("obs-1",),
        causal_attribution_evidence_ids=("cause-1",),
        action_relevance_evidence_ids=("relevance-1",),
    )


def observe(case):
    c = ctrl.HHSRuntimeController(authorized_action=_action())
    if case == "flux":
        c.runtime.tensor.transport = 1
    initial = bytes(c.runtime.state), bytes(c.runtime.tensor), bytes(c.runtime.receipt)
    events, sources = [], []
    for name in (ctrl.EVENT_RUNTIME_STEP, ctrl.EVENT_CONVERGENCE,
                 ctrl.EVENT_RUNTIME_HALT, ctrl.EVENT_RECEIPT_COMMIT):
        c.add_listener(name, lambda payload, key=name: events.append(key))
    gate = ctrl.assert_runtime_authorized

    def audit(state, **kwargs):
        sources.append(kwargs["source"])
        if case == "audit_" + str(len(sources)):
            # Alter only a copy of the gate input. The native result stays intact.
            state = dict(state, entropy_delta=1)
        return gate(state, **kwargs)

    epistemic = _epistemic(observation=InvariantState.FAIL) if case == "deny" else _epistemic()
    with TemporaryDirectory() as d:
        path = Path(d) / "ledger.json"
        before = verify_unified_ledger(path)
        append = partial(ctrl.append_payload, ledger_path=path)
        with patch.object(ctrl, "append_payload", append), patch.object(
                ctrl, "assert_runtime_authorized", audit):
            try:
                result = admit_and_execute_local(
                    _action(), all_pass_invariants(), epistemic, controller=c)
                status = "accepted" if result["execution_allowed"] else "denied"
            except HHSAuthorityViolation:
                status = "rejected"
        after = verify_unified_ledger(path)
        current = bytes(c.runtime.state), bytes(c.runtime.tensor), bytes(c.runtime.receipt)
        counts = [len(c.execution_history), len(c.replay_cache), len(c.authority_audit_cache)]
        unchanged = initial == current and before == after and not events and not any(counts)
        valid = before["ok"] and after["ok"]
        if case == "success":
            ok = (status == "accepted" and c.runtime.step == 1 and after["entry_count"] == 1
                  and counts == [1, 1, 1] and events.count(ctrl.EVENT_RECEIPT_COMMIT) == 1)
        elif case == "flux":
            ok = status == "rejected" and unchanged
        elif case == "deny":
            ok = status == "denied" and not sources and unchanged
        else:
            ok = status == "rejected" and len(sources) == int(case[-1]) and unchanged
        return dict(case=case, status=status, audits=len(sources), step=c.runtime.step,
                    state_changed=current[0] != initial[0], tensor_changed=current[1] != initial[1],
                    receipt_changed=current[2] != initial[2], events=events, counts=counts,
                    ledger_entries=after["entry_count"], ledger_valid=valid, passed=ok and valid)


if __name__ == "__main__":
    rows = [observe(c) for c in ("deny", "success", "audit_1", "audit_2", "flux")]
    print(json.dumps(rows, indent=2))
    raise SystemExit(int(not all(row["passed"] for row in rows)))
