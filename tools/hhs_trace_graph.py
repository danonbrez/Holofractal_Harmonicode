"""Compose read-only trace records. This projection has no admission authority."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from tools.hhs_trace_equivalence import integrate
from tools.hhs_integration_trace import GRAPH, git, inventory
from tools.hhs_unified_hash216_pass190_v1 import native_slice, CONTRACT
from hhs_runtime.pass191.repository_hydration import _hash216
from hhs_backend.runtime.hhs_pass219_lane5_repository_hydration_knowledge_graph_1_69 import _verify_projection

KNOWLEDGE = "artifacts/repository_index/LANE5_HASH216_HYDRATION_KNOWLEDGE_GRAPH.json"
FIELDS = "linear5184 cell81 operation64 phase_alpha8 phase_beta8 hash72_row hash72_column row9 column9 sudoku_symbol9 trit lo_shu_value phase_channel".split()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def rows(path):
    with path.open() as stream:
        for line in stream:
            yield json.loads(line)


def bind(kind, payload):
    return _hash216("HHS-INTEGRATION-TRACE-V1:" + kind, payload)


def compose(scope, nodes, links, grid, emit):
    require(len(grid) == 5184 and all(len(g) == len(FIELDS) and
            g[:7] == [i, *divmod(i, 64), *divmod(i % 64, 8), *divmod(i, 72)]
            for i, g in enumerate(grid)), "genesis address mismatch")
    context = bind("SCOPE", dict(scope=scope, fields=FIELDS, geometry=grid))
    emit(dict(scope=scope, fields=FIELDS, geometry=grid, scope_hash216=context))
    identities = {}
    for i, key in enumerate(sorted(nodes)):
        # Page is a storage ordinal only. It never selects an executable opcode.
        page, address = divmod(i, 5184)
        identities[key] = bind("IDENTITY", [context, key, page, address, nodes[key]])
    require(len(set(identities.values())) == len(nodes), "duplicate identity")
    records = []
    for i, (key, identity) in enumerate(identities.items()):
        page, address = divmod(i, 5184)
        outgoing = []
        for relation, target, evidence in links.get(key, []):
            require(target in identities, "missing endpoint " + target[:150])
            outgoing.append([relation, target, identities[target], evidence])
        record = dict(scope_hash216=context, key=key, page=page, address=address,
                      identity_hash216=identity, payload=nodes[key], outgoing=outgoing)
        digest = bind("RECORD", record)
        records.append(digest)
        emit(dict(record, hash216=digest))
    require(set(links) <= set(nodes), "unknown source")
    require(len(set(records)) == len(nodes), "duplicate record")
    root = bind("ROOT", [context, records])
    result = dict(root_hash216=root, node_count=len(nodes), pages=(len(nodes)+5183)//5184,
                  relations=sum(map(len, links.values())), candidate_only=True,
                  kinds=Counter(k.split(":", 1)[0] for k in nodes))
    emit(result)
    return result


def collect(folder):
    head = git("rev-parse", "HEAD").decode().strip()
    tree = inventory()
    summary = json.loads((folder/"summary.json").read_text())
    require(summary["head"] == head and not (folder/"errors.jsonl").stat().st_size, "scan mismatch")
    index = json.loads(git("show", "HEAD:" + GRAPH))
    lane = json.loads(git("show", "HEAD:" + KNOWLEDGE))
    _verify_projection(lane)
    require(lane["source_dependency_graph_root_hash216"] == index["roots"]["graph_root_hash216"],
            "Lane 5 index mismatch")
    fabric = native_slice(head)
    scope = dict(commit=head, tree=fabric["source_tree"], contract=tree[CONTRACT]["blob"],
                 index_version=index["source_commit"], index_blob=tree[GRAPH]["blob"],
                 lane5_blob=tree[KNOWLEDGE]["blob"], authority="CANDIDATE_PROJECTION",
                 runtime_closure="UNVERIFIED", summary=summary)
    nodes, links = {}, defaultdict(list)

    def add(key, value):
        require(key not in nodes, "duplicate key")
        nodes[key] = value

    def edge(source, kind, target, data=None):
        links[source].append([kind, target, data])

    def scan(name):
        return rows(folder/(name+".jsonl"))

    for f in scan("files"):
        require(tree[f["id"]]["blob"] == f["blob"], "source drift")
        add("file:"+f["id"], f)
    require(len(nodes) == len(tree) == summary["files"], "missing tracked path")
    add("repository:", dict(commit=head, tree=scope["tree"]))
    for path in sorted(tree):
        parent = "repository:"
        parts = path.split("/")
        for i in range(1, len(parts)):
            directory = "current_directory:" + "/".join(parts[:i])
            if directory not in nodes:
                add(directory, dict(path=directory.split(":", 1)[1]))
                edge(parent, "contains_directory", directory)
            parent = directory
        edge(parent, "contains_file", "file:"+path)
    for s in scan("symbols"):
        add("symbol:"+s["id"], s)
        edge("file:"+s["path"], "defines", "symbol:"+s["id"])
    for i, job in enumerate(scan("automation")):
        add("automation:"+job["path"], job)
        edge("file:"+job["path"], "declares", "automation:"+job["path"])
    for i, (owner, kind, line) in enumerate(scan("triggers")):
        key = "trigger:"+str(i)
        add(key, dict(owner=owner, kind=kind, line=line))
        target = ("file:" if owner in tree else "symbol:")+owner
        if kind == "python_main_guard":
            target = "file:"+owner.rsplit(":guard:", 1)[0]
            add("guard:"+owner, dict(line=line))
            edge(target, "contains", "guard:"+owner)
            target = "guard:"+owner
        edge(key, "observed_at", target)
    count = 0
    for c in scan("calls"):
        count += 1
        source = "file:"+c["path"] if not c["caller"] else "symbol:"+c["caller"]
        if source not in nodes:
            source = "guard:"+c["caller"]
        if "candidate" in c:
            edge(source, "candidate_call", "symbol:"+c["candidate"], c)
        else:
            nodes[source].setdefault("unresolved_calls", []).append(c)
    require(count == summary["calls"], "call loss")
    for e in scan("dependencies"):
        edge("file:"+e["from"], "indexed_reference", "file:"+e["to"], e)
    # Preserve the original index epoch separately from current source evidence.
    def old(path):
        return ("directory:" if "directory:"+path in nodes else "indexed:")+path
    for d in index["directories"]:
        add("directory:"+d["path"], d)
    for f in index["files"]:
        path = f["path"]
        add("indexed:"+path, f)
        if path in tree:
            edge("file:"+path, "same_blob" if tree[path]["blob"] == f["git_blob"]
                 else "prior_version", "indexed:"+path)
    for family in ("containment_edges", "dependency_edges"):
        for e in index[family]:
            edge(old(e["from"]), family, old(e["to"]), e)
    for external in index.get("external_dependencies", []):
        key = "external:"+external["module"]
        if key not in nodes:
            add(key, dict(module=external["module"], binding="UNVERIFIED"))
        edge(old(external["source"]), "external_observation", key, external)
    for family in ("capabilities", "constructors"):
        for n in lane[family]:
            key = "lane5:"+n["node_id"]
            add(key, n)
            if n.get("source_path") and old(n["source_path"]) in nodes:
                edge(key, "indexed_source", old(n["source_path"]))
    for e in lane["edges"]:
        target = "lane5:"+e["target_node_id"] if e.get("target_node_id") else old(e["target_file_path"])
        edge("lane5:"+e["source_node_id"], "knowledge", target, e)
    for e in index["lane5_capability_bindings"]:
        edge(old(e["from"]), "binding", "lane5:capability:"+e["to"], e)
    for n in fabric["nodes"]:
        key = "fabric:"+n["node_id"]
        add(key, n)
        for ref in n["source_refs"]:
            edge(key, "source", "file:"+ref["path"], ref)
    for e in fabric["edges"]:
        edge("fabric:"+e["from"], e["relation"], "fabric:"+e["to"], e)
    integrate(folder, add, edge)
    kinds = Counter(k.split(":", 1)[0] for k in nodes)
    require(kinds["symbol"] == summary["symbols"] and kinds["trigger"] == summary["triggers"]
            and kinds["automation"] == sum(summary["automation"].values()), "trace inventory loss")
    return scope, nodes, links


def replay(path, args, grid):
    source = rows(path)

    def check(expected):
        actual = next(source, None)
        require(json.dumps(expected, sort_keys=True, allow_nan=False) ==
                json.dumps(actual, sort_keys=True, allow_nan=False), "graph replay mismatch")

    compose(*args, grid, check)
    sentinel = object()
    require(next(source, sentinel) is sentinel, "trailing data")


def main(folder):
    grid = list(rows(folder/"genesis.jsonl"))
    args = collect(folder)
    path = folder/"graph.jsonl"
    with path.with_suffix(".tmp").open("w") as stream:
        result = compose(*args, grid, lambda row: print(json.dumps(row, separators=(",", ":")), file=stream))
    # Replay against the source inventory, including all serialized endpoint
    # identities. Reject omitted, reordered, modified or trailing records.
    replay(path.with_suffix(".tmp"), args, grid)
    path.with_suffix(".tmp").replace(path)
    print(json.dumps(result))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
