from __future__ import annotations

from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path

import pytest

from hhs_backend.runtime.hhs_pass219_lane5_repository_hydration_knowledge_graph_1_69 import (
    LANE5_REPOSITORY_KNOWLEDGE_OPERATIONS,
    Lane5RepositoryHydrationKnowledgeDatabase,
    build_repository_hydration_knowledge_graph,
)
from hhs_runtime.pass191.repository_hydration import _hash216
from hhs_runtime.pass220 import ers_antipodal_derivations as ers


def _file(path: str, language: str) -> dict[str, object]:
    body = {
        "path": path, "mode": "100644",
        "git_blob": ("a" if path.endswith(".py") else "b") * 40,
        "size_bytes": 128, "language": language,
        "disposition": "TRACKED", "origin": "REPOSITORY",
    }
    return {**body, "hash216": _hash216("HHS-REPOSITORY-INDEX-FILE-V1", body)}


def _edge(source: str, target: str) -> dict[str, object]:
    body = {"from": source, "to": target, "type": "REPOSITORY_PATH_REFERENCE", "line": 1, "reference": target}
    return {**body, "hash216": _hash216("HHS-REPOSITORY-DEPENDENCY-EDGE-V1", body)}


@pytest.fixture()
def case(tmp_path: Path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "docs").mkdir()
    (tmp_path / "pkg/core.py").write_text(
        "class Widget:\n"
        "    def __init__(self, value): self.value = value\n"
        "    @classmethod\n"
        "    def from_record(cls, record): return cls(record['value'])\n\n"
        "def build_widget(value): return Widget(value)\n\n"
        "def helper(value): return value\n",
        encoding="utf-8",
    )
    (tmp_path / "docs/WIDGET_CONSTRUCTOR.md").write_text("# Widget constructor\n", encoding="utf-8")
    core, formal = _file("pkg/core.py", "python"), _file("docs/WIDGET_CONSTRUCTOR.md", "documentation")
    graph = {
        "schema": "HHS_REPOSITORY_HASH216_FILE_DEPENDENCY_INDEX_V1",
        "source_commit": "c" * 40, "source_tree": "d" * 40,
        "counts": {"tracked_files": 2, "file_dependency_edges": 1},
        "roots": {"graph_root_hash216": _hash216("fixture-graph", {"fixture": True})},
        "files": [core, formal],
        "dependency_edges": [_edge("docs/WIDGET_CONSTRUCTOR.md", "pkg/core.py")],
    }
    lane5 = {
        "schema": "TEST_LANE5",
        "model_root_sha256": "e" * 64,
        "counts": {"canonical_boundaries": 1, "total": 1},
        "native_receipt": {"accepted": True, "candidate_only": True},
        "nodes": [{
            "node_id": "python-registry:widget.build",
            "source_kind": "PYTHON_OPERATION_REGISTRY",
            "authority_class": 0,
            "operation_key": "widget.build",
            "raw_name": "widget.build",
            "normalized_semantic_name": "widget build",
            "path": "pkg/core.py", "line": 6,
            "entry_signature64": 123456789,
        }],
    }
    return tmp_path, graph, lane5


def test_declares_first_class_lane5_operation_registry():
    assert LANE5_REPOSITORY_KNOWLEDGE_OPERATIONS == (
        "lane5.repository_hydration_knowledge.status",
        "lane5.repository_hydration_knowledge.search",
        "lane5.repository_hydration_knowledge.neighbors",
    )


def test_projection_lifts_capabilities_constructors_and_bindings(case):
    root, graph, lane5 = case
    projection = build_repository_hydration_knowledge_graph(root, graph, lane5_snapshot=lane5)
    assert projection["counts"]["capabilities"] == 1
    assert projection["counts"]["constructors"] == 3
    assert projection["counts"]["knowledge_nodes"] == 4
    assert len(projection["roots"]["projection_root_hash216"]) == 216
    assert projection["authority"]["candidate_only"] is True
    assert projection["authority"]["canonical_hash216_authority"] is False
    kinds = {item["constructor_kind"] for item in projection["constructors"]}
    assert {"PYTHON_CLASS","PYTHON_FACTORY_FUNCTION","FORMAL_CONSTRUCTOR_ARTIFACT"} <= kinds
    relations = {item["relation_type"] for item in projection["edges"]}
    assert {"DECLARED_IN_FILE","SEMANTICALLY_ALIGNED_WITH_CAPABILITY"} <= relations
    for item in projection["capabilities"] + projection["constructors"] + projection["edges"]:
        assert len(item["hash216"]) == 216


def test_database_is_restartable_queryable_and_position_indexed(case, tmp_path: Path):
    root, graph, lane5 = case
    projection = build_repository_hydration_knowledge_graph(root, graph, lane5_snapshot=lane5)
    path = tmp_path / "knowledge.sqlite3"
    with Lane5RepositoryHydrationKnowledgeDatabase(path) as db:
        status = db.hydrate(dependency_graph=graph, knowledge_projection=projection)
        assert status["repository_files"] == 2
        assert status["file_dependencies"] == 1
        assert status["capabilities"] == 1
        assert status["constructors"] == 3
        assert status["hash216_positions"] == (projection["counts"]["knowledge_nodes"] + projection["counts"]["knowledge_edges"]) * 216
        assert status["journal_mode"].lower() == "wal"
        assert status["synchronous_full"] is True
        rows = db.search("widget")
        assert {row["node_kind"] for row in rows} == {"CAPABILITY","CONSTRUCTOR"}
        cap = next(row["node_id"] for row in rows if row["node_kind"] == "CAPABILITY")
        assert any(row["relation_type"] == "SEMANTICALLY_ALIGNED_WITH_CAPABILITY" for row in db.neighbors(cap))
    with Lane5RepositoryHydrationKnowledgeDatabase(path) as reopened:
        assert reopened.status()["restart_rehydratable"] is True
        assert reopened.status()["constructors"] == 3


