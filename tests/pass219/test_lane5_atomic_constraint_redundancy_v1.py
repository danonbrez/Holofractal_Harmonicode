"""Dependency-scoped C/Python exact witness fold parity and missing-proof guards.

Synthetic modality records test reconciliation mechanics; they are NOT live
Lean/VM81/Wolfram/GPU proof receipts or a Pass219 admission result.
"""
from __future__ import annotations

import ctypes
from dataclasses import replace
from pathlib import Path
import shutil
import subprocess
import tempfile

import pytest

from hhs_runtime.pass219.hhs_lane5_atomic_constraint_reference_v1 import (
    FAIL, PASS, UNRESOLVED, Witness, reconcile, affected_constraints,
    reusable_witness, WitnessQuery, lookup_cached_witness,
    fold_constraint_bundle, REQUIRED_MODALITIES_V1,
)

ROOT = Path(__file__).resolve().parents[2]
C_SOURCE = ROOT / "hhs_runtime/c/hhs_lane5_atomic_constraint_reconcile_v1.c"
REGISTRY = ROOT / "HHS_PASS_218_219_AGI_ETHICAL_INVARIANTS_v1.json"
MODALITIES = ("HARMONICODE", "LEAN4", "VM81", "C", "CPP", "PYTHON")


class CWitness(ctypes.Structure):
    _fields_ = [
        ("present", ctypes.c_uint8),
        ("phase", ctypes.c_int8),
        ("residual_numerator", ctypes.c_int64),
        ("residual_denominator", ctypes.c_uint64),
        ("witness_ref", ctypes.c_char_p),
    ]


class CFold(ctypes.Structure):
    _fields_ = [
        ("phase", ctypes.c_int8),
        ("complete", ctypes.c_uint8),
        ("exact_agreement", ctypes.c_uint8),
        ("all_residuals_zero", ctypes.c_uint8),
        ("missing_mask", ctypes.c_uint64),
        ("discrepancy_mask", ctypes.c_uint64),
    ]


@pytest.fixture(scope="module")
def native():
    cc = shutil.which("cc")
    assert cc is not None, "mandatory C witness computation requires a compiler"
    with tempfile.TemporaryDirectory(prefix="hhs-atomic-native-") as work:
        library = Path(work) / "libhhs_atomic_fold.so"
        subprocess.run(
            [cc, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
             "-pedantic", "-fPIC", "-shared", str(C_SOURCE), "-o", str(library)],
            check=True, capture_output=True, text=True,
        )
        fn = ctypes.CDLL(str(library)).hhs_lane5_atomic_constraint_fold_v1
        fn.argtypes = [ctypes.POINTER(CWitness), ctypes.c_uint32,
                       ctypes.c_uint64, ctypes.POINTER(CFold)]
        fn.restype = ctypes.c_int
        yield fn


def witness(modality, phase=PASS, numerator=0, denominator=1):
    return Witness(
        modality=modality, phase=phase,
        numerator=numerator, denominator=denominator,
        witness_ref="independent-test-witness:" + modality,
        implementation_ref="implementation-v1:" + modality,
        input_ref="immutable-input-72", scope_ref="scope-1",
        provenance_ref="provenance-1",
        ordered_dependencies=(("parent", "receipt-216"),),
    )


def compare(native, supplied, required=MODALITIES):
    py_result = reconcile(required, supplied)
    mapping = {w.modality: w for w in supplied}
    ordered = []
    strings = []
    for modality in required:
        w = mapping.get(modality)
        if w is None:
            ordered.append(CWitness(0, 0, 0, 0, None))
        else:
            raw = w.witness_ref.encode("ascii")
            strings.append(raw)
            ordered.append(CWitness(1, w.phase, w.numerator, w.denominator, raw))
    values = (CWitness * len(ordered))(*ordered)
    result = CFold()
    assert native(values, len(ordered), (1 << len(ordered)) - 1,
                  ctypes.byref(result)) == 1
    assert result.phase == py_result["phase"]
    assert bool(result.complete) == py_result["complete"]
    assert bool(result.exact_agreement) == py_result["exact_agreement"]
    assert bool(result.all_residuals_zero) == py_result["all_residuals_zero"]
    expected_missing = sum(1 << i for i, m in enumerate(required)
                           if m in py_result["missing_modalities"])
    assert result.missing_mask == expected_missing
    assert py_result["good_closed_claimed"] is False
    assert py_result["vm81_mutation_authorized"] is False
    assert py_result["hash216_persisted"] is False
    return result, py_result


def test_exact_native_python_parity_all_required_zero(native):
    observations = [witness(m) for m in MODALITIES]
    c, p = compare(native, observations)
    assert c.phase == PASS
    assert p["required_modalities"] == list(MODALITIES)


