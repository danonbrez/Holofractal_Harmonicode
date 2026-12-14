"""Pure expressive modality projection for Lane 5 reflexive cognitive compilation.

Art carries creator-specific, medium-specific representations of relationships.
Observer responses remain independent reports; neither resemblance nor
reported resonance certifies structural deduction, ethical admission, or VM81.
No Hash72/Hash216 identity or persistence is minted by this module.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence
import re

PHASE_FAIL, PHASE_UNRESOLVED, PHASE_ACCOUNTED = -1, 0, 1
EXPRESSIVE_MODALITIES = (
    "NARRATIVE", "MUSIC", "VISUAL_SIMULATION", "GEOMETRY",
    "SURREALISM", "RHETORIC", "IMAGE", "INTERACTIVE_SIMULATION",
)
_GIT_BLOB = re.compile(r"^[0-9a-f]{40}$")


def _unique_labels(items: tuple[str, ...], field: str) -> None:
    if type(items) is not tuple or any(type(x) is not str or not x.strip() for x in items):
        raise ValueError("EXPRESSIVE_INVALID_" + field)
    if len(items) != len(set(items)):
        raise ValueError("EXPRESSIVE_DUPLICATE_" + field)


@dataclass(frozen=True)
class StructuralMeaning:
    kernel_ref: str
    ordered_relationships: tuple[str, ...]
    provenance_ref: str

    def validate(self) -> None:
        if (type(self.kernel_ref) is not str or not self.kernel_ref.strip() or
            type(self.provenance_ref) is not str or not self.provenance_ref.strip()):
            raise ValueError("EXPRESSIVE_KERNEL_PROVENANCE_REQUIRED")
        _unique_labels(self.ordered_relationships, "RELATIONSHIPS")
        if not self.ordered_relationships:
            raise ValueError("EXPRESSIVE_EMPTY_KERNEL")


@dataclass(frozen=True)
class SourceArtifact:
    """Exact Git-blob locator, not a claim that its content was examined."""
    source_path: str
    git_blob: str
    content_ref: str

    def validate(self) -> None:
        if (type(self.source_path) is not str or not self.source_path or
            self.source_path.startswith("/") or
            any(part in ("", ".", "..") for part in self.source_path.split("/")) or
            type(self.git_blob) is not str or
            not _GIT_BLOB.fullmatch(self.git_blob) or
            type(self.content_ref) is not str or not self.content_ref.strip()):
            raise ValueError("EXPRESSIVE_INVALID_SOURCE_ANCHOR")


@dataclass(frozen=True)
class CarrierLink:
    relationship_ref: str
    presentation_locus_ref: str
    expressive_interpretation_ref: str

    def validate(self) -> None:
        if any(type(x) is not str or not x.strip() for x in (
            self.relationship_ref,
            self.presentation_locus_ref,
            self.expressive_interpretation_ref,
        )):
            raise ValueError("EXPRESSIVE_INVALID_CARRIER_LINK")


@dataclass(frozen=True)
class ExpressiveProjection:
    projection_ref: str
    kernel_ref: str
    modality: str
    creator_ref: str
    subjective_style_ref: str
    artifact: SourceArtifact
    ordered_carriers: tuple[CarrierLink, ...]
    unresolved_relationships: tuple[str, ...]
    historical_provenance_ref: str

    def validate(self) -> None:
        if any(type(x) is not str or not x.strip() for x in (
            self.projection_ref, self.kernel_ref, self.creator_ref,
            self.subjective_style_ref, self.historical_provenance_ref,
        )):
            raise ValueError("EXPRESSIVE_PROJECTION_PROVENANCE_REQUIRED")
        if self.modality not in EXPRESSIVE_MODALITIES:
            raise ValueError("EXPRESSIVE_UNKNOWN_MODALITY")
        self.artifact.validate()
        if type(self.ordered_carriers) is not tuple:
            raise ValueError("EXPRESSIVE_UNORDERED_CARRIERS")
        for link in self.ordered_carriers:
            if not isinstance(link, CarrierLink):
                raise ValueError("EXPRESSIVE_INVALID_CARRIER")
            link.validate()
        _unique_labels(self.unresolved_relationships, "UNRESOLVED")


@dataclass(frozen=True)
class ObserverExperience:
    """An observer's attributed testimony, never an inferred internal state."""
    report_ref: str
    observer_ref: str
    projection_ref: str
    reported_recognitions: tuple[str, ...]
    reported_unresolved: tuple[str, ...]
    reported_novel: tuple[str, ...]
    experience_ref: str
    interpretation_scope_ref: str

    def validate(self) -> None:
        if any(type(x) is not str or not x.strip() for x in (
            self.report_ref, self.observer_ref, self.projection_ref,
            self.experience_ref, self.interpretation_scope_ref,
        )):
            raise ValueError("EXPRESSIVE_OBSERVER_PROVENANCE_REQUIRED")
        for names, title in (
            (self.reported_recognitions, "RECOGNITIONS"),
            (self.reported_unresolved, "OBSERVER_UNRESOLVED"),
            (self.reported_novel, "OBSERVER_NOVEL"),
        ):
            _unique_labels(names, title)


