"""I053 finite translation witness for the candidate graph only."""
import ctypes as ct
import json
from pathlib import Path

from hhs_runtime.hhs_pass220_i053_native_mathlib_exactrat_equivalence_v1 import (
    exactrat_equivalence_contract, THEOREMS,
)
from hhs_runtime.pass219.hhs_lane5_cognitive_compilation_v1 import CognitiveSystem, deduce_mapping

SOURCES = (
    "formal/lean/HHS/Mathlib/Rat/Equivalence.lean",
    "formal/lean/HHS/Mathlib/OrderRat.lean",
    "tools/TraceExactRat.lean",
    "hhs_runtime/hhs_pass220_i053_native_mathlib_exactrat_equivalence_v1.py",
    "hhs_runtime/pass219/hhs_lane5_cognitive_compilation_v1.py",
    "hhs_runtime/c/hhs_lane5_cognitive_commuting_v1.c",
    "hhs_runtime/c/hhs_lane5_cognitive_commuting_v1.h",
    "tools/hhs_trace_equivalence.py",
)


class Observation(ct.Structure):
    _fields_ = [(name, ct.c_uint8) for name in
                ("total", "bijective", "commutes", "isomorphism")] + [
                    (name, ct.c_uint32) for name in
                    ("unmapped", "invalid", "duplicates", "mismatches", "first")]


def native(library, left, right, mapping):
    fn = ct.CDLL(str(library.resolve())).hhs_lane5_cognitive_commuting_v1
    vector = ct.c_uint16 * len(left)
    fn.argtypes = [vector, vector, vector, ct.c_uint32, ct.POINTER(Observation)]
    fn.restype = ct.c_int
    out = Observation()
    if len(left) != len(right) or len(left) != len(mapping) or not fn(
            vector(*left), vector(*right), vector(*mapping), len(left), ct.byref(out)):
        raise ValueError("commuting input")
    return bool(out.isomorphism)


def witness(rows, library):
    source = [(n, d) for n in range(-4, 5) for d in range(1, 10)]
    if len(rows) != len(source) or any(type(row) is not list or len(row) != 4 or
            any(type(v) is not int for v in row) for row in rows):
        raise ValueError("ExactRat row shape")
    target = [(a, b) for a, b, _, _ in rows]
    locations = {v: i for i, v in enumerate(target)}
    if set(locations) != {(2*n, 2*d) for n, d in source}:
        raise ValueError("pair loss")
    left = [source.index((-n, d)) for n, d in source]
    right = [locations[(n, d)] for _, _, n, d in rows]
    mapping = [locations[(2*n, 2*d)] for n, d in source]
    wrong = [locations[(-2*n, 2*d)] for n, d in source]

    def system(name, values, successors, history):
        states = tuple(f"{name}:{n}/{d}" for n, d in values)
        return CognitiveSystem(name, states, tuple(states[j] for j in successors),
                               tuple(("positive_denominator",) for _ in values),
                               tuple((("magnitude", abs(n), d),) for n, d in values),
                               tuple(s for s, (n, _) in zip(states, values) if n == 0),
                               history)

    a = system("pairs", source, left, SOURCES[-1])
    b = system("Lean", target, right, SOURCES[2])
    def evaluate(indices):
        pairs = [(a.states[i], b.states[j]) for i, j in enumerate(indices)]
        report = deduce_mapping(a, b, pairs)
        residuals = []
        for i, j in enumerate(indices):
            n, d = source[i]
            x, y, z, w = rows[j]
            if n*y != x*d or (-n)*w != z*d:
                residuals.append(i)
        return dict(native_commutes=native(library, left, right, indices),
                    typed_mapping=report["finite_structural_mapping_verified"],
                    signed_value_mismatches=residuals)

    valid = evaluate(mapping)
    control = evaluate(wrong)
    if not (valid["native_commutes"] and valid["typed_mapping"] and
            not valid["signed_value_mismatches"] and control["native_commutes"] and
            control["typed_mapping"] and len(control["signed_value_mismatches"]) == 72):
        raise ValueError("I053 translation or negative control failed")
    return dict(theorem="eqv_neg_congr", manifest=exactrat_equivalence_contract(),
                property=next(t.property for t in THEOREMS if t.theorem == "eqv_neg_congr"),
                source=source, lean_rows=rows, ordered_mapping=mapping,
                observations=valid, sign_reversed_control=control,
                domain="81 ordered pairs, doubled representation, negation only",
                candidate_only=True, vm81_mutation_authorized=False)


def integrate(folder, add, edge):
    rows = [json.loads(line) for line in (folder/"exactrat.jsonl").read_text().splitlines()]
    result = witness(rows, folder.parent/"commute.so")
    key = "translation:I053.eqv_neg_congr"
    add(key, result)
    for path in SOURCES:
        edge(key, "translation_source", "file:"+path)
    print("I053 finite negation translation: 81 preserved, 72 sign-control discrepancies")