def test_missing_mandatory_modality_is_unresolved_not_implicitly_admitted(native):
    c, p = compare(native, [witness(m) for m in MODALITIES[:-1]])
    assert c.phase == UNRESOLVED
    assert c.missing_mask == 1 << 5
    assert p["missing_modalities"] == ["PYTHON"]
    assert p["complete"] is False


def test_exact_equivalent_nonzero_rationals_still_fail_original_constraint(native):
    states = [witness(m, phase=FAIL, numerator=1, denominator=2)
              for m in MODALITIES]
    states[1] = witness(MODALITIES[1], phase=FAIL, numerator=2, denominator=4)
    c, p = compare(native, states)
    assert c.phase == FAIL
    assert p["exact_agreement"] is True
    assert p["all_residuals_zero"] is False


def test_inconsistent_pass_claim_and_rational_violation_detected(native):
    states = [witness(m) for m in MODALITIES]
    states[2] = witness("VM81", phase=PASS, numerator=1, denominator=2)
    c, p = compare(native, states)
    assert c.phase == FAIL
    assert p["exact_agreement"] is False
    assert c.discrepancy_mask & (1 << 2)


def test_negative_64bit_extreme_is_compared_without_overflow(native):
    states = [witness(m, phase=FAIL, numerator=-(1 << 63),
                      denominator=1 << 63) for m in MODALITIES]
    states[3] = witness("C", phase=FAIL, numerator=-1, denominator=1)
    c, p = compare(native, states)
    assert c.phase == FAIL
    assert p["exact_agreement"] is True


def test_unresolved_and_fail_are_distinct(native):
    p = [witness(m) for m in MODALITIES]
    p[3] = witness("C", phase=UNRESOLVED)
    c, _ = compare(native, p)
    assert c.phase == UNRESOLVED
    p[4] = witness("CPP", phase=FAIL)
    c, _ = compare(native, p)
    assert c.phase == FAIL


def test_exact_cache_identity_prevents_stale_witness_reuse():
    prior = witness("PYTHON")
    assert reusable_witness(prior, replace(prior), "E07_CONSENT_VALIDITY")
    for altered in (
        replace(prior, scope_ref="scope-revoked"),
        replace(prior, input_ref="input-modified"),
        replace(prior, provenance_ref="new-evidence"),
        replace(prior, implementation_ref="new-code"),
        replace(prior, ordered_dependencies=(("parent", "other-receipt"),)),
        replace(prior, numerator=1),
    ):
        assert not reusable_witness(prior, altered, "E07_CONSENT_VALIDITY")


def test_inherited_e01_e18_order_and_finite_dirty_dependency_closure():
    import json
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    ids = registry["invariant_order"]
    assert len(ids) == 18
    assert len(ids) == len(set(ids))
    assert ids[0] == "E01_INTENTION_ALIGNMENT"
    assert ids[-1] == "E18_SAFETY_RECURSION_NO_SELF_GRANT"
    # Example edges are caller-declared dependencies, NOT invented ethical law.
    graph = {
        ids[6]: [ids[7], ids[9]],
        ids[7]: [ids[17]],
        ids[17]: [ids[6]],  # recursive cycle, visited-set closure terminates
    }
    dirty = affected_constraints(ids, graph, [ids[6]])
    assert dirty == (ids[6], ids[7], ids[9], ids[17])
    assert affected_constraints(ids, graph, [ids[12]]) == (ids[12],)
    assert len(ids) * len(MODALITIES) == 108
    assert len(dirty) * len(MODALITIES) == 24
    # Counts are logical positions, not measured hardware time or power.


def test_front_loaded_witness_reuse_is_exact_and_scoped():
    import json
    ids = json.loads(REGISTRY.read_text(encoding="utf-8"))["invariant_order"]
    cache = {}
    for constraint_id in ids:
        for modality in MODALITIES:
            w = witness(modality)
            cache[w.cache_identity(constraint_id)] = w

    dirty = affected_constraints(ids, {ids[0]: [ids[3]]}, [ids[0]])
    reused, requires_fresh = 0, 0
    for constraint_id in ids:
        for modality in MODALITIES:
            w = cache[witness(modality).cache_identity(constraint_id)]
            query = WitnessQuery(
                constraint_id, modality, w.implementation_ref, w.input_ref,
                w.scope_ref, w.provenance_ref, w.ordered_dependencies,
            )
            existing = lookup_cached_witness(
                cache, query, dirty_constraints=dirty,
            )
            if existing is None:
                requires_fresh += 1
            else:
                reused += 1
                assert existing is w
            # Exact version, scope, causal input, provenance, dependency changes
            # must all invalidate a cached record independently of dirty status.
            for changes in (
                {"implementation_ref": "new-bytecode"},
                {"input_ref": "changed-input"},
                {"scope_ref": "revoked-scope"},
                {"provenance_ref": "new-provenance"},
                {"ordered_dependencies": (("parent", "changed-receipt"),)},
            ):
                altered = replace(query, **changes)
                assert lookup_cached_witness(cache, altered) is None
    assert (reused, requires_fresh) == (16 * 6, 2 * 6)
    # Position counts only; no runtime benchmark, proof promotion or VM81 commit.


