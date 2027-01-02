"""Pass 078 regression checks on a full-history checkout, without editing it."""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest

from hhs_runtime.hhs_immutable_manifest_v1 import (
    MANIFEST_NAME, SUCCESSOR_LINEAGE_NAME, _successor_reasons, validate_manifest,
)

ROOT = Path(__file__).resolve().parents[2]
KERNEL = "hhs_runtime/HARMONICODE_VM_RUNTIME.c"


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=ROOT)


class TransportLineage(unittest.TestCase):
    def setUp(self):
        manifest = json.loads((ROOT / MANIFEST_NAME).read_bytes())
        lineage = json.loads((ROOT / SUCCESSOR_LINEAGE_NAME).read_bytes())
        self.frozen = next(x for x in manifest["files"] if x["path"] == KERNEL)
        self.row = next(x for x in lineage["approved_successors"] if x["repository_path"] == KERNEL)
        self.source = (ROOT / KERNEL).read_bytes()

    def test_manifest_and_repair_parents(self):
        result = validate_manifest(ROOT)
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["checked_file_count"], 4)
        row = self.row
        merge = row["repair_merge_commit"]
        head = row["validated_implementation_head"]
        base = row["implementation_base"]
        self.assertEqual(git("show", "-s", "--format=%P", merge).decode().split(), [base, head])
        self.assertEqual(git("rev-parse", merge + "^{tree}"), git("rev-parse", head + "^{tree}"))
        for ref in (base, head, merge):
            self.assertEqual(git("show", ref + ":" + KERNEL), self.source)
        previous = row["previous_approved_successor"]
        original = git("show", base + ":" + SUCCESSOR_LINEAGE_NAME)
        self.assertIn(previous, json.loads(original)["approved_successors"])

    def test_fail_closed(self):
        for reason, changes, data in (
            ("CURRENT_SHA256_NOT_APPROVED", {}, self.source + b" "),
            ("CURRENT_SIZE_NOT_APPROVED", {}, self.source[:-1]),
            ("CURRENT_GIT_BLOB_NOT_APPROVED", {"approved_current_git_blob": "0" * 40}, self.source),
            ("BASELINE_SHA256_BINDING_MISMATCH", {"baseline_sha256": "0" * 64}, self.source),
            ("VALIDATED_IMPLEMENTATION_HEAD_NOT_ANCESTRAL", {"validated_implementation_head": "0" * 40}, self.source),
            ("REPAIR_MERGE_NOT_ANCESTRAL", {"repair_merge_commit": "0" * 40}, self.source),
            ("SUCCESSOR_EVIDENCE_FILE_MISSING:missing.pass078", {"evidence_files": ["missing.pass078"]}, self.source),
        ):
            with self.subTest(reason=reason):
                reasons, _ = _successor_reasons(
                    ROOT, self.frozen, {**self.row, **changes},
                    actual_size=len(data), actual_sha256=hashlib.sha256(data).hexdigest(),
                )
                self.assertIn(reason, reasons)


if __name__ == "__main__":
    unittest.main()