def project_relationships(
    meaning: StructuralMeaning,
    projection: ExpressiveProjection,
) -> dict[str, object]:
    """Preserve a complete structural ledger through an expressive carrier.

    All relationships are either linked to presentation loci or retained as
    explicitly unresolved; this is metadata coverage, not proof of meaning
    transfer, subjective resonance, or exact external reconstruction.
    """
    meaning.validate()
    projection.validate()
    if projection.kernel_ref != meaning.kernel_ref:
        raise ValueError("EXPRESSIVE_KERNEL_IDENTITY_MISMATCH")
    known = set(meaning.ordered_relationships)
    carried = {link.relationship_ref for link in projection.ordered_carriers}
    unresolved = set(projection.unresolved_relationships)
    unexpected = sorted((carried | unresolved) - known)
    contradictory = sorted(carried & unresolved)
    unrepresented = [
        ref for ref in meaning.ordered_relationships
        if ref not in carried and ref not in unresolved
    ]
    if unexpected or contradictory:
        phase = PHASE_FAIL
    elif unrepresented or unresolved:
        phase = PHASE_UNRESOLVED
    else:
        phase = PHASE_ACCOUNTED
    return {
        "schema": "HHS_LANE5_EXPRESSIVE_PROJECTION_OBSERVATION_V1",
        "kernel_ref": meaning.kernel_ref,
        "ordered_kernel_relationships": list(meaning.ordered_relationships),
        "kernel_provenance_ref": meaning.provenance_ref,
        "projection_ref": projection.projection_ref,
        "medium": projection.modality,
        "creator_ref": projection.creator_ref,
        "subjective_style_ref": projection.subjective_style_ref,
        "artifact_source_path": projection.artifact.source_path,
        "artifact_git_blob": projection.artifact.git_blob,
        "content_ref": projection.artifact.content_ref,
        "historical_provenance_ref": projection.historical_provenance_ref,
        "ordered_carrier_links": [
            {"relationship_ref": link.relationship_ref,
             "presentation_locus_ref": link.presentation_locus_ref,
             "expressive_interpretation_ref": link.expressive_interpretation_ref}
            for link in projection.ordered_carriers
        ],
        "explicitly_unresolved": list(projection.unresolved_relationships),
        "unrepresented_relationships": unrepresented,
        "unexpected_relationships": unexpected,
        "contradictory_relationships": contradictory,
        "phase": phase,
        "metadata_ledger_complete": not(unrepresented or unexpected or contradictory),
        "artistic_experience_verified": False,
        "mathematical_equivalence_proven": False,
        "independent_formal_witness": False,
        "vm81_mutation_authorized": False,
        "hash72_minted": False,
        "hash216_persisted": False,
        "good_closed_claimed": False,
    }


