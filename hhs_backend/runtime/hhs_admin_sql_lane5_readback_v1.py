"""Read an exact core-file projection from the inherited Lane 5 1.69 index.

The database belongs to the repository indexer. This reader has no write
connection, accepts no database location over HTTP, and cannot supply a
current environmental parent or an execution capability.
"""
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3

from hhs_backend.runtime.hhs_pass214_repository_census_v1 import _git, _origin, Pass214CensusError
from hhs_backend.runtime.hhs_pass219_lane5_repository_hydration_knowledge_graph_1_69 import DB_SCHEMA
from hhs_runtime.pass191.repository_hydration import _hash216


def _read_file(root, db_path, path, size):
    receipt = json.loads((root / "artifacts/repository_index/LANE5_HASH216_HYDRATION_DATABASE_RECEIPT.json")
                         .read_text(encoding="utf-8"))
    status = receipt["database_status"]
    commit, tree = _git(root, "rev-parse", "HEAD", "HEAD^{tree}").decode().split()
    if receipt["source_commit"] != commit:
        return {"state": "HISTORICAL"}
    if (receipt["schema"] != "HHS_PASS_219_LANE5_REPOSITORY_HYDRATION_DATABASE_RECEIPT_1_69"
            or status["schema"] != DB_SCHEMA or status["candidate_only"] is not True
            or receipt["database_binary_is_source_authority"] is not False
            or any(status[k] is not False for k in (
                "execution_authority", "canonical_vm81_mutation_authority", "canonical_hash72_authority",
                "canonical_hash216_authority", "canonical_persistence_authority",
            ))):
        raise ValueError("REPOSITORY_RECEIPT_AUTHORITY_DRIFT")

    with closing(sqlite3.connect(db_path.resolve(strict=True).as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        metadata = dict(db.execute("SELECT key,value FROM hydration_metadata"))
        if (metadata["schema"] != DB_SCHEMA or metadata["source_commit"] != commit
                or metadata["source_tree"] != tree or metadata["candidate_only"] != "true"
                or metadata["canonical_mutation_authority"] != "false"
                or metadata["execution_authority"] != "false"):
            raise ValueError("REPOSITORY_INDEX_DRIFT")
        for key in ("source_dependency_graph_root_hash216", "projection_root_hash216"):
            if len(receipt[key]) != 216 or metadata[key] != receipt[key]:
                raise ValueError("REPOSITORY_ROOT_DRIFT")
        row = db.execute(
            "SELECT git_blob,file_hash216,language,disposition FROM repository_files WHERE path=?", (path,)
        ).fetchone()
        if row is None:
            return {"state": "UNINDEXED"}

    # Replay the exact workflow file record, including its Git tree entry.
    mode, kind, blob, length, name = _git(root, "ls-tree", "-l", commit, "--", path).decode().split(None, 4)
    if (name.rstrip("\n") != path or kind != "blob" or int(length) != size or blob != row[0]
            or _git(root, "hash-object", "--no-filters", "--", path).decode().strip() != blob):
        raise ValueError("REPOSITORY_FILE_DRIFT")
    body = {"path": path, "mode": mode, "git_blob": blob, "size_bytes": size,
            "language": row[2], "disposition": row[3], "origin": _origin(path)}
    if row[1] != _hash216("HHS-REPOSITORY-INDEX-FILE-V1", body):
        raise ValueError("REPOSITORY_FILE_HASH216_DRIFT")
    return {"state": "MATCHED", "source_commit": commit, "git_blob": blob,
            "file_hash216": row[1], "candidate_only": True, "execution_authority": False}


def read_replayed_core_file(root: Path, core: dict) -> dict:
    """Keep source replay available when this independent projection is absent or stale."""
    if core["matched_pillar"] is None:
        return {"state": "UNMATCHED"}
    database = os.environ.get("HHS_LANE5_REPOSITORY_HYDRATION_DB")
    if not database:
        return {"state": "UNCONFIGURED"}
    try:
        return _read_file(root, Path(database), core["matched_repo_path"], core["source_bytes"])
    except (KeyError, TypeError, ValueError, OSError, sqlite3.Error, Pass214CensusError):
        return {"state": "UNVERIFIED"}
