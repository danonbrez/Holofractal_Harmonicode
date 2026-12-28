import unittest

from tools import hhs_unified_native_discovery_v1 as native


class NativeDiscovery(unittest.TestCase):
    def test_cpp_overloads_and_alias_gap(self):
        data = b"namespace n { int f(int); int f(long); using Fn = int(*)(int); }"
        rows, gaps = native.scan(native.parsers()["cpp"], data)
        self.assertEqual([r["name"] for r in rows], ["f", "f"])
        self.assertNotEqual(rows[0]["signature_sha256"], rows[1]["signature_sha256"])
        self.assertTrue(gaps)

    def test_source_span_and_repeated_declaration(self):
        data = b"int f(void); int f(void); int g(void){ return 0; }"
        rows, gaps = native.scan(native.parsers()["c"], data)
        self.assertFalse(gaps)
        self.assertEqual([r["name"] for r in rows], ["f", "f", "g"])
        self.assertEqual(len({r["offset"] for r in rows}), 3)
        self.assertEqual(data[slice(*rows[-1]["signature_span"])], b"int g(void)")

    def test_malformed_input_visible(self):
        _, gaps = native.scan(native.parsers()["c"], b"void lost(int;")
        self.assertTrue(gaps)

    def test_reconcile(self):
        head = native.git("rev-parse", "HEAD").decode().strip()
        doc = native.discover(head)
        self.assertFalse(doc["graph_complete"])
        self.assertEqual(doc["abi_coverage"], "INCOMPLETE")
        self.assertEqual(len(doc["pass190_declarations"]), 14)
        self.assertEqual(sum(f.get("count", 0) for f in doc["native_sources"]),
                         len(doc["declaration_candidates"]))
        self.assertIsNone(doc["export_observation"])