def observe_resonance(
    meaning: StructuralMeaning,
    projection: ExpressiveProjection,
    report: ObserverExperience | None,
) -> dict[str, object]:
    """Report recognition and the vision gap without imposing agreement.

    The observer's reported interpretation is not replaced by the creator's
    or retroactively read as proof of shared interior experience.
    """
    projection_state = project_relationships(meaning, projection)
    if report is None:
        return {
            "schema": "HHS_LANE5_EXPRESSIVE_OBSERVER_REPORT_V1",
            "projection_ref": projection.projection_ref,
            "phase": PHASE_UNRESOLVED,
            "report_missing": True,
            "observer_reports": [],
            "vision_gap": list(meaning.ordered_relationships),
            "resonance_claimed": False,
            "shared_interior_state_proven": False,
            "observer_authority_preserved": True,
            "vm81_mutation_authorized": False,
        }
    report.validate()
    if report.projection_ref != projection.projection_ref:
        raise ValueError("EXPRESSIVE_OBSERVER_PROJECTION_MISMATCH")
    carried = {link.relationship_ref for link in projection.ordered_carriers}
    reported = set(report.reported_recognitions)
    unresolved = set(report.reported_unresolved)
    novel = set(report.reported_novel)
    conflicts = sorted((reported & unresolved) | (reported & novel) | (unresolved & novel))
    unsupported = sorted(reported - carried)
    gap = [ref for ref in meaning.ordered_relationships if ref not in reported]
    phase = (PHASE_FAIL if conflicts else
             PHASE_UNRESOLVED if unsupported or projection_state["phase"] != PHASE_ACCOUNTED
             else PHASE_ACCOUNTED)
    return {
        "schema": "HHS_LANE5_EXPRESSIVE_OBSERVER_REPORT_V1",
        "projection_ref": projection.projection_ref,
        "phase": phase,
        "report_missing": False,
        "observer_reports": [{
            "report_ref": report.report_ref,
            "observer_ref": report.observer_ref,
            "experience_ref": report.experience_ref,
            "interpretation_scope_ref": report.interpretation_scope_ref,
            "recognized_relationships": list(report.reported_recognitions),
            "explicitly_unresolved": list(report.reported_unresolved),
            "novel_interpretations": list(report.reported_novel),
        }],
        "vision_gap": gap,
        "unsupported_recognitions": unsupported,
        "conflicting_report_categories": conflicts,
        "resonance_claimed": bool(reported & carried) and not conflicts,
        "shared_interior_state_proven": False,
        "observer_authority_preserved": True,
        "vm81_mutation_authorized": False,
    }


def compile_expressive_fabric(
    meaning: StructuralMeaning,
    projections: Sequence[ExpressiveProjection],
    *,
    required_modalities: Sequence[str],
) -> dict[str, object]:
    """Aggregate independently styled projections without homogenization.

    Each medium remains source-owned, even when it references an identical
    kernel. An unavailable projection remains an unresolved coverage state.
    """
    meaning.validate()
    required = tuple(required_modalities)
    if (not required or len(set(required)) != len(required) or
        any(type(m) is not str or m not in EXPRESSIVE_MODALITIES for m in required)):
        raise ValueError("EXPRESSIVE_DECLARED_REQUIRED_MODALITIES_MISSING")
    if len({p.projection_ref for p in projections}) != len(projections):
        raise ValueError("EXPRESSIVE_DUPLICATE_PROJECTION")
    records = [project_relationships(meaning, p) for p in projections]
    represented = {item["projection_ref"] for item in records}
    present_media = {p.modality for p in projections}
    missing_media = [m for m in required if m not in present_media]
    return {
        "schema": "HHS_LANE5_EXPRESSIVE_FABRIC_OBSERVATION_V1",
        "kernel_ref": meaning.kernel_ref,
        "projections": records,
        "source_projection_count": len(projections),
        "distinct_projection_count": len(represented),
        "distinct_mediums": sorted(present_media),
        "required_expressive_modalities": list(required),
        "missing_expressive_modalities": missing_media,
        "phase": (PHASE_FAIL if any(r["phase"] == PHASE_FAIL for r in records)
                  else PHASE_UNRESOLVED if missing_media or any(
                      r["phase"] == PHASE_UNRESOLVED for r in records
                  ) else PHASE_ACCOUNTED),
        "artistic_shared_experience_proven": False,
        "formal_modalities_not_substituted": True,
        "hash216_persisted": False,
        "good_closed_claimed": False,
    }


