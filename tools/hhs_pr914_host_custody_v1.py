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


def _version(info):
    # Ignore access time, which our own reads may update.
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_mode, info.st_uid, info.st_gid)


def _directory_id(fd):
    info = os.fstat(fd)
    if not stat.S_ISDIR(info.st_mode) or info.st_mode & 0o022:
        raise ValueError("unprotected custody directory")
    return info.st_dev, info.st_ino


def _read(directory, owner, operation_id):
    name = record_name(owner, operation_id)
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(name, flags, dir_fd=directory), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o022:
            raise ValueError("unprotected custody record")
        record = json.load(stream, object_pairs_hook=_unique)
        if _version(info) != _version(os.fstat(stream.fileno())):
            raise ValueError("custody record replaced during read")
    if (not isinstance(record, dict) or record["owner"] != owner
            or record["operation_id"] != operation_id
            or not isinstance(record["revision"], str) or not record["revision"].strip()
            or type(record["expires_at"]) is not int or record["expires_at"] <= time.time()
            or not isinstance(record["payload"], dict)):
        raise ValueError("unbound custody record")
    return record, _version(info)


class HostCustody:
    """Borrow host directory descriptors for the worker lifetime. Cache no records."""

    def __init__(self, *, repo, review_fd, current_fd):
        self._directories = (_directory_id(review_fd), _directory_id(current_fd))
        if self._directories[0] == self._directories[1]:
            raise ValueError("separate protected custody directories required")
        self.repo = repo
        self.review_fd = review_fd
        self.current_fd = current_fd

    def _pair(self, owner, operation_id, *, fence=None):
        directories = (self.review_fd, self.current_fd)
        if tuple(map(_directory_id, directories)) != self._directories:
            raise ValueError("custody directory changed")
        review, first = _read(self.review_fd, owner, operation_id)
        current, second = _read(self.current_fd, owner, operation_id)
        name = record_name(owner, operation_id)
        versions = (first, second)
        for fd, expected in zip(directories, versions):
            if _version(os.stat(name, dir_fd=fd, follow_symlinks=False)) != expected:
                raise ValueError("custody pair replaced during read")
        if (tuple(map(_directory_id, directories)) != self._directories
                or min(review["expires_at"], current["expires_at"]) <= time.time()):
            raise ValueError("custody pair no longer valid")
        if fence is not None and fence.setdefault("versions", versions) != versions:
            raise ValueError("custody pair replaced during request")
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
        # Pin publications for this invocation only. Concurrent requests and
        # later retries must each observe their own live pair.
        fence = {}

        def review(owner, identity):
            return self._pair(owner, identity, fence=fence)[0]["payload"]

        def current(owner, identity):
            record = self._pair(owner, identity, fence=fence)[1]
            return dict(record["payload"], revision=record["revision"])

        return stage_authenticated_candidate(
            request, repo=self.repo, operation=operation, lineage=lineage,
            upload_id=upload_id, read_review=review, read_current=current)
