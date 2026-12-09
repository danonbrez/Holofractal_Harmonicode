"""Pass205 native build/link preflight outside the frozen Python bridge.

Only prepares the existing C/Hash216 native library for the unchanged bridge.
No mutation, VM81 admission, Hash72 commit, or proof authority is introduced.
"""
from __future__ import annotations

import ctypes
import os
import pathlib
import platform
import re
import subprocess
import tempfile

from .hhs_pass205_native_freshness_guard import (
    _library_path, _repo_root, ensure_pass205_native_freshness,
)


def _linked_to_libcrypto(path: pathlib.Path) -> bool:
    """Require a real dynamic dependency, not ambient symbol resolution."""
    system = platform.system().lower()
    if system == "linux":
        command = ["readelf", "-d", str(path)]
        pattern = r"NEEDED.*libcrypto[.]so"
    elif system == "darwin":
        command = ["otool", "-L", str(path)]
        pattern = r"libcrypto.*[.]dylib"
    else:
        # No unverified binary can be admitted as prelinked on this platform.
        return False
    try:
        result = subprocess.run(command, check=False, capture_output=True, text=True)
    except OSError:
        return False
    return result.returncode == 0 and bool(re.search(pattern, result.stdout))


def build_pass205_native_linked_library(
    root: pathlib.Path | None = None, *, force: bool = False
) -> pathlib.Path:
    """Prepare the frozen bridge's native dependency with explicit libcrypto.

    Failed, incomplete, or stale source never selects a prebuilt object. Build
    into a private same-directory temporary, then atomically publish only a
    dynamically linked, dlopen-compatible native artifact.
    """
    root = pathlib.Path(root or _repo_root()).resolve()
    freshness = ensure_pass205_native_freshness(root)
    output = _library_path(root)
    if not freshness["ready_for_loader"]:
        raise RuntimeError("PASS205_NATIVE_BUILD_INPUTS_MISSING:" +
                           ",".join(freshness["missing_inputs"]))

    disable = os.environ.get("HHS_DISABLE_PASS205_C_AUTOBUILD", "").lower() in (
        "1", "true", "yes", "on",
    )
    if output.is_file() and _linked_to_libcrypto(output) and not force:
        return output
    if disable:
        raise FileNotFoundError("PASS205_NATIVE_LINKED_ARTIFACT_REQUIRED:" + str(output))

    system = platform.system().lower()
    source = root / "hhs_runtime/c/hhs_pass205_continuation.c"
    hash_source = root / "hhs_runtime/src/hhs_hash216.c"
    output.parent.mkdir(parents=True, exist_ok=True)
    cc = os.environ.get("CC", "cc")
    flags = [
        cc, "-std=c11", "-O3", "-Wall", "-Wextra", "-Werror", "-pedantic",
        "-I" + str(root / "hhs_runtime/include"),
        "-I" + str(root / "hhs_runtime/c"),
    ]
    if system == "windows":
        flags.append("-shared")
    elif system == "darwin":
        flags.extend(["-fPIC", "-dynamiclib"])
    else:
        flags.extend(["-fPIC", "-shared"])

    fd, temporary = tempfile.mkstemp(
        prefix=".pass205-native-link-", suffix=output.suffix,
        dir=str(output.parent),
    )
    os.close(fd)
    temp_path = pathlib.Path(temporary)
    try:
        command = flags + [
            str(source), str(hash_source), "-o", str(temp_path), "-lcrypto",
        ]
        completed = subprocess.run(
            command, cwd=str(root), capture_output=True, text=True, check=False
        )
        if completed.returncode:
            raise RuntimeError("PASS205_NATIVE_LINK_FAILED:" +
                               completed.stdout + completed.stderr)
        # No partial or underlinked artifact is ever published.
        if not _linked_to_libcrypto(temp_path):
            raise RuntimeError("PASS205_NATIVE_LIBCRYPTO_DEPENDENCY_NOT_BOUND")
        ctypes.CDLL(str(temp_path))
        with temp_path.open("rb") as stream:
            os.fsync(stream.fileno())
        os.replace(temp_path, output)
        return output
    finally:
        temp_path.unlink(missing_ok=True)


__all__ = ["build_pass205_native_linked_library"]
