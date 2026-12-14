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
    compile_expressive_fabric, bind_expressive_cognitive_structure,
    observe_shared_experience,
    EXPRESSIVE_MODALITIES,
)
from hhs_runtime.pass219.hhs_lane5_cognitive_compilation_v1 import CognitiveSystem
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


def test_complete_source_bytes_are_reconstructable_from_exact_git_blobs():
    # HEAD blob identity alone is not substituted for retrieved content.
    # Verify that the repository can actually supply the complete source bytes.
    minimum_bytes = (200_000, 1_000_000, 600_000)
    for (path, blob), minimum in zip(SOURCES, minimum_bytes):
        full = subprocess.check_output(
            ["git", "-C", str(ROOT), "show", "HEAD:" + path]
        )
        assert len(full) > minimum
        hashed = subprocess.run(
            ["git", "-C", str(ROOT), "hash-object", "--stdin"],
            input=full, check=True, capture_output=True,
        ).stdout.decode("ascii").strip()
        assert hashed == blob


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
    observed = compile_expressive_fabric(meaning(), (literature, visual),
                                        required_modalities=("NARRATIVE", "VISUAL_SIMULATION"))
    assert observed["phase"] == PHASE_ACCOUNTED
    assert observed["distinct_mediums"] == ["NARRATIVE", "VISUAL_SIMULATION"]
    assert observed["missing_expressive_modalities"] == []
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
        compile_expressive_fabric(meaning(), (art, art), required_modalities=("NARRATIVE",))


def test_unavailable_expressive_artifact_is_explicitly_unresolved():
    assert compile_expressive_fabric(meaning(), (), required_modalities=("NARRATIVE",))["phase"] == PHASE_UNRESOLVED


def test_bidirectional_cognitive_associations_do_not_impersonate_isomorphism():
    system = CognitiveSystem(
        "candidate-finite-structure", ("a", "b"), ("b", "a"),
        ((), ()), ((), ()), ("a",), "original-cognitive-history",
    )
    pairs = (("recursion", "a"), ("agency", "b"),
             ("historical-preservation", "a"))
    result = bind_expressive_cognitive_structure(meaning(), system, pairs)
    assert result["phase"] == PHASE_ACCOUNTED
    assert result["ordered_relationship_state_links"] == [
        {"relationship_ref": pair[0], "state_ref": pair[1]} for pair in pairs
    ]
    assert result["cognitive_source_signature"]["historical_provenance"] == (
        "original-cognitive-history")
    assert result["structural_mapping_proven"] is False
    assert result["semantic_equivalence_proven"] is False
    assert result["hash216_persisted"] is False
    assert result["vm81_mutation_authorized"] is False

    missing = bind_expressive_cognitive_structure(meaning(), system, pairs[:2])
    assert missing["phase"] == PHASE_UNRESOLVED
    assert missing["unrepresented_relationships"] == ["historical-preservation"]
    wrong = bind_expressive_cognitive_structure(
        meaning(), system, pairs + (("invented-inference", "a"),)
    )
    assert wrong["phase"] == PHASE_FAIL
    assert wrong["rejected_relationship_state_links"][0]["reason"] == (
        "UNKNOWN_STRUCTURAL_LINK_ENDPOINT"
    )


def test_style_changes_do_not_rewrite_structural_kernel_or_observer_report():
    original = expression()
    alternate = replace(original, projection_ref="expressive-NARRATIVE-v2",
                        subjective_style_ref="new-artist-style",
                        historical_provenance_ref="revised-art-history")
    first = project_relationships(meaning(), original)
    second = project_relationships(meaning(), alternate)
    assert first["ordered_kernel_relationships"] == second["ordered_kernel_relationships"]
    assert first["subjective_style_ref"] != second["subjective_style_ref"]
    assert first["historical_provenance_ref"] != second["historical_provenance_ref"]
    assert first["artifact_git_blob"] == second["artifact_git_blob"]
    report = observer()
    with pytest.raises(ValueError, match="OBSERVER_PROJECTION_MISMATCH"):
        observe_resonance(meaning(), alternate, report)
    assert observe_resonance(meaning(), original, report)["report_missing"] is False


