"""Reflexive cognitive compilation: exact finite transition and mapping witnesses.

Independent native C/Python relation checks; no semantic authority, runtime
admission or actual Hash216 persistence is inferred from synthetic examples.
"""
from __future__ import annotations

import ctypes
from dataclasses import replace
from pathlib import Path
import shutil
import subprocess
import tempfile

import pytest

from hhs_runtime.pass219.hhs_lane5_cognitive_compilation_v1 import (
    CognitiveSystem, detect_attractor, detect_conservation, detect_feedback,
    deduce_mapping, retrieve_isomorphism_candidate, structural_signature,
    PHASE_FAIL, PHASE_PASS, PHASE_UNRESOLVED,
)

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "hhs_runtime/c/hhs_lane5_cognitive_commuting_v1.c"


class CCommute(ctypes.Structure):
    _fields_ = [
        ("total_mapping", ctypes.c_uint8),
        ("bijective", ctypes.c_uint8),
        ("transition_commutes", ctypes.c_uint8),
        ("structural_isomorphism", ctypes.c_uint8),
        ("unmapped_count", ctypes.c_uint32),
        ("invalid_transition_count", ctypes.c_uint32),
        ("duplicate_image_count", ctypes.c_uint32),
        ("transition_mismatch_count", ctypes.c_uint32),
        ("first_mismatch_index", ctypes.c_uint32),
    ]


@pytest.fixture(scope="module")
def native():
    cc = shutil.which("cc")
    assert cc is not None, "required independent C structural witness compiler missing"
    with tempfile.TemporaryDirectory(prefix="hhs-cognitive-") as work:
        target = Path(work) / "libcognitive.so"
        subprocess.run(
            [cc, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-pedantic",
             "-fPIC", "-shared", str(SOURCE), "-o", str(target)],
            check=True, capture_output=True, text=True,
        )
        fn = ctypes.CDLL(str(target)).hhs_lane5_cognitive_commuting_v1
        ptr = ctypes.POINTER(ctypes.c_uint16)
        fn.argtypes = [ptr, ptr, ptr, ctypes.c_uint32, ctypes.POINTER(CCommute)]
        fn.restype = ctypes.c_int
        yield fn


def system(*, target=False):
    if not target:
        states = ("a", "b", "c", "d")
        successor = ("b", "a", "b", "d")
        goals = ("a",)
        identity, history = "source-graph", "history-source-216"
    else:
        states = ("u", "v", "w", "x")
        successor = ("v", "u", "u", "x")
        goals = ("v",)
        identity, history = "target-graph", "history-target-216"
    return CognitiveSystem(
        identity, states, successor,
        (("feedback",), ("feedback",), ("ingress",), ("closed",)),
        ((("mass", 1, 1), ("charge", 0, 1)),
         (("mass", 1, 1), ("charge", 0, 1)),
         (("mass", 1, 1), ("charge", 0, 1)),
         (("mass", 2, 1), ("charge", 0, 1))),
        goals, history,
    )


MAPPING = (("a", "v"), ("b", "u"), ("c", "w"), ("d", "x"))


def native_check(fn, a, b, mapping):
    n = len(a.states)
    assert len(b.states) == n
    ia = {name: index for index, name in enumerate(a.states)}
    ib = {name: index for index, name in enumerate(b.states)}
    left = (ctypes.c_uint16 * n)(*(ia[x] for x in a.successors))
    right = (ctypes.c_uint16 * n)(*(ib[x] for x in b.successors))
    map_index = dict(mapping)
    indexes = (ctypes.c_uint16 * n)(
        *(ib[map_index[x]] if x in map_index and map_index[x] in ib
          else 65535 for x in a.states)
    )
    observation = CCommute()
    assert fn(left, right, indexes, n, ctypes.byref(observation)) == 1
    return observation


def test_structural_signature_preserves_exact_ordered_source_and_history():
    a = system()
    signature = structural_signature(a)
    assert signature["state_order"] == list(a.states)
    assert signature["successor_order"] == list(a.successors)
    assert signature["historical_provenance"] == "history-source-216"
    assert signature["coarse_geometry"]["periodic_orbit_lengths"] == [1, 2]
    assert signature["hash216_persisted"] is False
    assert detect_feedback(a) == (("a", "b"), ("d",))
    reach = detect_attractor(a)
    assert reach["ordered_reachability"][2]["steps_to_goal"] == 2
    assert reach["ordered_reachability"][3]["reachable_goal"] is None
    assert reach["all_states_reach_goal"] is False
    assert detect_conservation(a) == ()


def test_native_python_commutation_and_goal_mapping_parity(native):
    a, b = system(), system(target=True)
    prefilter = retrieve_isomorphism_candidate(a, b)
    assert prefilter["structural_candidate"] is True
    assert prefilter["mapping_proven"] is False
    result = deduce_mapping(a, b, MAPPING)
    native_result = native_check(native, a, b, MAPPING)
    assert result["finite_structural_mapping_verified"] is True
    assert result["phase"] == PHASE_PASS
    assert native_result.structural_isomorphism == 1
    assert native_result.transition_commutes == 1
    assert result["cross_domain_semantic_equivalence_proven"] is False
    assert result["vm81_mutation_authorized"] is False
    assert result["good_closed_claimed"] is False
    assert result["source_history_ref"] != result["target_history_ref"]