def test_all_ten_contract_modalities_are_mandatory_not_fabricated():
    import json
    contract_path = ROOT / "contracts/pass219/HHS_LANE5_ATOMIC_CONSTRAINT_HETEROGENEOUS_REDUNDANCY_V1.json"
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    all_required = tuple(contract["required_modalities"])
    assert len(all_required) == 10 == len(set(all_required))
    assert all_required == REQUIRED_MODALITIES_V1
    assert set(MODALITIES).issubset(all_required)
    assert contract["verified_candidate_specific_independent_providers"] == []
    assert contract["vm81_mutation_authority"] is False
    assert contract["hash72_mint_authority"] is False
    partial = reconcile(all_required, [witness(m) for m in MODALITIES])
    assert partial["phase"] == UNRESOLVED
    assert partial["complete"] is False
    assert partial["missing_modalities"] == list(all_required[len(MODALITIES):])
    assert partial["good_closed_claimed"] is False


def test_unregistered_and_duplicate_evidence_is_preserved_unresolved():
    valid = [witness(m) for m in MODALITIES]
    unknown = witness("UNREGISTERED_PROVIDER")
    case = reconcile(MODALITIES, valid + [unknown])
    assert case["phase"] == UNRESOLVED
    assert case["complete"] is False
    assert case["unregistered_modalities"] == ["UNREGISTERED_PROVIDER"]
    assert case["quarantined_witnesses"][0]["witness_ref"] == unknown.witness_ref
    duplicate = reconcile(MODALITIES, valid + [valid[0]])
    assert duplicate["phase"] == UNRESOLVED
    assert duplicate["missing_modalities"] == ["HARMONICODE"]
    assert len(duplicate["quarantined_witnesses"]) == 2
    assert duplicate["good_closed_claimed"] is False


def test_e01_e18_bundle_reduction_is_noncompensatory_and_source_ordered():
    import json
    ids = json.loads(REGISTRY.read_text(encoding="utf-8"))["invariant_order"]
    full_required = REQUIRED_MODALITIES_V1
    complete = {id_: reconcile(full_required, [witness(m) for m in full_required])
                for id_ in ids}
    good_candidate = fold_constraint_bundle(ids, complete)
    assert good_candidate["phase"] == PASS
    assert good_candidate["complete"] is True
    assert [item["constraint_id"] for item in good_candidate["ordered_results"]] == ids
    assert good_candidate["good_closed_claimed"] is False
    assert good_candidate["vm81_mutation_authorized"] is False
    assert good_candidate["candidate_specific_provider_coverage_verified"] is False
    six_only = {id_: reconcile(MODALITIES, [witness(m) for m in MODALITIES])
                for id_ in ids}
    rejected = fold_constraint_bundle(ids, six_only)
    assert rejected["phase"] == UNRESOLVED
    assert rejected["invalid_observations"] == ids

    # One failed required family cannot be compensated by 17 passing families.
    wrong = dict(complete)
    wrong[ids[5]] = reconcile(
        full_required, [witness(m, phase=FAIL, numerator=1) for m in full_required]
    )
    failed = fold_constraint_bundle(ids, wrong)
    assert failed["phase"] == FAIL
    assert failed["ordered_results"][5]["phase"] == FAIL

    # Missing or under-evidenced families cannot become an ethical PASS.
    absent = dict(complete)
    del absent[ids[7]]
    held = fold_constraint_bundle(ids, absent)
    assert held["phase"] == UNRESOLVED
    assert held["missing_constraints"] == [ids[7]]
    incomplete = dict(complete)
    incomplete[ids[7]] = reconcile(full_required, [witness(m) for m in full_required[:-1]])
    held = fold_constraint_bundle(ids, incomplete)
    assert held["phase"] == UNRESOLVED
    assert held["invalid_observations"] == [ids[7]]

    # An extra unregistered family must not vanish in silent normalization.
    extra = dict(complete)
    extra["UNREGISTERED"] = complete[ids[0]]
    held = fold_constraint_bundle(ids, extra)
    assert held["phase"] == UNRESOLVED
    assert held["unexpected_constraints"] == ["UNREGISTERED"]
