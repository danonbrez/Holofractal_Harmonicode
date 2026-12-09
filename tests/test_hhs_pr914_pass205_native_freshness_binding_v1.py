"""P205-R1/R7 guard coverage without invoking the native build or services."""
from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest

from hhs_python.runtime.hhs_pass205_native_freshness_guard import (
    _build_inputs, ensure_pass205_native_freshness,
)

ROOT = Path(__file__).resolve().parents[1]


class NativeFreshnessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.output = self.root / "hhs_runtime/builds/libhhs_pass205_continuation.so"
        self.inputs = _build_inputs(self.root)
        for path in (*self.inputs, self.output):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"fixture")
        self.time = 1_700_000_000_000_000_000
        for path in self.inputs:
            os.utime(path, ns=(self.time, self.time))
        os.utime(self.output, ns=(self.time + 100, self.time + 100))

    def test_complete_header_source_and_bridge_recipe_inputs(self):
        names = {p.relative_to(self.root).as_posix() for p in self.inputs}
        self.assertEqual(names, {
            "hhs_runtime/c/hhs_pass205_continuation.c",
            "hhs_runtime/c/hhs_pass205_continuation.h",
            "hhs_runtime/src/hhs_hash216.c",
            "hhs_runtime/include/hhs_hash216.h",
            "hhs_runtime/include/hhs_hash216_bytes.h",
            "hhs_python/runtime/hhs_pass205_continuation_bridge.py",
            "hhs_python/runtime/hhs_pass205_native_linked_build_v1.py",
            "hhs_python/runtime/__init__.py",
        })

    def test_recipe_change_invalidates_prebuilt(self):
        bridge = self.root / "hhs_python/runtime/hhs_pass205_continuation_bridge.py"
        os.utime(bridge, ns=(self.time + 200, self.time + 200))
        receipt = ensure_pass205_native_freshness(self.root)
        self.assertTrue(receipt["stale"])
        self.assertTrue(receipt["removed"])
        self.assertFalse(self.output.exists())
        self.assertTrue(receipt["ready_for_loader"])

    def test_hash216_bytes_header_change_invalidates_native_link(self):
        header = self.root / "hhs_runtime/include/hhs_hash216_bytes.h"
        os.utime(header, ns=(self.time + 200, self.time + 200))
        receipt = ensure_pass205_native_freshness(self.root)
        self.assertTrue(receipt["removed"])
        self.assertFalse(self.output.exists())

    def test_missing_header_rejects_prebuilt(self):
        (self.root / "hhs_runtime/include/hhs_hash216.h").unlink()
        receipt = ensure_pass205_native_freshness(self.root)
        self.assertEqual(receipt["reason"], "PREBUILT_LIBRARY_REJECTED_BUILD_INPUTS_MISSING")
        self.assertFalse(receipt["ready_for_loader"])
        self.assertFalse(self.output.exists())

    def test_fresh_artifact_not_removed(self):
        receipt = ensure_pass205_native_freshness(self.root)
        self.assertEqual(receipt["reason"], "LIBRARY_FRESH")
        self.assertTrue(self.output.exists())

    def test_package_prepares_explicit_libcrypto_before_frozen_bridge(self):
        frozen = (ROOT / "hhs_python/runtime/hhs_pass205_continuation_bridge.py").read_text()
        linked = (ROOT / "hhs_python/runtime/hhs_pass205_native_linked_build_v1.py").read_text()
        package = (ROOT / "hhs_python/runtime/__init__.py").read_text()
        self.assertNotIn("ensure_pass205_native_freshness(_repo_root())", frozen)
        self.assertNotIn('"-lcrypto"', frozen)
        self.assertIn("build_pass205_native_linked_library()", package)
        self.assertIn("ensure_pass205_native_freshness(root)", linked)
        self.assertIn('"-lcrypto"', linked)


if __name__ == "__main__":
    unittest.main()
