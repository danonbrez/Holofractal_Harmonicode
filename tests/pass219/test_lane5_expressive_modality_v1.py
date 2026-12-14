"""Art as an independent experiential carrier over preserved structural relationships."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import subprocess

import pytest

from hhs_runtime.pass219.hhs_lane5_expressive_modality_v1 import (
    PHASE_ACCOUNTED, PHASE_FAIL, PHASE_UNRESOLVED,
    StructuralMeaning, SourceArtifact, CarrierLink, ExpressiveProjection,
    ObserverExperience, project_relationships, observe_resonance,
    compile_expressive_fabric, EXPRESSIVE_MODALITIES,
)
from hhs_runtime.pass219.hhs_lane5_atomic_constraint_reference_v1 import (
    REQUIRED_MODALITIES_V1,
)

ROOT = Path(__file__).resolve().parents[2]
SOURCES = (
    ("creative_writing/novels/PANTHEON_OF_THE_PANOPTICON_COMPLETE_MANUSCRIPT.md",
     "e77411f25051aaed04ff135c21441b40e52597da"),
    ("examples/ParticleSimulation.html",
     "dca15250c07863f9a3bdc9966a84db34eb8e5405"),
    ("docs/course/HARMONICODE_Algebra_Course_Expanded_0_189.md",
     "58bf2118a69644813068c99fbe4f0e53a7a96a7e"),
)


def meaning():
    # Explicitly declared relationships, not inferred from subjective assets.
    return StructuralMeaning(
        "kernel-structural-001",
        ("recursion", "agency", "historical-preservation"),
        "corpus-provenance-001",
    )


def expression(modality="NARRATIVE", index=0, unresolved=()):
    source, blob = SOURCES[index]
    return ExpressiveProjection(
        projection_ref="expressive-" + modality,
        kernel_ref=meaning().kernel_ref,
        modality=modality,
        creator_ref="creator-self-report-or-rights-holder",
        subjective_style_ref="individual-style-001",
        artifact=SourceArtifact(source, blob, "original-byte-preserving-content-ref"),
        ordered_carriers=(
            CarrierLink("recursion", "declared-carrier-locus-1", "style-reading-1"),
            CarrierLink("agency", "declared-carrier-locus-2", "style-reading-2"),
            CarrierLink("historical-preservation", "declared-carrier-locus-3", "style-reading-3"),
        ),
        unresolved_relationships=tuple(unresolved),
        historical_provenance_ref="historical-presentation-version-001",
    )


def observer(recognitions=("recursion",)):
    return ObserverExperience(
        "report-source-ref", "observer-self-attributed",
        "expressive-NARRATIVE", tuple(recognitions),
        ("agency",) if "agency" not in recognitions else (),
        ("novel-subjective-interpretation",), "independent-experience-ref",
        "observer-interpretation-scope-ref",
    )


def test_existing_artistic_and_formal_assets_retain_exact_git_source_blobs():
    for path, expected in SOURCES:
        observed = subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD:" + path],
            text=True,
        ).strip()
        assert observed == expected
        SourceArtifact(path, expected, "content-byte-ref").validate()


def test_artistic_projection_preserves_creator_style_medium_and_source():
    original = expression()
    result = project_relationships(meaning(), original)
    assert result["phase"] == PHASE_ACCOUNTED
    assert result["metadata_ledger_complete"] is True
    assert result["ordered_kernel_relationships"] == list(meaning().ordered_relationships)
    assert result["subjective_style_ref"] == original.subjective_style_ref
    assert result["artifact_git_blob"] == SOURCES[0][1]
    assert result["creator_ref"] == original.creator_ref
    assert result["historical_provenance_ref"] == original.historical_provenance_ref
    assert result["mathematical_equivalence_proven"] is False
    assert result["artistic_experience_verified"] is False
    assert result["hash216_persisted"] is False
    assert result["vm81_mutation_authorized"] is False


def test_missing_and_unresolved_meaning_is_never_erased():
    full = expression()
    no_history = replace(full, ordered_carriers=full.ordered_carriers[:2])
    result = project_relationships(meaning(), no_history)
    assert result["phase"] == PHASE_UNRESOLVED
    assert result["metadata_ledger_complete"] is False
    assert result["unrepresented_relationships"] == ["historical-preservation"]
    unresolved = replace(no_history, unresolved_relationships=("historical-preservation",))
    held = project_relationships(meaning(), unresolved)
    assert held["phase"] == PHASE_UNRESOLVED
    assert held["metadata_ledger_complete"] is True
    assert held["explicitly_unresolved"] == ["historical-preservation"]


def test_unexpected_or_contradictory_carrier_does_not_receive_closure():
    base = expression()
    contradictory = replace(base, unresolved_relationships=("agency",))
    result = project_relationships(meaning(), contradictory)
    assert result["phase"] == PHASE_FAIL
    assert result["contradictory_relationships"] == ["agency"]
    foreign = replace(base, ordered_carriers=base.ordered_carriers +
                      (CarrierLink("undeclared-meaning", "carrier-4", "context-4"),))
    result = project_relationships(meaning(), foreign)
    assert result["phase"] == PHASE_FAIL
    assert result["unexpected_relationships"] == ["undeclared-meaning"]


def test_no_observer_testimony_is_not_inferred_as_shared_experience():
    result = observe_resonance(meaning(), expression(), None)
    assert result["phase"] == PHASE_UNRESOLVED
    assert result["report_missing"] is True
    assert result["vision_gap"] == list(meaning().ordered_relationships)
    assert result["resonance_claimed"] is False
    assert result["shared_interior_state_proven"] is False


def test_observer_recognition_keeps_independent_vision_gap_and_novelty():
    record = observer(("recursion",))
    result = observe_resonance(meaning(), expression(), record)
    assert result["phase"] == PHASE_ACCOUNTED
    assert result["resonance_claimed"] is True
    assert result["vision_gap"] == ["agency", "historical-preservation"]
    assert result["observer_reports"][0]["novel_interpretations"] == [
        "novel-subjective-interpretation"]
    assert result["observer_reports"][0]["observer_ref"] == record.observer_ref
    assert result["observer_authority_preserved"] is True
    assert result["shared_interior_state_proven"] is False


def test_observer_disagreement_does_not_override_creator_or_other_observers():
    art = expression()
    first = observe_resonance(meaning(), art, observer(("recursion",)))
    other = replace(observer(()),
                    report_ref="second-report", observer_ref="second-observer",
                    experience_ref="second-experience",
                    reported_unresolved=("recursion", "agency"))
    second = observe_resonance(meaning(), art, other)
    assert first["observer_reports"][0]["recognized_relationships"] == ["recursion"]
    assert second["observer_reports"][0]["recognized_relationships"] == []
    assert second["resonance_claimed"] is False
    assert first["observer_authority_preserved"]
    assert second["observer_authority_preserved"]
    assert project_relationships(meaning(), art)["phase"] == PHASE_ACCOUNTED


def test_conflicting_or_unsupported_recognition_is_preserved():
    invalid = replace(observer(), reported_unresolved=("recursion",))
    result = observe_resonance(meaning(), expression(), invalid)
    assert result["phase"] == PHASE_FAIL
    assert result["conflicting_report_categories"] == ["recursion"]
    unsupported = replace(observer(), reported_recognitions=("unrepresented",),
                          reported_unresolved=())
    result = observe_resonance(meaning(), expression(), unsupported)
    assert result["phase"] == PHASE_UNRESOLVED
    assert result["unsupported_recognitions"] == ["unrepresented"]
    assert result["resonance_claimed"] is False


def test_multiple_media_remain_distinct_and_do_not_form_new_formal_proof():
    literature = expression()
    visual = replace(expression("VISUAL_SIMULATION", 1),
                     creator_ref="same-creator-independent-medium",
                     subjective_style_ref="visual-dynamics-style")
    observed = compile_expressive_fabric(meaning(), (literature, visual))
    assert observed["phase"] == PHASE_ACCOUNTED
    assert observed["distinct_mediums"] == ["NARRATIVE", "VISUAL_SIMULATION"]
    assert observed["source_projection_count"] == 2
    assert observed["projections"][0]["artifact_git_blob"] == SOURCES[0][1]
    assert observed["projections"][1]["artifact_git_blob"] == SOURCES[1][1]
    assert observed["formal_modalities_not_substituted"] is True
    assert observed["artistic_shared_experience_proven"] is False
    assert observed["hash216_persisted"] is False
    assert "NARRATIVE" in REQUIRED_MODALITIES_V1
    assert "MUSIC" in EXPRESSIVE_MODALITIES


def test_invalid_source_kernel_style_and_observer_scope_fail_closed():
    art = expression()
    with pytest.raises(ValueError, match="KERNEL_IDENTITY_MISMATCH"):
        project_relationships(replace(meaning(), kernel_ref="other-kernel"), art)
    with pytest.raises(ValueError, match="INVALID_SOURCE_ANCHOR"):
        project_relationships(meaning(), replace(art, artifact=SourceArtifact(
            "../escaped", "wrong-blob", "bad-reference")))
    with pytest.raises(ValueError, match="PROJECTION_PROVENANCE_REQUIRED"):
        project_relationships(meaning(), replace(art, subjective_style_ref=""))
    with pytest.raises(ValueError, match="OBSERVER_PROJECTION_MISMATCH"):
        observe_resonance(meaning(), art,
                          replace(observer(), projection_ref="unknown-projection"))
    with pytest.raises(ValueError, match="DUPLICATE_PROJECTION"):
        compile_expressive_fabric(meaning(), (art, art))


def test_unavailable_expressive_artifact_is_explicitly_unresolved():
    assert compile_expressive_fabric(meaning(), ())["phase"] == PHASE_UNRESOLVED
