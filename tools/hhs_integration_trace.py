"""Read-only observations for the repository Hash216 graph. Never runs scanned code."""
import argparse
from collections import Counter, defaultdict, deque
import importlib
import json
from pathlib import Path
import re
import subprocess

from tree_sitter import Language, Parser
import yaml

GRAPH = "artifacts/repository_index/REPOSITORY_HASH216_DEPENDENCY_GRAPH.json"
LANG = {ext: lang for lang, extensions in {
    "c": "c h inc", "cpp": "cc cpp cxx hpp hxx hh ipp", "python": "py",
    "javascript": "js jsx mjs cjs html htm", "typescript": "ts mts cts",
    "tsx": "tsx", "bash": "sh bash"
}.items() for ext in extensions.split()}
PARSERS = {}
DEFS = {"function_definition", "function_declaration", "method_definition",
        "generator_function_declaration", "arrow_function", "function_expression",
        "lambda", "lambda_expression", "generator_function"}
CALLS = {"call", "call_expression", "new_expression", "command"}
TEST = re.compile(r"(^|/)(tests?|benchmarks?|fixtures|test_[^/]*|[^/]*[._]test[.][^/]*)(/|$)", re.I)


def git(*args):
    return subprocess.check_output(["git", *args])


def inventory():
    entries = {}
    for row in git("ls-tree", "-rz", "HEAD").split(b"\0"):
        if row:
            meta, path = row.split(b"\t", 1)
            mode, kind, oid = meta.decode().split()
            entries[path.decode()] = dict(blob=oid, mode=mode, kind=kind, scan="inventory")
    return entries


def parser(lang):
    if lang not in PARSERS:
        mod = importlib.import_module("tree_sitter_" + ("typescript" if lang == "tsx" else lang))
        fn = "language_" + lang if lang in ("typescript", "tsx") else "language"
        PARSERS[lang] = Parser(Language(getattr(mod, fn)()))
    return PARSERS[lang]


def name_of(node):
    if node is None:
        return ""
    while node.child_by_field_name("declarator") is not None:
        node = node.child_by_field_name("declarator")
    return node.text.decode("utf8", "replace")[:240]


def scan(path, data, lang, symbols, calls, triggers):
    pieces = [(0, data)]
    if path.lower().endswith((".html", ".htm")):
        pieces = [(m.start(1), m[1]) for m in re.finditer(
            rb"<script\b[^>]*>(.*?)</script\s*>", data, re.I | re.S)]
        if not pieces:
            return "no_inline_script_detected"
    errors = False
    for offset, code in pieces:
        tree = parser(lang).parse(code)
        errors |= tree.root_node.has_error
        base = data.count(b"\n", 0, offset)
        stack = [(tree.root_node, None)]
        while stack:
            n, owner = stack.pop()
            line = base + n.start_point.row + 1
            field = n.child_by_field_name
            if n.type in DEFS:
                name = name_of(field("name") or field("declarator"))
                if not name and n.parent:
                    name = name_of(n.parent.child_by_field_name("name") or
                                   n.parent.child_by_field_name("left"))
                owner = f"{path}:{line}:{n.start_byte + offset}"
                symbols[owner] = dict(path=path, line=line, name=name, language=lang)
                if name == "main" and lang in ("c", "cpp"):
                    triggers.append([owner, "native_main_candidate", line])
                if n.parent and n.parent.type == "decorated_definition":
                    for d in n.parent.named_children:
                        if d.type == "decorator":
                            triggers.append([owner, "decorator_candidate", base+d.start_point.row+1])
            if n.type in CALLS:
                target = field("function") or field("constructor") or field("name")
                name = name_of(target)
                calls.append(dict(path=path, line=line, caller=owner, expression=name))
                if re.search(r"(addEventListener|setInterval|setTimeout|requestAnimationFrame|add_job|on_event|register|atexit|create_task)$", name):
                    triggers.append([owner or path, "registration_site", line])
            if n.type == "if_statement" and lang == "python" and not owner:
                if re.fullmatch(r"""__name__\s*==\s*['"]__main__['"]""", name_of(field("condition"))):
                    owner = f"{path}:guard:{line}"
                    triggers.append([owner, "python_main_guard", line])
            stack.extend((c, owner) for c in reversed(n.named_children))
    return "partial_parse" if errors else "parsed"


