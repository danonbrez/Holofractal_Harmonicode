"""Separate runtime writer identity from caller-supplied tick provenance."""
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from hhs_python.runtime.hhs_runtime_controller import HHSRuntimeController
from hhs_runtime.hhs_unified_hash72_ledger_v1 import append_payload, _raw_entries
from hhs_runtime.hhs_vm81_receipt_provenance_v1 import (
    RUNTIME_RECEIPT_KIND, RUNTIME_RECEIPT_SOURCE, verify_runtime_receipt_hash72,
)


class ReceiptWriter(unittest.TestCase):
    def test_canonical_writer_and_caller_are_distinct(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {"HHS_RUNTIME_OUTPUT_DIR": tmp}):
            tick = HHSRuntimeController().authorized_tick(source="pass200a.test.holdouts")
            value = tick["receipt"]["receipt_hash72"]
            proof = verify_runtime_receipt_hash72(value)
            self.assertTrue(proof["ok"], proof)
            entries = list(_raw_entries(Path(proof["ledger_path"])))
            entry, = [e for e in entries if e["kind"] == RUNTIME_RECEIPT_KIND]
            self.assertEqual(entry["source"], RUNTIME_RECEIPT_SOURCE)
            caller = entry["payload"]["authority_audit"]["source"]
            self.assertEqual(caller, "pass200a.test.holdouts.receipt")
            isolated = Path(tmp) / "other.json"
            append_payload(RUNTIME_RECEIPT_KIND, caller, entry["payload"], ledger_path=isolated)
            self.assertFalse(verify_runtime_receipt_hash72(value, ledger_path=isolated)["ok"])


if __name__ == "__main__":
    unittest.main()
