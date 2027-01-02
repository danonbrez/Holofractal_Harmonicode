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
import struct
import subprocess
import tempfile

from .hhs_pass205_native_freshness_guard import (
    _library_path, _repo_root, ensure_pass205_native_freshness,
)


def _linux_elf_needs_libcrypto(path: pathlib.Path) -> bool:
    """Read DT_NEEDED from the ELF load image without executing a tool."""
    try:
        data = path.read_bytes()
        if len(data) < 16 or data[:4] != b"\x7fELF" or data[6] != 1:
            return False
        endian = {1: "<", 2: ">"}.get(data[5])
        elf_class = data[4]
        if endian is None or elf_class not in (1, 2):
            return False
        is64 = elf_class == 2
        header = struct.unpack_from(endian + ("HHIQQQIHHHHHH" if is64 else "HHIIIIIHHHHHH"), data, 16)
        if header[0] != 3 or header[2] != 1:  # ET_DYN, EV_CURRENT
            return False
        phoff, phentsize, phnum = header[4], header[8], header[9]
        phfmt = endian + ("IIQQQQQQ" if is64 else "IIIIIIII")
        if not (0 < phnum < 65535) or phentsize != struct.calcsize(phfmt) or phoff + phentsize * phnum > len(data):
            return False
        loads, dynamic = [], []
        for index in range(phnum):
            fields = struct.unpack_from(phfmt, data, phoff + index * phentsize)
            if is64:
                kind, _, offset, vaddr, _, size, _, _ = fields
            else:
                kind, offset, vaddr, _, size, _, _, _ = fields
            if kind in (1, 2) and offset + size > len(data):
                return False
            if kind == 1:  # PT_LOAD
                loads.append((offset, vaddr, size))
            elif kind == 2:  # PT_DYNAMIC
                dynamic.append((offset, size))
        if len(dynamic) != 1:
            return False
        offset, size = dynamic[0]
        dynfmt = endian + ("qQ" if is64 else "iI")
        step = struct.calcsize(dynfmt)
        if size % step:
            return False
        needed, strtabs, strsizes = [], [], []
        for pos in range(offset, offset + size, step):
            tag, value = struct.unpack_from(dynfmt, data, pos)
            if tag == 0:  # DT_NULL
                break
            if tag == 1:
                needed.append(value)
            elif tag == 5:
                strtabs.append(value)
            elif tag == 10:
                strsizes.append(value)
        else:
            return False
        if len(strtabs) != 1 or len(strsizes) != 1 or not strsizes[0]:
            return False
        addr, length = strtabs[0], strsizes[0]
        locations = {base + addr - start for base, start, extent in loads
                     if start <= addr and addr + length <= start + extent}
        if len(locations) != 1:
            return False
        start = locations.pop()
        strings = data[start:start + length]
        names = []
        for index in needed:
            if index >= len(strings):
                return False
            end = strings.find(b"\0", index)
            if end < 0:
                return False
            names.append(strings[index:end])
        return any(name == b"libcrypto.so" or name.startswith(b"libcrypto.so.") for name in names)
    except (OSError, struct.error, ValueError, OverflowError):
        return False


def _linked_to_libcrypto(path: pathlib.Path) -> bool:
    """Require a real dynamic dependency, not ambient symbol resolution."""
    system = platform.system().lower()
    if system == "linux":
        # The frozen Pass204 sandbox prohibits subprocess creation. Inspect the
        # identical dynamic dependency directly, without changing that boundary.
        return _linux_elf_needs_libcrypto(path)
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
