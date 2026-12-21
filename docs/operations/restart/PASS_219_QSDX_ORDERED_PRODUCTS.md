# Pass 219 local ordered products

Target main at f40b2aa550377dfcdad668f18508ebf95bce4df7 and PR #914 at
c2bdee8c59c4ee43fdd178c00c6d60bb1b4ceeca. Source QSDX-R7 is in
[the pinned crosswalk](https://github.com/danonbrez/Holofractal_Harmonicode/blob/c2bdee8c59c4ee43fdd178c00c6d60bb1b4ceeca/contracts/pass219/HHS_LANE5_QSD_FOREIGN_SYMBOLIC_WITNESS_CROSSWALK_CONTRACT_V1.json)
(blob a0e0b024f743d70065a446d29b1f8fd917fbde8d).

This record and the two test files below are the entire change. Run from the
repository root with Python 3 and GCC (tested with 14.2.0 on Linux).

```sh
python3 tests/pass219/test_pass219_qsdx_ordered_products.py
cc -std=c11 -DNDEBUG -fsanitize=undefined -fno-sanitize-recover=all tests/pass219/test_pass219_qsdx_ordered_products.c -o /tmp/ordered
/tmp/ordered
```

Both runs passed locally. The 256 diagonal sign changes and 16 orientations
give 4,096 parameter combinations, including repeated representations.
Each rejects swapped products, collapsed order, substitution of P² for P⁴
and a vacuous zero triple (16,384 negative controls).

## Exact construction

In End(Q⁸), let P advance the basis cyclically by one. Let A assign signs
to the first four coordinates and opposite signs to their antipodes.
Let B send each basis vector to its antipode with the negative of the
starting sign. Conjugate all three by the same diagonal sign change.
The four-step shift reverses the sign assigned by A. Consequently AB=P⁴
and BA=−P⁴. The commutator doubles P⁴ and the anticommutator vanishes.
The fixture checks exact halves in this order without changing xy/yx.

N_local=P⁴ has equal nonzero entries at (0,4) and (4,0). A transpose-skew
matrix has opposite entries. This refutes a direct same-coordinate
identification in this fixture. It leaves other typed mappings UNKNOWN.

This is standalone candidate evidence only. No product is routed through
VM81, no foreign implementation runs, and no requirement changes status.
A joint claim still needs the source and facet bindings, native guards,
independent executions and equation witnesses specified for Lambda_OC.
