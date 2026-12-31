"""Pass 170 auxiliary replay is evidence for one separately authorized VM81 tick."""
from dataclasses import replace
from unittest.mock import patch

import pytest
from importlib import import_module

fixtures = import_module("test_pass219_i179_pass170_native_audio_replay" if not __package__
                         else ".test_pass219_i179_pass170_native_audio_replay", __package__)
_authorization, _body, _configure = fixtures._authorization, fixtures._body, fixtures._configure
audio, transport = fixtures.audio, fixtures.transport
from tools.pass219.verify_vm81_tick_atomicity import _action, _epistemic, all_pass_invariants
from hhs_python.runtime.hhs_runtime_controller import HHSRuntimeController
from hhs_runtime.hhs_unified_hash72_ledger_v1 import verify_unified_ledger
from hhs_runtime.hhs_pass219_vm81_admission_bridge_v1 import (
    VM81AdmissionBridgeError, admit_and_execute_local,
)


def test_signed_audio_feedback_tick_and_restart(monkeypatch, tmp_path):
    db = _configure(monkeypatch, tmp_path)
    scope = audio.AUDIO_CAPABILITY_SCOPE
    auth = _authorization(scope)
    result = transport.invoke_audio_language_python(_body(), authorization=auth)
    original = result["native_security_binding"]
    receipt = result["receipt_hash72"]
    binding = original["binding_hash72"]
    digest = original["harmonic_time_audio_ecc_digest72"]
    action = replace(_action(), action_id=audio.OPERATION_ID,
                     intent="consume the approved audio feedback receipt",
                     requested_scope=(scope,), minimum_necessary_scope=(scope,),
                     granted_scope=(scope,), originating_context=receipt,
                     authority_source_ids=(binding, digest))
    ledger = tmp_path / "ledger.json"
    before = db.read_bytes()

    def resume(approved, token, inputs=()):
        return HHSRuntimeController.recover(
            ledger_path=ledger, checkpoint=verify_unified_ledger(ledger),
            authorized_action=approved, audio_authorization=token,
            replay_inputs=inputs, events_reconciled_through=len(inputs))

    args = (action, all_pass_invariants(), _epistemic())
    for approved, token in (
        (action, None), (action, _authorization("unrelated")),
        (replace(action, originating_context="missing"), auth),
        (replace(action, authority_source_ids=(binding, "X" * 72)), auth),
        (replace(action, authority_source_ids=("X" * 72, digest)), auth),
        (replace(action, action_id="other"), auth),
    ):
        denied = resume(approved, token)
        with patch.object(type(denied.runtime), "runtime_step") as step:
            with pytest.raises(VM81AdmissionBridgeError):
                admit_and_execute_local(approved, *args[1:], controller=denied)
            step.assert_not_called()
        assert denied.runtime.step == 0
        assert verify_unified_ledger(ledger)["entry_count"] == 0

    controller = resume(action, auth)
    admit_and_execute_local(*args, controller=controller)
    assert controller.runtime.step == 1
    proof = controller.commit_receipt()["admission_binding"]["pass170_audio_feedback"]
    assert proof == {"receipt_hash72": receipt, "binding_hash72": binding,
                     "harmonic_time_audio_ecc_digest72": digest}
    assert auth.split()[-1] not in ledger.read_text()
    pin = verify_unified_ledger(ledger)
    assert pin["entry_count"] == 1
    restored = resume(action, auth, [args])
    assert restored.commit_receipt() == controller.commit_receipt()
    assert restored.runtime.step == 1
    assert verify_unified_ledger(ledger) == pin
    assert db.read_bytes() == before
