"""Compile a read-only Pass 190 registry slice, never a live execution graph.

Run from the repository root with Python 3.11+ and jsonschema 4:
python tools/hhs_unified_hash216_pass190_v1.py FULL_COMMIT [--native-abi] [--check FILE]
Only validated output goes to stdout. A rejected input is never republished.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = "native_projects/hhs_pass190_operation_fabric/"
CONTRACT = "contracts/architecture/HHS_UNIFIED_HASH216_DEPENDENCY_GRAPH_AMENDED_CONTRACT_V1.json"
# Reconcile source changes explicitly, including effect changes that retain counts.
PINS = {
    CONTRACT: "0f7bfb30c80256c8749a2f3aedd04076a92edafd",
    ROOT + "registry/HHS_OPERATION_REGISTRY_V1.json": "44528eed4df67cf2051ad922c5b5f1e408823ee6",
    ROOT + "python/hhs_pass190_iteration6_registry.py": "8e3ac6dd50fffcc6bac49df580fd4021a7a68202",
    ROOT + "python/hhs_pass190_iteration7_registry.py": "d5604223b053c7ad1b30fac1df79d9f57fd83a4a",
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "DUPLICATE_KEY")
    return result


def no_float(_):
    raise ValueError("NON_INTEGER_COORDINATE")


def parse(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_float=no_float, parse_constant=no_float)


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args], stderr=subprocess.PIPE)


def snapshot(commit, pins=PINS):
    require(re.fullmatch("[a-f0-9]{40}", commit), "FULL_COMMIT_REQUIRED")
    require(git("cat-file", "-t", commit) == b"commit\n", "COMMIT_REQUIRED")
    tree = git("rev-parse", "--verify", commit + "^{tree}").decode().strip()
    sources = {}
    for path, pin in pins.items():
        entry = git("ls-tree", "-z", tree, "--", path)
        require(entry == f"100644 blob {pin}\t{path}\0".encode(), "SOURCE_REVIEW_REQUIRED")
        raw = git("cat-file", "blob", pin)
        header = f"blob {len(raw)}\0".encode()
        require(hashlib.sha1(header + raw).hexdigest() == pin, "BLOB_DRIFT")
        sources[path] = raw
    return tree, sources


def overlay(raw, function):
    # Inspect only the ordered literal constructor tuple. Never import the registry.
    module = ast.parse(raw)
    fn, = [n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == function]
    records, = [n.value for n in fn.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "records" for t in n.targets)]
    require(isinstance(records, ast.Tuple), "REGISTRY_SHAPE")
    for call in records.elts:
        require(isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                and call.func.id == "_operation" and len(call.args) >= 5, "UNKNOWN_CONSTRUCTOR")
        yield ast.literal_eval(call.args[0]), ast.literal_eval(call.args[4])


def compile_slice(commit):
    from jsonschema import Draft202012Validator

    tree, sources = snapshot(commit)
    contract, base, six, seven = PINS
    schema = parse(sources[contract])
    Draft202012Validator.check_schema(schema)
    groups = {
        base: [(op["operation_id"], op["effect_class"]) for op in parse(sources[base])["operations"]],
        six: list(overlay(sources[six], "resource_operation_records")),
        seven: list(overlay(sources[seven], "execution_operation_records")),
    }
    nodes, dispositions, keys = [], [], []
    refs = [{"path": path, "blob_sha": PINS[path]} for path in groups]
    for ref, rows, counts in zip(refs, groups.values(), [(9, 1), (10, 11), (2, 9)], strict=True):
        effects = [effect for _, effect in rows]
        require((effects.count("pure"), effects.count("mutation")) == counts
                and len(rows) == sum(counts), "REGISTRY_CENSUS_DRIFT")
        for key, effect in rows:
            require(key not in keys, "DUPLICATE_OPERATION")
            keys.append(key)
            identity = "pass190." + key
            attrs = dict(registered=True, effect_class=effect, scheduler_authority=False,
                         execution_eligibility=("UNVERIFIED" if effect == "pure"
                                                else "REGISTERED_NOT_WORKER_EXECUTABLE"))
            nodes.append(dict(node_id=identity, canonical_key="pass190/" + key,
                              kind="PASS190_OPERATION", stratum="S2",
                              source_refs=[dict(ref, symbol=key)], contract_refs=[contract],
                              evidence_status="UNVERIFIED", verification_claims=[],
                              authority_roles=[], mutation_capability="NONE", candidate_only=True,
                              native_addresses=[], open_obligation_ids=[], implementation_attrs=attrs))
            dispositions.append(dict(inventory_key=key, node_id=identity, disposition="NODE",
                                     non_loss_record_id=None, evidence_refs=[]))
    inventory = dict(inventory_id="pass190.iteration7.registry", kind="PASS190_OPERATION",
                     source_refs=refs, expected_keys=keys, dispositions=dispositions,
                     coverage=dict(expected_count=len(keys), disposition_count=len(dispositions),
                                   missing_keys=[], unexpected_keys=[], status="COMPLETE"))
    for kind, items in (("inventory", [inventory]), ("node", nodes)):
        validator = Draft202012Validator(schema["$defs"][kind])
        require(all(validator.is_valid(item) for item in items), "SLICE_SCHEMA_INVALID")
    return dict(profile="PASS190_REGISTERED_OPERATIONS_ONLY_V1", graph_complete=False,
                read_only=True, candidate_only=True, source_commit=commit, source_tree=tree,
                contract_blob=PINS[contract], inventories=[inventory], nodes=nodes)


NATIVE = ROOT + "native/"
ABI_PINS = {
    NATIVE + "include/hhs_pass190_abi.h": "04bdb4da479ead98ef72b7c23458eb447be2ec6f",
    NATIVE + "src/hhs_pass190_abi.c": "0f06c1e28bba9e0edfb1fc7184bfeff27d3c294f",
    NATIVE + "generated/HHS_NATIVE_ABI_MANIFEST_V1.json": "c1a743b584dc4652e1300d8fc9886afeda45d8a9",
    NATIVE + "generated/hhs_pass190_operation_table.inc": "67485bf14af2381e6f6b7cd4b50a2538f7ae0401",
}


def native_slice(commit):
    """Extend the registered inventory with the pinned C ABI shared by C and C++."""
    from graphlib import TopologicalSorter
    from jsonschema import Draft202012Validator

    result = compile_slice(commit)
    tree, sources = snapshot(commit, {**PINS, **ABI_PINS})
    require(tree == result["source_tree"], "TREE_DRIFT")
    header, implementation, manifest, table = ABI_PINS
    schema = parse(sources[CONTRACT])
    registry = parse(sources[ROOT + "registry/HHS_OPERATION_REGISTRY_V1.json"])["operations"]
    metadata = parse(sources[manifest])
    slots = metadata["operations"]
    require(metadata["operation_count"] == len(slots) == len(registry) == 10, "SLOT_COUNT")
    refs = [dict(path=p, blob_sha=b) for p, b in ABI_PINS.items()]

    # This grammar is scoped to the reviewed header, never arbitrary C++.
    pattern = r"^([^\n();{}]+?\b(hhs_p190_\w+)\([^\n;{}]*\))"
    declarations = re.findall(pattern + ";$", sources[header].decode(), re.M)
    definitions = re.findall(pattern + r" \{$", sources[implementation].decode(), re.M)
    symbols = [name for _, name in declarations]
    require(len(set(symbols)) == len(declarations) == 14
            and sorted(declarations) == sorted(definitions), "DECLARATION_DRIFT")
    nodes, dispositions, edges, links = [], [], [], []
    for signature, name in declarations:
        key = "pass190.abi." + name
        nodes.append(dict(node_id=key, kind="C_CPP_ABI", stratum="S2",
                          canonical_key=header + "#" + name,
                          source_refs=[dict(ref, symbol=name) for ref in refs[:2]],
                          contract_refs=[CONTRACT], evidence_status="UNVERIFIED",
                          verification_claims=[], authority_roles=[], mutation_capability="NONE",
                          candidate_only=True, native_addresses=[], open_obligation_ids=[],
                          implementation_attrs=dict(abi_signature=signature + ";")))
        dispositions.append(dict(inventory_key=name, node_id=key, disposition="NODE",
                                 non_loss_record_id=None, evidence_refs=[]))

    rows = re.findall(r'^    \{(.*)\},?$', sources[table].decode(), re.M)
    require(len(rows) == len(slots) == len({s["native_symbol"] for s in slots}), "TABLE_DRIFT")
    for i, (op, slot, row) in enumerate(zip(registry, slots, rows, strict=True)):
        name = slot["native_symbol"]
        require(name in symbols and slot["operation_id"] == op["operation_id"]
                and slot["vm81_binding"] == op["VM81_binding"] and slot["slot"] == i
                and slot["mutates_state"] is (op["effect_class"] == "mutation"), "BINDING_DRIFT")
        fields = [op["operation_id"], name, op["VM81_binding"], slot["native_profile"]]
        expected = [json.dumps(x) for x in fields] + [f"{i}u", f"{int(slot['mutates_state'])}u"]
        require(row == ", ".join(expected), "TABLE_DRIFT")
        # Association is a dependency of the native interface profile only.
        links.append(dict(slot, aliases=op["aliases"], deprecated_aliases=op["deprecated_aliases"]))
        edges.append({"edge_id": f"pass190.native.{i}", "relation": "depends_on",
                      "from": "pass190." + op["operation_id"], "to": "pass190.abi." + name,
                      "precedence": "TO_BEFORE_FROM", "required_for_scopes": ["INTERFACE_PARITY"],
                      "authority_class": "UNVERIFIED", "source_refs": refs[2:],
                      "binding": {"order": i + 1}})
    inventory = dict(inventory_id="pass190.iteration3.native", kind="C_CPP_ABI",
                     source_refs=refs, expected_keys=symbols, dispositions=dispositions,
                     coverage=dict(expected_count=len(symbols), disposition_count=len(dispositions),
                                   missing_keys=[], unexpected_keys=[], status="COMPLETE"))
    for kind, items in (("inventory", [inventory]), ("node", nodes), ("edge", edges)):
        validator = Draft202012Validator(schema["$defs"][kind])
        require(all(validator.is_valid(item) for item in items), "ABI_SCHEMA_INVALID")
    result["inventories"].append(inventory)
    result["nodes"].extend(nodes)
    indexed = {n["node_id"]: n for n in result["nodes"]}
    require(len(indexed) == len(result["nodes"]), "DUPLICATE_NODE")
    dag = TopologicalSorter()
    for key in indexed:
        dag.add(key)
    for edge in edges:
        start, end = edge["from"], edge["to"]
        require(indexed[start]["stratum"] >= indexed[end]["stratum"]
                and schema["x-hhs-relation-precedence"][edge["relation"]] == edge["precedence"],
                "PRECEDENCE_DRIFT")
        dag.add(start, end)
    result.update(profile="PASS190_REGISTRY_AND_NATIVE_ABI_V1", edges=edges,
                  native_bindings=links, precedence_order=list(dag.static_order()))
    return result


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def validate(commit, raw, *, native_abi=False):
    # Rebuild independently of declared expected keys. Compare JSON types, order,
    # bindings, evidence and dispositions, including simultaneous omissions.
    expected = native_slice(commit) if native_abi else compile_slice(commit)
    require(encode(parse(raw)) == encode(expected), "SOURCE_INVENTORY_MISMATCH")
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("commit")
    parser.add_argument("--check", type=Path)
    parser.add_argument("--native-abi", action="store_true")
    args = parser.parse_args()
    try:
        if args.check is None:
            compile_profile = native_slice if args.native_abi else compile_slice
            print(encode(compile_profile(args.commit)))
        else:
            validate(args.commit, args.check.read_bytes(), native_abi=args.native_abi)
    except Exception as error:
        # Do not echo untrusted manifest content or Git diagnostics.
        print("Pass 190 inventory rejected:", type(error).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
