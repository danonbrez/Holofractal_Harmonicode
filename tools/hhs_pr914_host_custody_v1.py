"""Read-only PR914 worker bindings for independently published custody records.

The host pre-opens two separate protected directories outside the agent's
workspace. Only the respective trusted publishers may replace files there,
using atomic rename. Directory descriptors and repo are host configuration,
never request data. Publishers use record_name(owner, operation_id) and a
JSON envelope with owner, operation_id, revision, expires_at (Unix seconds)
and payload. The review payload is AgentCustody's complete reviewed snapshot.
The live payload is ContinuationReader's current roots, receipts and revocations.
The publishers must advance the shared revision on every change and withdraw
superseded records. Host access controls and clock are trust dependencies.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
import time

from tools.hhs_pr914_continuation_custody_v1 import stage_authenticated_candidate


def record_name(owner, operation_id):
    if not all(isinstance(s, str) and s.strip() for s in (owner, operation_id)):
        raise ValueError("missing custody identity")
    key = json.dumps([owner, operation_id], separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(key.encode("ascii")).hexdigest() + ".json"


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("ambiguous custody record")
        result[key] = value
    return result


def _read(directory, owner, operation_id):
    name = record_name(owner, operation_id)
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(name, flags, dir_fd=directory), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o022:
            raise ValueError("unprotected custody record")
        record = json.load(stream, object_pairs_hook=_unique)
        if not os.path.samestat(info, os.stat(name, dir_fd=directory, follow_symlinks=False)):
            raise ValueError("custody record replaced during read")
    if (not isinstance(record, dict) or record["owner"] != owner
            or record["operation_id"] != operation_id
            or not isinstance(record["revision"], str) or not record["revision"].strip()
            or type(record["expires_at"]) is not int or record["expires_at"] <= time.time()
            or not isinstance(record["payload"], dict)):
        raise ValueError("unbound custody record")
    return record


class HostCustody:
    """Borrow host directory descriptors for the worker lifetime. Cache no records."""

    def __init__(self, *, repo, review_fd, current_fd):
        review, current = os.fstat(review_fd), os.fstat(current_fd)
        if (os.path.samestat(review, current)
                or any(not stat.S_ISDIR(s.st_mode) or s.st_mode & 0o022
                       for s in (review, current))):
            raise ValueError("separate protected custody directories required")
        self.repo = repo
        self.review_fd = review_fd
        self.current_fd = current_fd

    def _pair(self, owner, operation_id):
        review = _read(self.review_fd, owner, operation_id)
        current = _read(self.current_fd, owner, operation_id)
        if (current["revision"] != review["revision"]
                or review["payload"]["revision"] != review["revision"]
                or review["payload"]["operation_id"] != operation_id
                or review["payload"]["staged_source"]["owner"] != owner):
            raise ValueError("custody revision or identity mismatch")
        return review, current

    def read_review(self, owner, operation_id):
        return self._pair(owner, operation_id)[0]["payload"]

    def read_current(self, owner, operation_id):
        _, current = self._pair(owner, operation_id)
        return dict(current["payload"], revision=current["revision"])

    def stage(self, request, *, operation, lineage, upload_id):
        return stage_authenticated_candidate(
            request, repo=self.repo, operation=operation, lineage=lineage,
            upload_id=upload_id, read_review=self.read_review, read_current=self.read_current)
