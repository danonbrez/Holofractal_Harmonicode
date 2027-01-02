"""Reject source loss and a changed transition in the Lean execution trace."""
import json
import os
from pathlib import Path
import unittest

from tools.hhs_trace_equivalence import witness


class TranslationChecks(unittest.TestCase):
    def test_rejections(self):
        root = Path(os.environ["RUNNER_TEMP"])
        rows = [json.loads(s) for s in (root/"trace/exactrat.jsonl").read_text().splitlines()]
        library = root/"commute.so"
        self.assertEqual(len(witness(rows, library)["source"]), 81)
        first = rows[0]
        for bad in (rows[:-1], rows[1:]+[rows[1]], [[True, *first[1:]]]+rows[1:],
                    [first[:2]+first[:2]]+rows[1:]):
            with self.assertRaises(ValueError):
                witness(bad, library)
