"""Independent exact-rational reference for Lane 5 atomic constraint witnesses.

Pure local computation: no VM81 mutation, Hash72 mint, Hash216 persistence,
Pass219 membrane decision, scheduler, or ethical-law substitution.
Native C implements the same mathematical fold independently.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Mapping, Sequence

FAIL, UNRESOLVED, PASS = -1, 0, 1

# Contract-bound mandatory set. An independent fixture testing six modality
# calculations must not be promoted to a fully witnessed E01-E18 bundle.
REQUIRED_MODALITIES_V1 = (
    "HARMONICODE", "LEAN4", "VM81", "C", "CPP", "PYTHON",
    "WOLFRAM", "CONWAY", "NARRATIVE", "GPU",
)


@dataclass(frozen=True)
class Witness:
    modality: str
    phase: int
    numerator: int
    denominator: int
    witness_ref: str
    implementation_ref: str
    input_ref: str
    scope_ref: str
    provenance_ref: str
    ordered_dependencies: tuple[tuple[str, str], ...] = ()

    def exact_residual(self) -> Fraction:
        if type(self.numerator) is not int or type(self.denominator) is not int:
            raise ValueError("EXACT_INTEGER_RESIDUAL_REQUIRED")
        if self.denominator <= 0:
            raise ValueError("POSITIVE_DENOMINATOR_REQUIRED")
        return Fraction(self.numerator, self.denominator)

    def cache_identity(self, constraint_id: str) -> tuple[object, ...]:
        # In-memory lookup identity, NOT an independently minted Hash216 key.
        return (constraint_id, self.modality, self.implementation_ref,
                self.input_ref, self.scope_ref, self.provenance_ref,
                self.ordered_dependencies)


@dataclass(frozen=True)
class WitnessQuery:
    """Exact pre-evaluation lookup requirements, not an authority token."""
    constraint_id: str
    modality: str
    implementation_ref: str
    input_ref: str
    scope_ref: str
    provenance_ref: str
    ordered_dependencies: tuple[tuple[str, str], ...] = ()

    def identity(self) -> tuple[object, ...]:
        return (self.constraint_id, self.modality, self.implementation_ref,
                self.input_ref, self.scope_ref, self.provenance_ref,
                self.ordered_dependencies)


def lookup_cached_witness(
    cache: Mapping[tuple[object, ...], Witness],
    query: WitnessQuery,
    *,
    dirty_constraints: Sequence[str] = (),
) -> Witness | None:
    """Reuse the *existing* immutable witness without invoking its evaluator.

    The caller supplies an exact version/input/scope/provenance/dependency
    identity and invalidation from the inherited dependency fabric. A matching
    local witness is not new proof of compositional admission.
    """
    if query.constraint_id in dirty_constraints:
        return None
    candidate = cache.get(query.identity())
    if candidate is None:
        return None
    if candidate.cache_identity(query.constraint_id) != query.identity():
        return None
    if candidate.phase not in (FAIL, UNRESOLVED, PASS) or not candidate.witness_ref:
        return None
    try:
        candidate.exact_residual()
    except ValueError:
        return None
    return candidate


def reconcile(required: Sequence[str], witnesses: Sequence[Witness]) -> dict[str, object]:
    """Resolve all *required* modality states in their declared positional order.

    A result is a preliminary observation for the inherited Pass219 membrane,
    not an E01-E18 legal finding or GOOD_CLOSED certification.
    """
    if not required or len(required) > 64 or len(set(required)) != len(required):
        raise ValueError("REQUIRED_MODALITIES_MUST_BE_UNIQUE_NONEMPTY_AND_AT_MOST_64")
    evidence: dict[str, list[Witness]] = {name: [] for name in required}
    unexpected: list[Witness] = []
    for witness in witnesses:
        if witness.modality in evidence:
            evidence[witness.modality].append(witness)
        else:
            unexpected.append(witness)
    quarantined: list[Witness] = list(unexpected)
    missing: list[str] = []
    discrepancy: list[str] = []
    observed: list[tuple[str, int, Fraction]] = []
    context: tuple[object, ...] | None = None
    for modality in required:
        records = evidence[modality]
        if len(records) != 1:
            missing.append(modality)
            if records:
                discrepancy.append(modality)
                quarantined.extend(records)
            continue
        w = records[0]
        if (w.phase not in (FAIL, UNRESOLVED, PASS) or
            not w.witness_ref or not w.implementation_ref or
            not w.input_ref or not w.scope_ref or not w.provenance_ref):
            missing.append(modality)
            discrepancy.append(modality)
            quarantined.append(w)
            continue
        try:
            residual = w.exact_residual()
        except ValueError:
            missing.append(modality)
            discrepancy.append(modality)
            quarantined.append(w)
            continue
        current_context = (w.input_ref, w.scope_ref, w.provenance_ref,
                           w.ordered_dependencies)
        if context is None:
            context = current_context
        elif current_context != context:
            discrepancy.append(modality)
        if w.phase == PASS and residual != 0:
            discrepancy.append(modality)
        observed.append((modality, w.phase, residual))

    if observed:
        first = (observed[0][1], observed[0][2])
        discrepancy.extend(
            modality for modality, phase, residual in observed[1:]
            if (phase, residual) != first
        )
    complete = not missing and not unexpected
    agreement = not discrepancy and not unexpected
    all_zero = complete and all(residual == 0 for _, _, residual in observed)
    if any(phase == FAIL for _, phase, _ in observed) or (complete and not all_zero):
        phase = FAIL
    elif not complete or not agreement or any(p == UNRESOLVED for _, p, _ in observed):
        phase = UNRESOLVED
    else:
        phase = PASS
    return {
        "schema": "HHS_LANE5_ATOMIC_CONSTRAINT_RECONCILIATION_OBSERVATION_V1",
        "required_modalities": list(required),
        "phase": phase,
        "complete": complete,
        "exact_agreement": agreement,
        "all_residuals_zero": all_zero,
        "missing_modalities": missing,
        "discrepant_modalities": [m for m in required if m in discrepancy],
        "unregistered_modalities": [w.modality for w in unexpected],
        "quarantined_witnesses": [
            {"modality": w.modality, "phase": w.phase,
             "numerator": str(w.numerator), "denominator": str(w.denominator),
             "witness_ref": w.witness_ref, "implementation_ref": w.implementation_ref,
             "input_ref": w.input_ref, "scope_ref": w.scope_ref,
             "provenance_ref": w.provenance_ref,
             "ordered_dependencies": [list(pair) for pair in w.ordered_dependencies]}
            for w in quarantined
        ],
        "ordered_residuals": [
            {"modality": name, "numerator": str(value.numerator),
             "denominator": str(value.denominator), "phase": state}
            for name, state, value in observed
        ],
        "vm81_mutation_authorized": False,
        "hash72_minted": False,
        "hash216_persisted": False,
        "good_closed_claimed": False,
    }


def fold_constraint_bundle(
    ordered_ids: Sequence[str],
    observations: Mapping[str, Mapping[str, object]],
) -> dict[str, object]:
    """Non-compensatory *candidate* fold over inherited ordered constraint IDs.

    Results are never ethical membrane decisions or GOOD_CLOSED evidence.
    Missing, extra or malformed observations remain explicit and fail closed.
    """
    if not ordered_ids or len(set(ordered_ids)) != len(ordered_ids):
        raise ValueError("ORDERED_CONSTRAINT_IDS_REQUIRED")
    required = set(ordered_ids)
    missing = [id_ for id_ in ordered_ids if id_ not in observations]
    unexpected = [id_ for id_ in observations if id_ not in required]
    observed: list[dict[str, object]] = []
    invalid: list[str] = []
    for id_ in ordered_ids:
        if id_ not in observations:
            continue
        item = observations[id_]
        phase = item.get("phase")
        if (type(phase) is not int or phase not in (FAIL, UNRESOLVED, PASS) or
            item.get("required_modalities") != list(REQUIRED_MODALITIES_V1) or
            item.get("complete") is not True or
            item.get("exact_agreement") is not True or
            item.get("all_residuals_zero") is not True or
            item.get("vm81_mutation_authorized") is not False or
            item.get("good_closed_claimed") is not False):
            invalid.append(id_)
        observed.append({"constraint_id": id_, "phase": phase,
                         "observation": dict(item)})
    if any(entry["phase"] == FAIL for entry in observed):
        aggregate = FAIL
    elif missing or unexpected or invalid or any(
        entry["phase"] == UNRESOLVED for entry in observed
    ):
        aggregate = UNRESOLVED
    else:
        aggregate = PASS
    return {
        "schema": "HHS_LANE5_ATOMIC_CONSTRAINT_BUNDLE_OBSERVATION_V1",
        "phase": aggregate,
        "complete": not (missing or unexpected or invalid),
        "ordered_results": observed,
        "missing_constraints": missing,
        "unexpected_constraints": unexpected,
        "invalid_observations": invalid,
        "vm81_mutation_authorized": False,
        "hash72_minted": False,
        "hash216_persisted": False,
        "good_closed_claimed": False,
        "candidate_specific_provider_coverage_verified": False,
    }


def affected_constraints(
    ordered_ids: Sequence[str],
    dependents: Mapping[str, Sequence[str]],
    changed: Sequence[str],
) -> tuple[str, ...]:
    """Finite dependency-closure observation; the Pass190 fabric still schedules.

    Cyclic dependency edges terminate by visited-set closure. No cycle is
    silently declared to have reached an algebraic fixed point.
    """
    if len(ordered_ids) != len(set(ordered_ids)):
        raise ValueError("DUPLICATE_CONSTRAINT_IDS")
    valid = set(ordered_ids)
    if any(node not in valid for node in changed):
        raise ValueError("UNKNOWN_CHANGED_CONSTRAINT")
    if any(node not in valid or any(child not in valid for child in children)
           for node, children in dependents.items()):
        raise ValueError("UNKNOWN_DEPENDENCY_ENDPOINT")
    dirty = set(changed)
    pending = list(changed)
    while pending:
        node = pending.pop()
        for child in dependents.get(node, ()):
            if child not in dirty:
                dirty.add(child)
                pending.append(child)
    return tuple(node for node in ordered_ids if node in dirty)


def reusable_witness(cached: Witness, current: Witness, constraint_id: str) -> bool:
    """Never reuse a prior result across changed input, scope, provenance,
    code identity or ordered dependency receipts. Comparison is exact, not
    merely a hash match; reuse still cannot authorize a composition.
    """
    return (cached.cache_identity(constraint_id) ==
            current.cache_identity(constraint_id) and cached == current)