def test_matching_coarse_geometry_is_not_evidence_of_commutation(native):
    a, b = system(), system(target=True)
    b = replace(b, successors=("v", "u", "v", "x"))
    assert retrieve_isomorphism_candidate(a, b)["coarse_geometry_match"] is True
    result = deduce_mapping(a, b, MAPPING)
    native_result = native_check(native, a, b, MAPPING)
    assert result["phase"] == PHASE_FAIL
    assert result["finite_structural_mapping_verified"] is False
    assert any(x["reason"] == "TRANSITION_DOES_NOT_COMMUTE" for x in result["all_discrepancies"])
    assert native_result.transition_commutes == 0
    assert native_result.structural_isomorphism == 0
    assert native_result.transition_mismatch_count == 1
    assert native_result.first_mismatch_index == 2


def test_boundary_goal_and_exact_coordinate_residuals_are_nonfungible(native):
    a, b = system(), system(target=True)
    b2 = replace(b, boundaries=(("feedback",), ("feedback",), ("ingress",), ("changed",)),
                 goals=("u",),
                 invariants=b.invariants[:2] +
                 ((("mass", 5, 3), ("charge", 0, 1)),) + b.invariants[3:])
    assert native_check(native, a, b2, MAPPING).structural_isomorphism == 1
    result = deduce_mapping(a, b2, MAPPING)
    reasons = [x["reason"] for x in result["all_discrepancies"]]
    assert "BOUNDARY_NOT_PRESERVED" in reasons
    assert "GOAL_ATTRACTOR_NOT_PRESERVED" in reasons
    assert "INVARIANT_COORDINATE_RESIDUAL" in reasons
    residual = next(x for x in result["all_discrepancies"]
                    if x["reason"] == "INVARIANT_COORDINATE_RESIDUAL")
    assert (residual["numerator"], residual["denominator"]) == ("2", "3")


def test_unknown_duplicate_and_incomplete_mappings_preserve_all_discrepancies(native):
    a, b = system(), system(target=True)
    invalid = (("a", "v"), ("a", "u"), ("b", "u"), ("c", "w"), ("ghost", "x"))
    result = deduce_mapping(a, b, invalid)
    assert result["phase"] == PHASE_FAIL
    assert result["ordered_candidate_pairs"] == [list(x) for x in invalid]
    kinds = [x["reason"] for x in result["all_discrepancies"]]
    assert "DUPLICATE_SOURCE_MAPPING" in kinds
    assert "UNKNOWN_MAPPING_ENDPOINT" in kinds
    assert "UNMAPPED_STATE" in kinds
    incomplete = native_check(native, a, b, MAPPING[:-1])
    assert incomplete.total_mapping == 0
    assert incomplete.structural_isomorphism == 0
    assert incomplete.unmapped_count == 1


def test_missing_successor_mapping_is_unresolved_not_a_false_contradiction():
    a, b = system(), system(target=True)
    # No image for a, so the b->a transition cannot yet be checked.
    partial = (("b", "u"), ("c", "w"), ("d", "x"))
    result = deduce_mapping(a, b, partial)
    reasons = [item["reason"] for item in result["all_discrepancies"]]
    assert result["phase"] == PHASE_UNRESOLVED
    assert "UNMAPPED_STATE" in reasons
    assert "TRANSITION_RELATION_UNRESOLVED" in reasons
    assert "TRANSITION_DOES_NOT_COMMUTE" not in reasons
    assert result["finite_structural_mapping_verified"] is False


def test_exact_conservation_residual_and_no_scalar_compensation():
    a = system()
    changed = replace(
        a, invariants=a.invariants[:2] +
        ((("mass", 1, 1), ("charge", 1, 2)),) + a.invariants[3:],
    )
    drift = detect_conservation(changed)
    assert len(drift) == 1
    assert drift[0] == {
        "source": "c", "target": "b", "coordinate": "charge",
        "numerator": "-1", "denominator": "2",
    }


def test_commuting_equally_drifting_systems_cannot_launder_conservation(native):
    a, b = system(), system(target=True)
    altered_coordinate = (("mass", 1, 1), ("charge", 1, 2))
    a = replace(a, invariants=a.invariants[:2] +
                (altered_coordinate,) + a.invariants[3:])
    b = replace(b, invariants=b.invariants[:2] +
                (altered_coordinate,) + b.invariants[3:])
    # Both domains now have identical nonconserved residuals. Their transition
    # maps commute, but matching violations do not imply ethical/algebraic closure.
    assert native_check(native, a, b, MAPPING).structural_isomorphism == 1
    result = deduce_mapping(a, b, MAPPING)
    assert result["finite_structural_mapping_verified"] is False
    assert result["phase"] == PHASE_FAIL
    codes = [item["reason"] for item in result["all_discrepancies"]]
    assert "SOURCE_DECLARED_INVARIANT_NOT_CONSERVED" in codes
    assert "TARGET_DECLARED_INVARIANT_NOT_CONSERVED" in codes
    assert result["source_conservation_residuals"][0]["numerator"] == "-1"
    assert result["source_conservation_residuals"][0]["denominator"] == "2"


