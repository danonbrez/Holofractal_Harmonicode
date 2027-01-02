"""Read-only inventory regression tests. Use a disposable repo for ref changes."""
from collections import Counter
from copy import deepcopy
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import hhs_unified_hash216_pass190_v1 as graph


class Pass190Inventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.commit = graph.git("rev-parse", "HEAD").decode().strip()
        cls.reference = graph.compile_slice(cls.commit)

    def setUp(self):
        self.doc = deepcopy(self.reference)
        self.inv = self.doc["inventories"][0]

    def reject(self):
        with self.assertRaisesRegex(ValueError, "SOURCE_INVENTORY_MISMATCH"):
            graph.validate(self.commit, graph.encode(self.doc))

    def test_round_trip(self):
        self.assertEqual(graph.validate(self.commit, graph.encode(self.doc)), self.doc)
        self.assertFalse(self.doc["graph_complete"])
        self.assertEqual(len(set(self.inv["expected_keys"])), 42)
        self.assertEqual([d["node_id"] for d in self.inv["dispositions"]],
                         [n["node_id"] for n in self.doc["nodes"]])
        counts = Counter()
        for n in self.doc["nodes"]:
            attrs = n["implementation_attrs"]
            counts[attrs["effect_class"], attrs["execution_eligibility"]] += 1
            self.assertFalse(n["authority_roles"])
            self.assertEqual(n["evidence_status"], "UNVERIFIED")
        self.assertEqual(counts, {("pure", "UNVERIFIED"): 21,
                                  ("mutation", "REGISTERED_NOT_WORKER_EXECUTABLE"): 21})

    def test_coordinated_loss(self):
        for items in (self.doc["nodes"], self.inv["expected_keys"], self.inv["dispositions"]):
            items.pop(9)
        self.inv["coverage"].update(expected_count=41, disposition_count=41)
        self.reject()

    def test_duplicate_and_order(self):
        self.inv["dispositions"].reverse()
        self.reject()
        self.inv["dispositions"].reverse()
        self.doc["nodes"][1] = self.doc["nodes"][0]
        self.reject()

    def test_no_promotion(self):
        node = self.doc["nodes"][9]
        for obj, key, value in ((node, "evidence_status", "VERIFIED"),
                                (node, "authority_roles", ["CANONICAL_VM81_ADMISSION"]),
                                (node, "candidate_only", 1),
                                (node["implementation_attrs"], "effect_class", "pure"),
                                (node["implementation_attrs"], "execution_eligibility", "ELIGIBLE"),
                                (self.doc, "source_tree", "0"*40)):
            old = obj[key]
            obj[key] = value
            self.reject()
            obj[key] = old

    def test_ambiguous_or_float(self):
        for raw in ('{"x":0,"x":1}', '{"start":1.0}', '{"start":NaN}'):
            with self.assertRaises(ValueError):
                graph.parse(raw)
        with self.assertRaises(ValueError):
            graph.compile_slice(self.commit[:8])

    def test_registry_and_replacement(self):
        tool = Path(graph.__file__).resolve()
        with tempfile.TemporaryDirectory() as folder:
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}

            def git(*args):
                return subprocess.check_output(["git", "-c", "user.name=Fixture",
                                                "-c", "user.email=test@example.invalid", *args],
                                               cwd=folder, env=env).decode().strip()

            def run(commit):
                return subprocess.run([sys.executable, str(tool), commit], cwd=folder,
                                      env=env, capture_output=True)

            git("init", "-q")
            for name, blob in graph.PINS.items():
                path = Path(folder, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(graph.git("cat-file", "blob", blob))
            git("add", ".")
            git("commit", "-qm", "baseline")
            good = git("rev-parse", "HEAD")
            path.write_text("# changed registry\n")
            git("commit", "-qam", "drift")
            bad = git("rev-parse", "HEAD")
            git("replace", bad, good)
            self.assertEqual(git("rev-parse", "HEAD^{tree}"), git("rev-parse", good+"^{tree}"))
            self.assertEqual(run(good).returncode, 0)
            rejected = run(bad)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertEqual(rejected.stdout, b"")
            self.assertNotIn(b"changed registry", rejected.stderr)

class NativeInventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.commit = graph.git("rev-parse", "HEAD").decode().strip()
        cls.doc = graph.native_slice(cls.commit)

    def test_native_non_loss(self):
        registered = graph.compile_slice(self.commit)
        self.assertEqual(self.doc["nodes"][:42], registered["nodes"])
        self.assertEqual(self.doc["inventories"][0], registered["inventories"][0])
        self.assertFalse(self.doc["graph_complete"])
        abi = self.doc["nodes"][42:]
        self.assertEqual(len(abi), 14)
        self.assertEqual(len(self.doc["edges"]), 10)
        helpers = {n["node_id"] for n in abi} - {e["to"] for e in self.doc["edges"]}
        self.assertEqual(helpers, {"pass190.abi.hhs_p190_" + s for s in
                                   ("context_init", "operation_table", "find_operation", "result_string")})
        for n in abi:
            self.assertEqual(n["authority_roles"], [])
            self.assertEqual(n["evidence_status"], "UNVERIFIED")
            self.assertEqual(n["mutation_capability"], "NONE")
        self.assertIn("const char *const *values", abi[8]["implementation_attrs"]["abi_signature"])

    def test_native_order(self):
        order = self.doc["precedence_order"]
        self.assertEqual(len(set(order)), 56)
        for i, (binding, edge) in enumerate(zip(self.doc["native_bindings"], self.doc["edges"], strict=True)):
            self.assertEqual(binding["slot"], i)
            self.assertEqual(edge["binding"]["order"], i + 1)
            self.assertLess(order.index(edge["to"]), order.index(edge["from"]))
            self.assertEqual(binding["mutates_state"], i == 9)

    def test_reject_altered_projection(self):
        for field, key, value in (("edges", "precedence", "FROM_BEFORE_TO"),
                                  ("native_bindings", "mutates_state", False),
                                  ("native_bindings", "aliases", ["unreviewed"]),
                                  ("nodes", "implementation_attrs", {"abi_signature": "void omitted();"})):
            with self.subTest(key=key):
                altered = deepcopy(self.doc)
                altered[field][-1][key] = value
                with self.assertRaisesRegex(ValueError, "SOURCE_INVENTORY_MISMATCH"):
                    graph.validate(self.commit, graph.encode(altered), native_abi=True)
