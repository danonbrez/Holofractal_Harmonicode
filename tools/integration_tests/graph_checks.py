import unittest
import json
import tempfile
from pathlib import Path
import os
from tools.hhs_trace_graph import compose, rows, replay


class Composition(unittest.TestCase):
    def test_scope_cycles_and_loss(self):
        grid = list(rows(Path(os.environ["GENESIS"])))
        nodes = {"a": {"blob": "one"}, "b": {"blob": "two"}}
        links = {"a": [["calls", "b", 1]], "b": [["calls", "a", 2]]}
        def build(scope, data=nodes, edges=links):
            out = []
            compose(scope, data, edges, grid, out.append)
            return out
        result = build("first")
        self.assertEqual(result, build("first"))
        self.assertEqual(result[1]["outgoing"][0][2], result[2]["identity_hash216"])
        self.assertNotEqual(result[1]["hash216"], build("second")[1]["hash216"])
        self.assertNotEqual(result[1]["hash216"], build("first", dict(nodes, b={}))[1]["hash216"])
        self.assertNotEqual(result[-1], build("first", edges={})[-1])
        with self.assertRaises(ValueError):
            build("first", {"a": {}})
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"test.jsonl"
            payload = "".join(json.dumps(r)+"\n" for r in result)
            path.write_text(payload)
            replay(path, ("first", nodes, links), grid)
            for bad in [payload+"null\n", payload.replace("one", "two"), payload.splitlines()[0]]:
                path.write_text(bad)
                with self.assertRaises(ValueError):
                    replay(path, ("first", nodes, links), grid)
        grid[0] = grid[1]
        with self.assertRaises(ValueError):
            build("first")

    def test_multiple_pages(self):
        grid = list(rows(Path(os.environ["GENESIS"])))
        records = []
        compose("test", {str(i): {} for i in range(5185)}, {}, grid, records.append)
        self.assertEqual(records[1]["address"], records[-2]["address"])
        self.assertNotEqual(records[1]["page"], records[-2]["page"])
        self.assertEqual(len({r["hash216"] for r in records[1:-1]}), 5185)