def bind_expressive_cognitive_structure(
    meaning: StructuralMeaning,
    system: "CognitiveSystem",
    ordered_relationship_state_links: Sequence[tuple[str, str]],
) -> dict[str, object]:
    """Bind expressive relationship refs to supplied cognitive state addresses.

    The source structural signature remains intact; these are candidate
    associative links, not a proved homomorphism, semantic equivalence or new
    Hash216 memory commitment. Existing `deduce_mapping` remains responsible
    for exact commuting-diagram checks.
    """
    from hhs_runtime.pass219.hhs_lane5_cognitive_compilation_v1 import (
        CognitiveSystem, structural_signature,
    )

    meaning.validate()
    if not isinstance(system, CognitiveSystem):
        raise ValueError("EXPRESSIVE_INVALID_COGNITIVE_STRUCTURE")
    system.validate()
    if type(ordered_relationship_state_links) not in (tuple, list):
        raise ValueError("EXPRESSIVE_UNORDERED_STRUCTURAL_LINKS")
    relations = set(meaning.ordered_relationships)
    states = set(system.states)
    included: list[dict[str, str]] = []
    rejected: list[dict[str, object]] = []
    covered: set[str] = set()
    seen: set[tuple[str, str]] = set()
    for pair in ordered_relationship_state_links:
        if (type(pair) not in (tuple, list) or len(pair) != 2 or
            any(type(x) is not str or not x for x in pair)):
            raise ValueError("EXPRESSIVE_INVALID_STRUCTURAL_LINK")
        relation, state = pair
        if relation not in relations or state not in states:
            rejected.append({"relationship_ref": relation, "state_ref": state,
                             "reason": "UNKNOWN_STRUCTURAL_LINK_ENDPOINT"})
            continue
        if (relation, state) in seen:
            rejected.append({"relationship_ref": relation, "state_ref": state,
                             "reason": "DUPLICATE_STRUCTURAL_LINK"})
            continue
        seen.add((relation, state))
        covered.add(relation)
        included.append({"relationship_ref": relation, "state_ref": state})
    unrepresented = [name for name in meaning.ordered_relationships if name not in covered]
    phase = (PHASE_FAIL if rejected else
             PHASE_UNRESOLVED if unrepresented else PHASE_ACCOUNTED)
    return {
        "schema": "HHS_LANE5_EXPRESSIVE_COGNITIVE_LINK_OBSERVATION_V1",
        "kernel_ref": meaning.kernel_ref,
        "cognitive_system_ref": system.identity,
        "cognitive_source_signature": structural_signature(system),
        "ordered_relationship_state_links": included,
        "rejected_relationship_state_links": rejected,
        "unrepresented_relationships": unrepresented,
        "phase": phase,
        "structural_mapping_proven": False,
        "semantic_equivalence_proven": False,
        "observer_recognition_proven": False,
        "vm81_mutation_authorized": False,
        "hash216_persisted": False,
    }


def observe_shared_experience(
    meaning: StructuralMeaning,
    projection: ExpressiveProjection,
    reports: Sequence[ObserverExperience],
    *,
    required_observers: Sequence[str],
) -> dict[str, object]:
    """Retain each observer's interpretation and separately identify overlap.

    Reported common recognition is an intersection of *self-attributed*
    relationships, not proof of identical experience, imposed audience
    consensus, or a permission to rewrite source content.
    """
    required = tuple(required_observers)
    if (not required or len(set(required)) != len(required) or
        any(type(x) is not str or not x.strip() for x in required)):
        raise ValueError("EXPRESSIVE_DECLARED_OBSERVERS_REQUIRED")
    given: dict[str, ObserverExperience] = {}
    invalid_reports: list[str] = []
    for report in reports:
        if not isinstance(report, ObserverExperience):
            raise ValueError("EXPRESSIVE_INVALID_OBSERVER_REPORT")
        report.validate()
        if report.observer_ref in given:
            invalid_reports.append(report.observer_ref)
            continue
        given[report.observer_ref] = report
    missing = [x for x in required if x not in given]
    extra = [x for x in given if x not in required]
    ordered: list[dict[str, object]] = []
    acknowledged: list[set[str]] = []
    for observer_ref in required:
        if observer_ref in given:
            result = observe_resonance(meaning, projection, given[observer_ref])
            ordered.append(result)
            if result["phase"] == PHASE_ACCOUNTED:
                acknowledged.append(set(given[observer_ref].reported_recognitions))
    overlap = (set.intersection(*acknowledged)
               if len(acknowledged) == len(required) else set())
    if invalid_reports or extra or any(r["phase"] == PHASE_FAIL for r in ordered):
        phase = PHASE_FAIL
    elif missing or any(r["phase"] == PHASE_UNRESOLVED for r in ordered):
        phase = PHASE_UNRESOLVED
    else:
        phase = PHASE_ACCOUNTED
    return {
        "schema": "HHS_LANE5_EXPRESSIVE_SHARED_EXPERIENCE_OBSERVATION_V1",
        "kernel_ref": meaning.kernel_ref,
        "projection_ref": projection.projection_ref,
        "required_observers": list(required),
        "ordered_observer_observations": ordered,
        "missing_observers": missing,
        "unregistered_observers": extra,
        "duplicate_observer_refs": invalid_reports,
        "commonly_reported_recognitions": [
            x for x in meaning.ordered_relationships if x in overlap
        ],
        "phase": phase,
        "individual_interpretations_preserved": True,
        "equal_subjective_interior_states_proven": False,
        "audience_consensus_required": False,
        "observer_agency_not_overridden": True,
        "good_closed_claimed": False,
        "vm81_mutation_authorized": False,
        "hash216_persisted": False,
    }
