"""Static source audit for the local fixture. Never imports QSD or grants authority."""

import ast
import hashlib
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
RECORD = HERE / "qsdx_lambda_oc_candidate.json"
PIN = "4259f6c4ff129225346b920f7bef939760dab8f09b10a1b138e7c238cf85950a"


def candidate(data):
    if hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError("unreviewed candidate revision")
    return json.loads(data)


def verified_blob(data, expected):
    header = f"blob {len(data)}\0".encode()
    if hashlib.sha1(header + data, usedforsecurity=False).hexdigest() != expected:
        raise ValueError("source blob mismatch")
    return data


def declarations(tree, name):
    cls, = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == name]
    return {n.target.id: n for n in cls.body if isinstance(n, ast.AnnAssign)}


def inspect_entries(registry, module, entries):
    """Resolve literal registry keys and typed declarations in the pinned syntax."""
    rows, = [n.value for n in registry.body
             if isinstance(n, ast.AnnAssign) and n.target.id == "REGISTRY"]
    default = ast.literal_eval(declarations(registry, "KernelEntry")["claim_bearing"].value)
    keys = ("operator", "carrier", "facet")
    indexed = {}
    for row in rows.elts:
        if not isinstance(row, ast.Call) or ast.unparse(row.func) != "KernelEntry":
            raise ValueError("unexpected registry constructor")
        fields = {kw.arg: ast.literal_eval(kw.value) for kw in row.keywords
                  if kw.arg in (*keys, "module", "oracle", "claim_bearing")}
        fields.setdefault("claim_bearing", default)
        key = tuple(fields[name] for name in keys)
        if key in indexed:
            raise ValueError("duplicate registry key")
        indexed[key] = fields

    for spec in entries:
        key = tuple(spec[name] for name in keys)
        if key not in indexed or indexed[key]["claim_bearing"] is not True:
            raise ValueError("missing or non-claim-bearing facet")
        actual = indexed[key].copy()
        fn, = [n for n in module.body
               if isinstance(n, ast.FunctionDef) and n.name == actual["oracle"]]
        args = fn.args
        if args.posonlyargs or args.kwonlyargs or args.vararg or args.kwarg or args.defaults:
            raise ValueError("argument convention changed")
        actual["arguments"] = [a.arg + ":" + ast.unparse(a.annotation) for a in args.args]
        actual["returns"] = ast.unparse(fn.returns)
        if actual["returns"] == "CouplingVerdict":
            fields = declarations(module, actual["returns"])
            actual["fields"] = [k + ":" + ast.unparse(v.annotation) for k, v in fields.items()]
        if actual != spec:
            raise ValueError("facet binding mismatch")


def audit_sources(root):
    qsd = candidate(RECORD.read_bytes())["qsd"]
    trees = {path: ast.parse(verified_blob((root / path).read_bytes(), sha), filename=path)
             for path, sha in qsd["blobs"].items()}
    registry, module = trees["qsd/registry.py"], trees["qsd/pointer_action.py"]
    inspect_entries(registry, module, qsd["entries"])
    # Exercise resolution independently of the record digest and blob checks.
    comm, cpl = qsd["entries"]
    for spec, changes in [
        (comm, {"facet": "ensemble/labeled_vs_pooled_q"}),
        (comm, {"oracle": "couple_pointers"}),
        (cpl, {"carrier": "coupling_matrix"}),
        (cpl, {"claim_bearing": False}),
        (cpl, {"arguments": cpl["arguments"][:-1]}),
        (cpl, {"fields": cpl["fields"][:-1]}),
    ]:
        try:
            inspect_entries(registry, module, [dict(spec, **changes)])
        except ValueError:
            continue
        raise AssertionError(f"unexpected match for {changes}")


class CandidateTests(unittest.TestCase):
    def test_local_source(self):
        record = candidate(RECORD.read_bytes())
        hhs = record["hhs"]
        verified_blob((HERE.parents[1] / hhs["fixture"]).read_bytes(), hhs["blob"])
        self.assertEqual(record["cross_system_relation"], "UNKNOWN")
        self.assertEqual(record["joint_executions"], 0)
        self.assertIs(record["vm81_admission"], False)

    def test_revision_controls(self):
        data = RECORD.read_bytes()
        for old, new in [
            (b"Lambda_OC", b""), (b"UNKNOWN", b"EQUIVALENT"),
            (b"pointer_pair", b"coupling_matrix"), (b"claim_bearing\": true", b"claim_bearing\": false"),
            (b"channel/onsager_casimir_rank_q", b"chimera/gl_k_gauge_twins_q"),
            (b"T(Y)", b"Y"), (b"rank(K_QSD)", b"relative_rank(K_QSD)"),
            (b"dd7cf3b9", b"00000000"), (b"vm81_admission\": false", b"vm81_admission\": true"),
        ]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                candidate(data.replace(old, new))

    def test_stale_blob(self):
        hhs = candidate(RECORD.read_bytes())["hhs"]
        with self.assertRaises(ValueError):
            verified_blob((HERE.parents[1] / hhs["fixture"]).read_bytes() + b" ", hhs["blob"])


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--source":
        audit_sources(Path(sys.argv[2]))
        print("Static comm and cpl bindings matched. Joint relation UNKNOWN.")
    else:
        unittest.main()
