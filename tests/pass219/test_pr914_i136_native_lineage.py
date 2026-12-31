"""Local Git controls for the I136 aggregate succession check."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from hhs_runtime import hhs_pass219_cumulative_pass_membrane_i136_pass190 as membrane


class NativeLineage(unittest.TestCase):
    def test_each_generation_and_dirty_checkout(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)

            def git(*args):
                return subprocess.check_output(
                    ["git", "-c", "user.name=fixture", "-c", "user.email=test@example.invalid",
                     *args], cwd=root, text=True).strip()

            def snapshot(paths, value):
                for path in paths:
                    (root / path).parent.mkdir(parents=True, exist_ok=True)
                    (root / path).write_text(value)
                git("add", ".")
                git("commit", "-qm", value)
                return git("rev-parse", "HEAD"), {
                    path: git("hash-object", str(path)) for path in paths}

            git("init", "-q")
            base, original = snapshot(membrane.NATIVE_BLOBS, "original")
            successor, live = snapshot(membrane.ABI_SUCCESSOR_BLOBS, "successor")
            with patch.multiple(membrane, ROOT=root, I136_AGGREGATE_COMMIT=base,
                                ABI_SUCCESSOR_COMMIT=successor,
                                NATIVE_BLOBS=original, ABI_SUCCESSOR_BLOBS=live):
                membrane._verify_native_lineage()
                for path in original:
                    with self.subTest(path=path):
                        with patch.dict(original, {path: "0" * 40}), self.assertRaisesRegex(
                                RuntimeError, "HISTORICAL_NATIVE_DRIFT"):
                            membrane._verify_native_lineage()
                        if path in live:
                            with patch.dict(live, {path: original[path]}), self.assertRaisesRegex(
                                    RuntimeError, "ABI_SUCCESSOR_DRIFT"):
                                membrane._verify_native_lineage()
                        (root / path).write_text("dirty")
                        with self.assertRaisesRegex(RuntimeError, "NATIVE_MEMBRANE_DRIFT"):
                            membrane._verify_native_lineage()
                        git("checkout", "--", str(path))
                snapshot([membrane.EXACT_SOURCE_PATH], "unreviewed")
                git("checkout", successor, "--", str(membrane.EXACT_SOURCE_PATH))
                with self.assertRaisesRegex(RuntimeError, "NATIVE_MEMBRANE_DRIFT"):
                    membrane._verify_native_lineage()


if __name__ == "__main__":
    unittest.main()
