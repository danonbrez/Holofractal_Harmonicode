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
        if not self.kernel_ref or not self.provenance_ref:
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
            not _GIT_BLOB.fullmatch(self.git_blob) or
            type(self.content_ref) is not str or not self.content_ref):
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
) -> dict[str, object]:
    """Aggregate independently styled projections without homogenization.

    Each medium remains source-owned, even when it references an identical
    kernel. An unavailable projection remains an unresolved coverage state.
    """
    meaning.validate()
    if len({p.projection_ref for p in projections}) != len(projections):
        raise ValueError("EXPRESSIVE_DUPLICATE_PROJECTION")
    records = [project_relationships(meaning, p) for p in projections]
    represented = {item["projection_ref"] for item in records}
    return {
        "schema": "HHS_LANE5_EXPRESSIVE_FABRIC_OBSERVATION_V1",
        "kernel_ref": meaning.kernel_ref,
        "projections": records,
        "source_projection_count": len(projections),
        "distinct_projection_count": len(represented),
        "distinct_mediums": sorted({p.modality for p in projections}),
        "phase": (PHASE_FAIL if any(r["phase"] == PHASE_FAIL for r in records)
                  else PHASE_UNRESOLVED if not records or any(
                      r["phase"] == PHASE_UNRESOLVED for r in records
                  ) else PHASE_ACCOUNTED),
        "artistic_shared_experience_proven": False,
        "formal_modalities_not_substituted": True,
        "hash216_persisted": False,
        "good_closed_claimed": False,
    }