def test_total_homomorphism_does_not_claim_bijective_isomorphism():
    a = CognitiveSystem(
        "two-states", ("a", "b"), ("a", "a"),
        ((), ()), ((), ()), ("a", "b"), "history-A",
    )
    b = CognitiveSystem(
        "one-state", ("u",), ("u",),
        ((),), ((),), ("u",), "history-B",
    )
    pairs = (("a", "u"), ("b", "u"))
    homo = deduce_mapping(a, b, pairs, require_isomorphism=False)
    iso = deduce_mapping(a, b, pairs)
    assert homo["finite_structural_mapping_verified"] is True
    assert homo["required_isomorphism"] is False
    assert iso["finite_structural_mapping_verified"] is False
    assert "DIFFERENT_STATE_CARDINALITY" in [x["reason"] for x in iso["all_discrepancies"]]


def test_invalid_hydration_rejected_before_deduction():
    a = system()
    cases = (
        replace(a, successors=("b", "a", "unseen", "d")),
        replace(a, states=("a", "a", "c", "d")),
        replace(a, goals=("unknown",)),
        replace(a, invariants=a.invariants[:1] +
                ((("charge", 0, 1), ("mass", 1, 1)),) + a.invariants[2:]),
        replace(a, invariants=a.invariants[:1] +
                ((("mass", 1, 0), ("charge", 0, 1)),) + a.invariants[2:]),
    )
    for invalid in cases:
        with pytest.raises(ValueError):
            invalid.validate()


def test_full_vm5184_finite_chain_is_bounded_and_memoized(native):
    count = 5184
    states = tuple("s" + str(i) for i in range(count))
    successor = states[1:] + states[-1:]
    base = CognitiveSystem(
        "long-chain", states, successor,
        ((),) * count, ((),) * count, (states[-1],), "history-chain",
    )
    projected = detect_attractor(base)
    assert projected["ordered_reachability"][0]["steps_to_goal"] == count - 1
    assert projected["ordered_reachability"][-1]["steps_to_goal"] == 0
    assert projected["periodic_orbits"] == [[states[-1]]]
    assert projected["all_states_reach_goal"] is True
    pairs = tuple((state, state) for state in states)
    native_result = native_check(native, base, base, pairs)
    py = deduce_mapping(base, base, pairs)
    assert native_result.structural_isomorphism == 1
    assert py["finite_structural_mapping_verified"] is True
    assert py["vm81_mutation_authorized"] is False
    assert py["hash216_persisted"] is False


def test_overbound_finite_projection_does_not_truncate():
    count = 5185
    states = tuple("s" + str(i) for i in range(count))
    system_candidate = CognitiveSystem(
        "too-large", states, states, ((),) * count, ((),) * count,
        (), "history-overbound",
    )
    with pytest.raises(ValueError, match="COGNITIVE_UNIQUE_BOUNDED_STATES_REQUIRED"):
        system_candidate.validate()


def test_untyped_hydration_and_mapping_inputs_are_not_silently_coerced():
    a, b = system(), system(target=True)
    invalid = (
        replace(a, states=["a", "b", "c", "d"]),
        replace(a, identity=7),
        replace(a, history_ref=0),
        replace(a, goals=["a"]),
        replace(a, boundaries=(("feedback",), ("feedback",), ("ingress",), ("closed", 9))),
        replace(a, invariants=a.invariants[:1] +
                ((("mass", True, 1), ("charge", 0, 1)),) + a.invariants[2:]),
    )
    for malformed in invalid:
        with pytest.raises(ValueError):
            malformed.validate()
    with pytest.raises(ValueError, match="COGNITIVE_TYPED_MAPPING_PAIRS_REQUIRED"):
        deduce_mapping(a, b, (("a", "v"), "not-a-pair"))
    with pytest.raises(ValueError, match="COGNITIVE_TYPED_MAPPING_PAIRS_REQUIRED"):
        deduce_mapping(a, b, (("a", 1),))


def test_reflexive_reasoning_function_revision_is_an_ordinary_candidate():
    prior = replace(system(), identity="cognitive-compiler-v1",
                    history_ref="history-of-compiler-v1")
    proposed = replace(system(target=True), identity="cognitive-compiler-v2",
                       history_ref="history-of-compiler-v2")
    observed = deduce_mapping(prior, proposed, MAPPING)
    assert observed["finite_structural_mapping_verified"] is True
    assert observed["source_history_ref"] == "history-of-compiler-v1"
    assert observed["target_history_ref"] == "history-of-compiler-v2"
    assert observed["vm81_mutation_authorized"] is False
    assert observed["good_closed_claimed"] is False
    altered = replace(proposed, successors=("v", "u", "v", "x"))
    rejected = deduce_mapping(prior, altered, MAPPING)
    assert rejected["phase"] == PHASE_FAIL
    assert rejected["finite_structural_mapping_verified"] is False
    assert rejected["vm81_mutation_authorized"] is False
