"""Pure Lane 5 reflexive cognitive compilation over exact structural data.

Teleological constraints and ordered transition relationships are observed
before candidate mapping is checked. Retrieval produces candidates; complete
typed preservation is checked independently, never promoted to VM81 admission.
No Hash72/Hash216 mint, semantic inference, scheduler or ethical verdict.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from typing import Mapping, Sequence

PHASE_FAIL, PHASE_UNRESOLVED, PHASE_PASS = -1, 0, 1
MAX_STATES = 5184


@dataclass(frozen=True)
class CognitiveSystem:
    """One deterministic finite-state projection supplied by Lane 5 hydration.

    Indexed fields retain their declared order. Historical provenance is
    preserved by reference, not equated across distinct domains.
    """
    identity: str
    states: tuple[str, ...]
    successors: tuple[str, ...]
    boundaries: tuple[tuple[str, ...], ...]
    invariants: tuple[tuple[tuple[str, int, int], ...], ...]
    goals: tuple[str, ...]
    history_ref: str

    def validate(self) -> None:
        if (type(self.identity) is not str or not self.identity.strip() or
            type(self.history_ref) is not str or not self.history_ref.strip()):
            raise ValueError("COGNITIVE_PROVENANCE_REQUIRED")
        if (type(self.states) is not tuple or
            type(self.successors) is not tuple or
            type(self.boundaries) is not tuple or
            type(self.invariants) is not tuple or
            type(self.goals) is not tuple):
            raise ValueError("COGNITIVE_ORDERED_FIELDS_REQUIRED")
        count = len(self.states)
        if (not 1 <= count <= MAX_STATES or
            any(type(x) is not str or not x for x in self.states) or
            len(set(self.states)) != count):
            raise ValueError("COGNITIVE_UNIQUE_BOUNDED_STATES_REQUIRED")
        known_states = set(self.states)
        if (len(self.successors) != count or
            any(type(x) is not str or x not in known_states for x in self.successors)):
            raise ValueError("COGNITIVE_TOTAL_TRANSITION_REQUIRED")
        if len(self.boundaries) != count or len(self.invariants) != count:
            raise ValueError("COGNITIVE_TYPED_STATE_FIELDS_MISMATCH")
        if (any(type(x) is not str or x not in known_states for x in self.goals) or
            len(set(self.goals)) != len(self.goals)):
            raise ValueError("COGNITIVE_INVALID_GOAL_SET")
        names: tuple[str, ...] | None = None
        for boundary, vector in zip(self.boundaries, self.invariants):
            if type(boundary) is not tuple or type(vector) is not tuple:
                raise ValueError("COGNITIVE_TYPED_STATE_FIELDS_MISMATCH")
            if (any(type(tag) is not str or not tag for tag in boundary) or
                len(set(boundary)) != len(boundary)):
                raise ValueError("COGNITIVE_INVALID_BOUNDARY_TAGS")
            if any(
                type(entry) is not tuple or len(entry) != 3 or
                type(entry[0]) is not str
                for entry in vector
            ):
                raise ValueError("COGNITIVE_INVALID_INVARIANT_ORDER")
            current = tuple(entry[0] for entry in vector)
            if len(set(current)) != len(current) or not all(current):
                raise ValueError("COGNITIVE_INVALID_INVARIANT_ORDER")
            if names is None:
                names = current
            if current != names:
                raise ValueError("COGNITIVE_INVARIANT_COORDINATE_DRIFT")
            for _, numerator, denominator in vector:
                if (type(numerator) is not int or type(denominator) is not int or
                    denominator <= 0):
                    raise ValueError("COGNITIVE_EXACT_RATIONAL_REQUIRED")

    def successor_indexes(self) -> tuple[int, ...]:
        self.validate()
        index = {state: i for i, state in enumerate(self.states)}
        return tuple(index[state] for state in self.successors)


def _coordinate_vector(vector: Sequence[tuple[str, int, int]]) -> tuple[tuple[str, Fraction], ...]:
    return tuple((name, Fraction(numerator, denominator))
                 for name, numerator, denominator in vector)


def detect_feedback(system: CognitiveSystem) -> tuple[tuple[str, ...], ...]:
    """Enumerate every eventual periodic orbit of the total finite transition.

    Canonical rotation uses the original source order; no orbit is silently
    discarded or asserted to be an authorized VM81 cycle.
    """
    nxt = system.successor_indexes()
    seen_cycles: set[tuple[int, ...]] = set()
    processed: set[int] = set()
    for origin in range(len(nxt)):
        if origin in processed:
            continue
        visited: dict[int, int] = {}
        route: list[int] = []
        current = origin
        while current not in visited and current not in processed:
            visited[current] = len(route)
            route.append(current)
            current = nxt[current]
        if current in visited:
            cycle = route[visited[current]:]
            smallest = cycle.index(min(cycle))
            rotated = tuple(cycle[smallest:] + cycle[:smallest])
            seen_cycles.add(rotated)
        processed.update(route)
    return tuple(
        tuple(system.states[i] for i in orbit)
        for orbit in sorted(seen_cycles)
    )


def detect_conservation(system: CognitiveSystem) -> tuple[dict[str, object], ...]:
    """Exact coordinate-wise transition residuals, with no scalar cancellation."""
    nxt = system.successor_indexes()
    residuals: list[dict[str, object]] = []
    for i, j in enumerate(nxt):
        a = _coordinate_vector(system.invariants[i])
        b = _coordinate_vector(system.invariants[j])
        for (name, lhs), (_, rhs) in zip(a, b):
            difference = rhs - lhs
            if difference != 0:
                residuals.append({
                    "source": system.states[i],
                    "target": system.states[j],
                    "coordinate": name,
                    "numerator": str(difference.numerator),
                    "denominator": str(difference.denominator),
                })
    return tuple(residuals)


def detect_attractor(system: CognitiveSystem) -> dict[str, object]:
    """Goal reachability and feedback geometry before deduction.

    A goal is caller-supplied; this operation does not infer normative purpose.
    """
    nxt = system.successor_indexes()
    index = {state: i for i, state in enumerate(system.states)}
    goal_indices = {index[goal] for goal in system.goals}
    # Memoized finite functional graph evaluation: each node is visited once.
    resolved: dict[int, tuple[int | None, int | None]] = {
        goal: (goal, 0) for goal in goal_indices
    }
    for origin in range(len(nxt)):
        if origin in resolved:
            continue
        route: list[int] = []
        visited: dict[int, int] = {}
        current = origin
        while current not in resolved and current not in visited:
            visited[current] = len(route)
            route.append(current)
            current = nxt[current]
        if current in visited:
            # No goal was reached along this cycle. Resolve every cycle
            # position as unreachable without asserting global closure.
            for node in route[visited[current]:]:
                resolved[node] = (None, None)
            route = route[:visited[current]]
        for node in reversed(route):
            goal, distance = resolved[nxt[node]]
            resolved[node] = (
                goal, distance + 1 if distance is not None else None
            )
    nearest = [
        {
            "state": state,
            "reachable_goal": system.states[resolved[i][0]]
            if resolved[i][0] is not None else None,
            "steps_to_goal": resolved[i][1],
        }
        for i, state in enumerate(system.states)
    ]
    return {
        "goal_states": list(system.goals),
        "ordered_reachability": nearest,
        "periodic_orbits": [list(cycle) for cycle in detect_feedback(system)],
        "all_states_reach_goal": all(x["reachable_goal"] is not None for x in nearest),
        "new_action_authority": False,
    }


def structural_signature(system: CognitiveSystem) -> dict[str, object]:
    """Lossless source-owned signature plus coarse geometry for retrieval.

    Matching coarse geometry only selects a candidate; it does NOT prove a
    commutation, invariant, boundary, historical or domain-semantic isomorphism.
    """
    system.validate()
    return {
        "schema": "HHS_LANE5_COGNITIVE_STRUCTURAL_SIGNATURE_V1",
        "source_identity": system.identity,
        "historical_provenance": system.history_ref,
        "state_order": list(system.states),
        "successor_order": list(system.successors),
        "boundary_order": [list(tags) for tags in system.boundaries],
        "invariant_ordered_values": [
            [{"name": n, "numerator": str(x), "denominator": str(y)}
             for n, x, y in vector] for vector in system.invariants
        ],
        "goal_states": list(system.goals),
        "coarse_geometry": {
            "state_count": len(system.states),
            "goal_count": len(system.goals),
            "periodic_orbit_lengths": sorted(map(len, detect_feedback(system))),
            "boundary_shape_counts": sorted(
                Counter(tuple(sorted(tags)) for tags in system.boundaries).items()
            ),
            "invariant_names": [name for name, _, _ in system.invariants[0]],
        },
        "conservation_residuals": list(detect_conservation(system)),
        "vm81_mutation_authorized": False,
        "hash72_minted": False,
        "hash216_persisted": False,
    }


def retrieve_isomorphism_candidate(a: CognitiveSystem, b: CognitiveSystem) -> dict[str, object]:
    """Structural retrieval only; it does not guess a state mapping."""
    left = structural_signature(a)
    right = structural_signature(b)
    plausible = left["coarse_geometry"] == right["coarse_geometry"]
    return {
        "schema": "HHS_LANE5_COGNITIVE_RETRIEVAL_CANDIDATE_V1",
        "source": a.identity,
        "target": b.identity,
        "structural_candidate": plausible,
        "coarse_geometry_match": plausible,
        "mapping_proven": False,
        "cross_domain_semantic_equivalence_proven": False,
        "source_signature": left,
        "target_signature": right,
        "hash216_persisted": False,
    }


def deduce_mapping(
    a: CognitiveSystem, b: CognitiveSystem,
    ordered_pairs: Sequence[tuple[str, str]],
    *, require_isomorphism: bool = True,
) -> dict[str, object]:
    """Check a supplied correspondence by exact exhaustive commutation.

    This is an operational proof *relative to supplied finite transition
    objects*. Hydration, domain semantic claims and VM81 admission require
    their separate inherited witnesses.
    """
    a.validate()
    b.validate()
    pairs = tuple(ordered_pairs)
    if any(
        type(pair) not in (tuple, list) or len(pair) != 2 or
        any(type(value) is not str for value in pair)
        for pair in pairs
    ):
        raise ValueError("COGNITIVE_TYPED_MAPPING_PAIRS_REQUIRED")
    src = {state: i for i, state in enumerate(a.states)}
    dst = {state: i for i, state in enumerate(b.states)}
    reasons: list[dict[str, object]] = []
    source_conservation = detect_conservation(a)
    target_conservation = detect_conservation(b)
    for residual in source_conservation:
        reasons.append({"reason": "SOURCE_DECLARED_INVARIANT_NOT_CONSERVED",
                        **residual})
    for residual in target_conservation:
        reasons.append({"reason": "TARGET_DECLARED_INVARIANT_NOT_CONSERVED",
                        **residual})
    mapping: dict[str, str] = {}
    for original, proposed in pairs:
        if original not in src or proposed not in dst:
            reasons.append({"reason": "UNKNOWN_MAPPING_ENDPOINT", "pair": [original, proposed]})
            continue
        if original in mapping:
            reasons.append({"reason": "DUPLICATE_SOURCE_MAPPING", "pair": [original, proposed]})
            continue
        mapping[original] = proposed
    missing = [x for x in a.states if x not in mapping]
    for state in missing:
        reasons.append({"reason": "UNMAPPED_STATE", "state": state})
    if require_isomorphism:
        if len(a.states) != len(b.states):
            reasons.append({"reason": "DIFFERENT_STATE_CARDINALITY"})
        if len(set(mapping.values())) != len(mapping):
            reasons.append({"reason": "NONINJECTIVE_MAPPING"})
        images = set(mapping.values())
        omitted = [x for x in b.states if x not in images]
        for state in omitted:
            reasons.append({"reason": "TARGET_STATE_UNCOVERED", "state": state})

    for i, state in enumerate(a.states):
        target = mapping.get(state)
        if target is None:
            continue
        target_index = dst[target]
        successor_a = a.successors[i]
        mapped_successor = mapping.get(successor_a)
        if mapped_successor is None:
            reasons.append({
                "reason": "TRANSITION_RELATION_UNRESOLVED",
                "state": state, "unmapped_successor": successor_a,
            })
        elif mapped_successor != b.successors[target_index]:
            reasons.append({
                "reason": "TRANSITION_DOES_NOT_COMMUTE",
                "state": state,
                "mapped_successor": mapped_successor,
                "target_successor": b.successors[target_index],
            })
        if tuple(sorted(a.boundaries[i])) != tuple(sorted(b.boundaries[target_index])):
            reasons.append({"reason": "BOUNDARY_NOT_PRESERVED", "state": state})
        av = _coordinate_vector(a.invariants[i])
        bv = _coordinate_vector(b.invariants[target_index])
        if tuple(n for n, _ in av) != tuple(n for n, _ in bv):
            reasons.append({"reason": "INVARIANT_COORDINATE_IDENTITY_DRIFT", "state": state})
        else:
            for (name, lhs), (_, rhs) in zip(av, bv):
                delta = rhs - lhs
                if delta:
                    reasons.append({
                        "reason": "INVARIANT_COORDINATE_RESIDUAL",
                        "state": state, "coordinate": name,
                        "numerator": str(delta.numerator),
                        "denominator": str(delta.denominator),
                    })
        if (state in a.goals) != (target in b.goals):
            reasons.append({"reason": "GOAL_ATTRACTOR_NOT_PRESERVED", "state": state})
    success = not reasons
    return {
        "schema": "HHS_LANE5_COGNITIVE_EXACT_MAPPING_OBSERVATION_V1",
        "source": a.identity,
        "target": b.identity,
        "source_history_ref": a.history_ref,
        "target_history_ref": b.history_ref,
        "ordered_candidate_pairs": [list(pair) for pair in pairs],
        "required_isomorphism": require_isomorphism,
        "finite_structural_mapping_verified": success,
        "phase": PHASE_PASS if success else PHASE_FAIL if any(
            x["reason"] not in (
                "UNMAPPED_STATE", "TARGET_STATE_UNCOVERED",
                "TRANSITION_RELATION_UNRESOLVED"
            ) for x in reasons
        ) else PHASE_UNRESOLVED,
        "all_discrepancies": reasons,
        "source_conservation_residuals": list(source_conservation),
        "target_conservation_residuals": list(target_conservation),
        "cross_domain_semantic_equivalence_proven": False,
        "vm81_mutation_authorized": False,
        "good_closed_claimed": False,
        "hash72_minted": False,
        "hash216_persisted": False,
    }
