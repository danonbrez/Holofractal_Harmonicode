"""Compile a read-only Pass 190 registry slice, never a live execution graph.

Run from the repository root with Python 3.11+ and jsonschema 4:
python tools/hhs_unified_hash216_pass190_v1.py FULL_COMMIT [--check FILE]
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


def snapshot(commit):
    require(re.fullmatch("[a-f0-9]{40}", commit), "FULL_COMMIT_REQUIRED")
    require(git("cat-file", "-t", commit) == b"commit\n", "COMMIT_REQUIRED")
    tree = git("rev-parse", "--verify", commit + "^{tree}").decode().strip()
    sources = {}
    for path, pin in PINS.items():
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


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def validate(commit, raw):
    # Rebuild independently of declared expected keys. Compare JSON types, order,
    # bindings, evidence and dispositions, including simultaneous omissions.
    expected = compile_slice(commit)
    require(encode(parse(raw)) == encode(expected), "SOURCE_INVENTORY_MISMATCH")
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("commit")
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    try:
        if args.check is None:
            print(encode(compile_slice(args.commit)))
        else:
            validate(args.commit, args.check.read_bytes())
    except Exception as error:
        # Do not echo untrusted manifest content or Git diagnostics.
        print("Pass 190 inventory rejected:", type(error).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