def test_required_expressive_art_is_not_fabricated_from_another_medium():
    narrative = expression()
    pending = compile_expressive_fabric(
        meaning(), (narrative,), required_modalities=("NARRATIVE", "MUSIC", "VISUAL_SIMULATION")
    )
    assert pending["phase"] == PHASE_UNRESOLVED
    assert pending["missing_expressive_modalities"] == ["MUSIC", "VISUAL_SIMULATION"]
    assert pending["source_projection_count"] == 1
    assert pending["projections"][0]["artifact_git_blob"] == SOURCES[0][1]
    assert pending["formal_modalities_not_substituted"] is True
    with pytest.raises(ValueError, match="DECLARED_REQUIRED_MODALITIES_MISSING"):
        compile_expressive_fabric(meaning(), (narrative,), required_modalities=())
    with pytest.raises(ValueError, match="DECLARED_REQUIRED_MODALITIES_MISSING"):
        compile_expressive_fabric(meaning(), (narrative,),
                                 required_modalities=("NARRATIVE", "NARRATIVE"))


def test_shared_experience_uses_reports_not_forced_identical_states():
    a = replace(observer(("recursion", "agency")),
                observer_ref="observer-one", report_ref="one",
                experience_ref="observer-one-experience")
    b = replace(observer(("recursion",)),
                observer_ref="observer-two", report_ref="two",
                experience_ref="observer-two-experience")
    result = observe_shared_experience(
        meaning(), expression(), (a, b),
        required_observers=("observer-one", "observer-two"),
    )
    assert result["phase"] == PHASE_ACCOUNTED
    assert result["commonly_reported_recognitions"] == ["recursion"]
    assert [entry["observer_reports"][0]["observer_ref"] for entry in
            result["ordered_observer_observations"]] == ["observer-one", "observer-two"]
    assert result["ordered_observer_observations"][0]["vision_gap"] == [
        "historical-preservation"
    ]
    assert result["ordered_observer_observations"][1]["vision_gap"] == [
        "agency", "historical-preservation"
    ]
    assert result["equal_subjective_interior_states_proven"] is False
    assert result["audience_consensus_required"] is False
    assert result["observer_agency_not_overridden"] is True


def test_missing_disagreeing_and_duplicate_observer_reports_remain_visible():
    a = replace(observer(("recursion",)),
                observer_ref="observer-one", report_ref="one")
    waiting = observe_shared_experience(
        meaning(), expression(), (a,),
        required_observers=("observer-one", "observer-two"),
    )
    assert waiting["phase"] == PHASE_UNRESOLVED
    assert waiting["missing_observers"] == ["observer-two"]
    assert waiting["commonly_reported_recognitions"] == []
    duplicate = observe_shared_experience(
        meaning(), expression(), (a, a),
        required_observers=("observer-one",),
    )
    assert duplicate["phase"] == PHASE_FAIL
    assert duplicate["duplicate_observer_refs"] == ["observer-one"]
    extra = observe_shared_experience(
        meaning(), expression(), (a,),
        required_observers=("different-observer",),
    )
    assert extra["phase"] == PHASE_FAIL
    assert extra["unregistered_observers"] == ["observer-one"]
    with pytest.raises(ValueError, match="DECLARED_OBSERVERS_REQUIRED"):
        observe_shared_experience(meaning(), expression(), (a,),
                                  required_observers=())


def test_untyped_kernel_or_git_anchor_does_not_coerce_to_valid_expression():
    with pytest.raises(ValueError, match="KERNEL_PROVENANCE_REQUIRED"):
        project_relationships(
            replace(meaning(), kernel_ref=17), expression()
        )
    with pytest.raises(ValueError, match="INVALID_SOURCE_ANCHOR"):
        project_relationships(
            meaning(), replace(expression(),
                               artifact=SourceArtifact("art/source", None, "content"))
        )