def connect(symbols, calls, triggers):
    names = defaultdict(list)
    for key, item in symbols.items():
        if item["name"]:
            names[item["name"].split("::")[-1]].append(key)
    incoming = Counter()
    children = defaultdict(list)
    for call in calls:
        name = re.split(r"::|->|\.", call["expression"])[-1]
        choices = names.get(name, [])
        call["matches"] = len(choices)
        if len(choices) == 1:
            target = choices[0]
            call["candidate"] = target
            source = call["caller"] or call["path"]
            if source != target:
                incoming[target] += 1
                children[source].append(target)
    # Retain predecessor and root for a reproducible shortest candidate trace.
    seen = {}
    queue = deque((k, k, None) for k, kind, _ in triggers
                  if kind != "registration_site" and not TEST.search(k.split(":")[0]))
    while queue:
        key, root, parent = queue.popleft()
        if key in seen or TEST.search(key.split(":")[0]):
            continue
        seen[key] = (root, parent)
        queue.extend((child, root, key) for child in children[key])
    for key, row in symbols.items():
        row["incoming_candidates"] = incoming[key]
        row["root"], row["predecessor"] = seen.get(key, (None, None))
        row["review"] = ("test_or_benchmark" if TEST.search(row["path"]) else
                         "verify_candidate_path" if key in seen else
                         "no_root_path" if incoming[key] else "no_unique_caller")


def project(files, graph):
    matched = {n["path"]: n["hash216"] for n in graph.get("files", [])
               if files.get(n["path"], {}).get("blob") == n["git_blob"]}
    for path, key in matched.items():
        files[path]["index_hash216"] = key
    for edge in graph.get("dependency_edges", []):
        if edge["from"] in matched and edge["to"] in matched:
            yield edge


def audit(out, status):
    files = inventory()
    symbols, calls, triggers, jobs, issues = {}, [], [], [], []
    graph = {}
    # Read committed objects only, including when the working tree is dirty.
    with subprocess.Popen(["git", "cat-file", "--batch"], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as proc:
        for path, row in files.items():
            if row["kind"] != "blob" or row["mode"] == "120000":
                row["scan"] = "link_review"
                continue
            ext = path.rsplit(".", 1)[-1].lower()
            workflow = path.startswith(".github/workflows/") and ext in ("yml", "yaml")
            if ext not in LANG and not workflow and ext not in ("service", "timer", "socket", "path") and path != GRAPH:
                continue
            proc.stdin.write((row["blob"] + "\n").encode())
            proc.stdin.flush()
            oid, kind, size = proc.stdout.readline().split()
            data = proc.stdout.read(int(size))
            if oid.decode() != row["blob"] or len(data) != int(size) or proc.stdout.read(1) != b"\n":
                raise ValueError(path)
            try:
                if path == GRAPH:
                    graph = json.loads(data)
                elif workflow:
                    spec = yaml.load(data, Loader=yaml.BaseLoader)
                    events = spec["on"]
                    state = status.get(path, {})
                    jobs.append(dict(path=path, events=events, **state,
                                     conditions={k: v.get("if") for k, v in spec["jobs"].items()}))
                    row["scan"] = "workflow"
                elif ext in LANG:
                    row["scan"] = scan(path, data, LANG[ext], symbols, calls, triggers)
                else:
                    jobs.append(dict(path=path, state="host_unverified", directives=[
                        s for s in data.decode().splitlines() if re.match(
                            r"^(On\w+|ExecStart|WantedBy|Requires|After|Listen\w+|Path\w+|Unit)=", s)]))
                    row["scan"] = "unit"
            except (ValueError, KeyError, AttributeError, TypeError, yaml.YAMLError) as exc:
                row["scan"] = "error"
                issues.append([path, type(exc).__name__])
        proc.stdin.close()
    connect(symbols, calls, triggers)
    out.mkdir(parents=True, exist_ok=True)
    incoming = Counter()
    with (out/"dependencies.jsonl").open("w") as stream:
        for edge in project(files, graph):
            incoming[edge["to"]] += 1
            print(json.dumps(edge), file=stream)
    for path, row in files.items():
        row["references"] = incoming[path]
        row["review"] = ("index_missing_or_changed" if "index_hash216" not in row else
                         "no_index_consumer" if not incoming[path] else "verify_reference")
    for label, rows in (("files", files), ("symbols", symbols), ("calls", calls),
                        ("triggers", triggers), ("automation", jobs), ("errors", issues)):
        with (out/(label+".jsonl")).open("w") as stream:
            if isinstance(rows, dict):
                rows = (dict(id=k, **v) for k, v in rows.items())
            for item in rows:
                print(json.dumps(item), file=stream)
    summary = dict(head=git("rev-parse", "HEAD").decode().strip(),
                   index_source=graph.get("source_commit"), files=len(files),
                   scans=Counter(i["scan"] for i in files.values()),
                   file_review=Counter(i["review"] for i in files.values()),
                   symbols=len(symbols), calls=len(calls), triggers=len(triggers),
                   unresolved_calls=sum(i["matches"] != 1 for i in calls),
                   symbol_review=Counter(i["review"] for i in symbols.values()),
                   automation=Counter(i.get("state", "unknown") for i in jobs),
                   runtime_closure="unverified")
    report = json.dumps(summary, indent=2)
    print(report)
    (out/"summary.json").write_text(report+"\n")
    if issues or not files or not symbols or not graph.get("files"):
        raise SystemExit("Incomplete scan, inspect evidence")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("output", type=Path)
    cli.add_argument("--status", type=Path)
    args = cli.parse_args()
    audit(args.output, json.loads(args.status.read_text()) if args.status else {})