def test_tamper_fails_closed(case, tmp_path: Path):
    root, graph, lane5 = case
    projection = build_repository_hydration_knowledge_graph(root, graph, lane5_snapshot=lane5)
    tampered = deepcopy(projection)
    tampered["constructors"][0]["name"] = "tampered"
    with Lane5RepositoryHydrationKnowledgeDatabase(tmp_path / "bad.sqlite3") as db:
        with pytest.raises(ValueError, match="Hash216 mismatch"):
            db.hydrate(dependency_graph=graph, knowledge_projection=tampered)


def test_ers_reciprocal_and_phase_witnesses():
    witness = ers.build_ers_radial_witness(1, Q(3, 2))
    assert witness["areas_and_planes"] == ((1, 2), (2, 2))
    assert witness["gap_and_peak"] == (0, witness["turns_and_slots"])
    assert ers.build_ers_lo_shu_shell() == (Q(9, 8), Q(1, 8))
    for a in range(1, 15):
        for b in range(1, 15):
            s = Q(a, b)
            alpha, beta = ers.build_ers_joukowsky_channels(s)
            assert alpha**2 - beta**2 == 1
            areas, planes = ers.build_ers_reciprocal_planes(s)
            assert areas == (s, 2/s)
            assert sum(planes) == 4 and planes[0] / planes[1] == s
            assert planes[0] * planes[1] == 8 / (1 + alpha)
            assert ers.build_ers_reciprocal_planes(1/s)[1] == planes[::-1]
            gap, peak = ers.build_ers_stationary_bound(s)
            assert gap == Q(1, 27) - ers.build_ers_antipodal_exponent(s)
            assert gap >= 0 and (gap == 0) == (s == Q(3, 2))
            assert peak == (Q(1, 54), {72: None, 216: 4, 5184: 96})
            assert ers.build_ers_quartic_residue(-s, s) == s**4
            assert ers.build_ers_closure_candidate(-s, s) == (s == 1)
            assert not ers.build_ers_closure_candidate(s, -s)
    assert ers.build_ers_phase_addresses(Q(1, 4)) == (-6, {72: 0, 216: 0, 5184: 0})
    assert ers.build_ers_phase_addresses(5)[1] == dict.fromkeys((72, 216, 5184))
    assert ers.build_ers_quartic_residue(3, -2) == 17
    assert not ers.build_ers_closure_candidate(1, 1)
    for n in range(1, 20):
        for sign in (-1, 1):
            power = n * (2**(4*n - 2) * (4**n - 1) - 1)
            assert ers.build_ers_dyadic_amplitude(n, sign) == (sign, power)


@pytest.mark.parametrize("value", [False, 1.0, "1", 0, -1])
def test_ers_domain(value):
    with pytest.raises((TypeError, ValueError)):
        ers.build_ers_phase_addresses(value)
    with pytest.raises((TypeError, ValueError)):
        ers.build_ers_closure_candidate(value, 0)


def test_ers_derivation_neighbors_and_restart(case):
    root, graph, lane5 = case
    path = "hhs_runtime/pass220/ers_antipodal_derivations.py"
    source = root / path
    source.parent.mkdir(parents=True)
    source.write_bytes(Path(ers.__file__).read_bytes())
    graph["files"].append(_file(path, "python"))
    graph["counts"]["tracked_files"] += 1

    def project():
        return build_repository_hydration_knowledge_graph(root, graph, lane5_snapshot=lane5)

    projection = project()
    assert projection == project()
    ids = {n["name"]: n["node_id"] for n in projection["constructors"]
           if n["source_path"] == path and not n["execution_authority"]}
    assert len(ids) == 10
    links = [e for e in projection["edges"] if e["relation_type"] == "REFERENCES_DERIVATION"]
    assert len(links) == 11
    assert all(e["candidate_only"] and not e["execution_authority"] for e in links)
    db_path = root / "ers.sqlite3"
    with Lane5RepositoryHydrationKnowledgeDatabase(db_path) as db:
        db.hydrate(dependency_graph=graph, knowledge_projection=projection)
    with Lane5RepositoryHydrationKnowledgeDatabase(db_path) as db:
        phase = ids["build_ers_phase_addresses"]
        assert phase in {r["node_id"] for r in db.search("phase_addresses")}
        assert {r["target_node_id"] for r in db.neighbors(phase)
                if r["source_node_id"] == phase and r["target_node_id"]} == {
            ids["build_ers_antipodal_exponent"]
        }
    source.write_text(source.read_text().replace("return turns, slots", "return build_ers_missing()"))
    with pytest.raises(ValueError, match="unresolved ERS dependency"):
        project()
