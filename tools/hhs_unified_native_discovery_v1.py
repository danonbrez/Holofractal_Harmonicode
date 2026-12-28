"""Read-only C/C++ discovery overlay for the unified Pass 190 profile.

Run as python -m tools.hhs_unified_native_discovery_v1 FULL_COMMIT.
The optional ELF is local observation evidence only. Never load or execute it.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha1, sha256
from pathlib import Path
import re
import subprocess
import sys

from tools.hhs_unified_hash216_pass190_v1 import encode, git, native_slice, parse, require

EXTENSIONS = set(".c .h .cc .cpp .cxx .c++ .hh .hpp .hxx .h++ .inc .inl .ipp .tpp .ixx .cppm .cu .cuh".split())


def parsers():
    from tree_sitter import Language, Parser
    import tree_sitter_c
    import tree_sitter_cpp
    return {"c": Parser(Language(tree_sitter_c.language())),
            "cpp": Parser(Language(tree_sitter_cpp.language()))}


def walk(root):
    stack = [root]
    while stack:
        node = stack.pop()
        yield node
        stack.extend(reversed(node.children))


def scan(parser, data):
    """Retain byte offsets into immutable blobs instead of copying literals or bodies."""
    root = parser.parse(data).root_node
    candidates, gaps = [], []
    containers = {"declaration", "field_declaration", "function_definition", "type_definition",
                  "alias_declaration", "preproc_def", "preproc_function_def"}
    for node in walk(root):
        if node.is_error or node.is_missing or node.type in {
                "alias_declaration", "abstract_function_declarator", "preproc_function_def"}:
            gaps.append([node.start_byte, node.end_byte])
        if node.type != "function_declarator":
            continue
        name = node.child_by_field_name("declarator")
        outer = node.parent
        while outer and outer.type not in containers:
            outer = outer.parent
        if not name or not outer or name.type in {"parenthesized_declarator", "function_declarator"}:
            gaps.append([node.start_byte, node.end_byte])
            continue
        body = outer.child_by_field_name("body")
        end = body.start_byte if body else outer.end_byte
        if end < node.end_byte:
            gaps.append([node.start_byte, node.end_byte])
            continue
        # A declaration may carry more than one declarator. Keep both spans.
        token = name.text.decode("utf-8", errors="replace")
        label = token if re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]*", token) else None
        candidates.append(dict(name=label, kind=outer.type, offset=node.start_byte,
                               end=node.end_byte, signature_span=[outer.start_byte, end],
                               signature_sha256=sha256(data[outer.start_byte:end]).hexdigest()))
    return candidates, gaps


def observe_elf(path, by_name):
    image = path.read_bytes()
    require(image.startswith(b"\x7fELF"), "ELF_REQUIRED")
    lines = subprocess.check_output(["nm", "-D", "--defined-only", "--format=posix",
                                     "--", str(path)], env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    require(path.read_bytes() == image, "ARTIFACT_DRIFT")
    exports = []
    for line in lines.splitlines():
        raw, kind, *_ = line.split()
        key = raw.split(b"@", 1)[0].decode("ascii", errors="replace")
        hits = by_name.get(key, []) if kind in (b"T", b"W", b"i") else []
        exports.append(dict(symbol_sha256=sha256(raw).hexdigest(), nm_type=kind.decode("ascii"),
                            candidate_keys=hits, status="NAME_ONLY" if hits else "UNRESOLVED"))
    return dict(artifact_sha256=sha256(image).hexdigest(), source_binding="UNVERIFIED",
                exports=exports)


def discover(commit, elf=None):
    result = native_slice(commit)
    readers = parsers()
    files, entries, by_name = [], [], defaultdict(list)
    tree = result["source_tree"]
    for item in git("ls-tree", "-rz", tree).split(b"\0"):
        if not item:
            continue
        metadata, path = item.split(b"\t", 1)
        mode, kind, blob = metadata.decode().split()
        suffix = Path(path.decode("utf-8", "surrogateescape")).suffix.lower()
        if suffix not in EXTENSIONS and kind != "commit":
            continue
        # The Git path bytes can be resolved from the tree, including unusual names.
        key = sha256(path).hexdigest()
        record = dict(path_sha256=key, blob=blob, mode=mode, status="UNRESOLVED")
        files.append(record)
        if mode not in {"100644", "100755"} or kind != "blob":
            continue
        raw = git("cat-file", "blob", blob)
        require(sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == blob, "BLOB_DRIFT")
        if b"\0" in raw or raw.startswith(b"version https://git-lfs.github.com/spec/"):
            continue
        language = "c" if suffix in {".c", ".h", ".inc"} and not path.endswith(b".C") else "cpp"
        rows, gaps = scan(readers[language], raw)
        record.update(language=language, gaps=gaps, count=len(rows),
                      status="PARTIAL" if gaps else "PARSED")
        for row in rows:
            identity = f"{key}:{blob}:{row['offset']}:{row['end']}"
            row.update(candidate_key=identity, evidence_status="UNVERIFIED")
            entries.append(row)
            if row["name"]:
                by_name[row["name"]].append(identity)
    require(len({r["candidate_key"] for r in entries}) == len(entries), "IDENTITY_COLLISION")
    # Resolve the inherited inventory by path AND blob AND declaration, never by name alone.
    links = {}
    for node in result["nodes"]:
        if node["kind"] != "C_CPP_ABI":
            continue
        ref = node["source_refs"][0]
        prefix = sha256(ref["path"].encode()).hexdigest() + ":" + ref["blob_sha"] + ":"
        matches = [k for k in by_name[ref["symbol"]] if k.startswith(prefix)]
        require(len(matches) == 1, "PASS190_DECLARATION_UNBOUND")
        links[node["node_id"]] = matches[0]
    result.update(profile="REPOSITORY_NATIVE_DISCOVERY_V1", native_sources=files,
                  declaration_candidates=entries, pass190_declarations=links,
                  abi_coverage="INCOMPLETE", export_observation=None)
    if elf:
        result["export_observation"] = observe_elf(elf, by_name)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("commit")
    parser.add_argument("--elf", type=Path)
    parser.add_argument("--check", type=Path)
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    try:
        doc = discover(args.commit, args.elf)
        if args.check:
            require(encode(parse(args.check.read_bytes())) == encode(doc), "DISCOVERY_DRIFT")
        if args.summary:
            print(encode(dict(commit=args.commit, tree=doc["source_tree"],
                              files=Counter(r["status"] for r in doc["native_sources"]),
                              candidates=len(doc["declaration_candidates"]),
                              linked=len(doc["pass190_declarations"]),
                              exports=Counter(r["status"] for r in
                                              (doc["export_observation"] or {}).get("exports", [])),
                              elf_sha256=(doc["export_observation"] or {}).get("artifact_sha256"),
                              digest=sha256(encode(doc).encode()).hexdigest())))
        elif not args.check:
            print(encode(doc))
    except Exception as error:
        print("Native discovery rejected", type(error).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
