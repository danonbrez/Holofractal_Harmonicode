"""External Pass205 native link recipe: fail-closed and atomic under frozen bridge."""
from __future__ import annotations

import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest import mock

from hhs_python.runtime import hhs_pass205_native_linked_build_v1 as linker


class Pass205ExternalLinkerTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        output_dir = self.root / "hhs_runtime/builds"
        output_dir.mkdir(parents=True)
        self.output = output_dir / "libhhs_pass205_continuation.so"
        self.source = self.root / "hhs_runtime/c/hhs_pass205_continuation.c"
        self.source.parent.mkdir(parents=True)
        self.source.write_text("fixture", encoding="utf-8")
        self.hash_source = self.root / "hhs_runtime/src/hhs_hash216.c"
        self.hash_source.parent.mkdir(parents=True)
        self.hash_source.write_text("fixture", encoding="utf-8")
        self.ready = {
            "ready_for_loader": True, "missing_inputs": [],
            "reason": "LIBRARY_ABSENT_BUILD_REQUIRED",
        }

    def test_missing_source_never_builds_or_loads(self):
        incomplete = {
            "ready_for_loader": False,
            "missing_inputs": [str(self.source)],
        }
        with mock.patch.object(linker, "ensure_pass205_native_freshness", return_value=incomplete), \
             mock.patch.object(linker.subprocess, "run") as compiler, \
             mock.patch.object(linker.ctypes, "CDLL") as loader:
            with self.assertRaisesRegex(RuntimeError, "PASS205_NATIVE_BUILD_INPUTS_MISSING"):
                linker.build_pass205_native_linked_library(self.root)
            compiler.assert_not_called()
            loader.assert_not_called()

    def test_disabled_autobuild_rejects_unlinked_prebuilt(self):
        self.output.write_bytes(b"previous-unlinked-library")
        with mock.patch.dict(os.environ, {"HHS_DISABLE_PASS205_C_AUTOBUILD": "1"}), \
             mock.patch.object(linker, "ensure_pass205_native_freshness", return_value=self.ready), \
             mock.patch.object(linker, "_linked_to_libcrypto", return_value=False), \
             mock.patch.object(linker.subprocess, "run") as compiler:
            with self.assertRaisesRegex(FileNotFoundError, "PASS205_NATIVE_LINKED_ARTIFACT_REQUIRED"):
                linker.build_pass205_native_linked_library(self.root)
            compiler.assert_not_called()
        self.assertEqual(self.output.read_bytes(), b"previous-unlinked-library")

    def test_failed_link_does_not_replace_existing_native_artifact(self):
        self.output.write_bytes(b"preserved-old-native-object")
        bad = types.SimpleNamespace(returncode=1, stdout="", stderr="linker rejected")
        with mock.patch.dict(os.environ, {"HHS_DISABLE_PASS205_C_AUTOBUILD": "0"}), \
             mock.patch.object(linker, "ensure_pass205_native_freshness", return_value=self.ready), \
             mock.patch.object(linker.subprocess, "run", return_value=bad):
            with self.assertRaisesRegex(RuntimeError, "PASS205_NATIVE_LINK_FAILED"):
                linker.build_pass205_native_linked_library(self.root, force=True)
        self.assertEqual(self.output.read_bytes(), b"preserved-old-native-object")
        self.assertFalse(list(self.output.parent.glob(".pass205-native-link-*")))

    def test_successfully_linked_binary_is_atomically_published(self):
        self.output.write_bytes(b"old-object")
        commands = []
        def compile_test(command, **kwargs):
            commands.append(command)
            staged = Path(command[command.index("-o") + 1])
            staged.write_bytes(b"explicit-crypto-linked-object")
            return types.SimpleNamespace(returncode=0, stdout="", stderr="")
        with mock.patch.dict(os.environ, {"HHS_DISABLE_PASS205_C_AUTOBUILD": "0"}), \
             mock.patch.object(linker, "ensure_pass205_native_freshness", return_value=self.ready), \
             mock.patch.object(linker, "_linked_to_libcrypto", return_value=True), \
             mock.patch.object(linker.ctypes, "CDLL"), \
             mock.patch.object(linker.subprocess, "run", side_effect=compile_test):
            result = linker.build_pass205_native_linked_library(self.root, force=True)
        self.assertEqual(result, self.output)
        self.assertEqual(self.output.read_bytes(), b"explicit-crypto-linked-object")
        self.assertEqual(len(commands), 1)
        self.assertEqual(commands[0][-1], "-lcrypto")
        self.assertFalse(list(self.output.parent.glob(".pass205-native-link-*")))

    @unittest.skipUnless(__import__("platform").system() == "Linux", "Linux ELF linkage")
    def test_linux_dependency_inspection_preserves_sandbox_process_boundary(self):
        import subprocess
        import sys

        # Exercise actual native objects with and without a crypto dependency.
        source = self.root / "fixture.c"
        source.write_text(
            '#include <openssl/evp.h>\n'
            'const EVP_MD *fixture(void) { return EVP_sha256(); }\n',
            encoding="utf-8",
        )
        linked = self.root / "linked.so"
        unlinked = self.root / "unlinked.so"
        cc = os.environ.get("CC", "cc")
        subprocess.run([cc, "-shared", "-fPIC", str(source), "-o", str(linked), "-lcrypto"], check=True)
        subprocess.run([cc, "-shared", "-fPIC", str(source), "-o", str(unlinked)], check=True)
        raw = linked.read_bytes()
        malformed = self.root / "malformed.so"
        malformed.write_bytes(raw[:len(raw) // 2])
        with mock.patch.object(linker.subprocess, "run", side_effect=AssertionError("process forbidden")):
            self.assertTrue(linker._linked_to_libcrypto(linked))
            self.assertFalse(linker._linked_to_libcrypto(unlinked))
            self.assertFalse(linker._linked_to_libcrypto(malformed))
            self.assertFalse(linker._linked_to_libcrypto(self.root / "missing.so"))
        code = """
import sys
from pathlib import Path
from hhs_python.runtime import hhs_pass205_native_linked_build_v1 as link

def deny(event, args):
    if event == "subprocess.Popen":
        raise RuntimeError("process forbidden")

sys.addaudithook(deny)
assert link._linked_to_libcrypto(Path(sys.argv[1]))
assert not link._linked_to_libcrypto(Path(sys.argv[2]))
"""
        subprocess.run(
            [sys.executable, "-c", code, str(linked), str(unlinked)],
            cwd=str(Path(__file__).resolve().parents[1]), check=True,
        )

    def test_frozen_bridge_remains_exact_git_blob(self):
        import subprocess
        repository = Path(__file__).resolve().parents[1]
        blob = subprocess.check_output(
            ["git", "-C", str(repository), "rev-parse",
             "HEAD:hhs_python/runtime/hhs_pass205_continuation_bridge.py"],
            text=True,
        ).strip()
        self.assertEqual(blob, "d91e4a0905d450d28397a2ec02952c36624f69ac")


if __name__ == "__main__":
    unittest.main()
