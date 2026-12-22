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

## Candidate for Lambda_OC on ordered pairs

Continuation bases are main 137c9727648016515b26c587bf82b71cca80d22a
and PR #914 at 7852b29a49c8b9019ac153e722261d81e077bb92. Same files,
commands and crosswalk pin as above. Both runs passed with the additional
block checks. This is a local construction using the coupling equation
alone. QSD facet compatibility and the cross-system relation remain UNKNOWN.

For X,Y in End(Q⁸), define L(X,Y) in End(Q¹⁶) by the block rows
[0, X] and [Yᵀ, 0]. Recover X from the upper right and Y by transposing
the lower left. Both diagonal blocks must vanish. Transpose exchanges
the two inputs exactly. Thus L is an injective linear map on ordered pairs.

With X=AB and Y=BA, take R=diag(A,Aᵀ) and C=L(B,B). Since Cᵀ=C,
block multiplication gives K=RCᵀ=L(AB,BA). These factors are synthetic.
For U=(AB+BA)/2 and V=(AB−BA)/2 the ordinary transpose split gives

- S=(K+Kᵀ)/2=L(U,U)
- N=(K−Kᵀ)/2=L(V,−V)

Consequently S+N=K and Tr(SᵀN)=0 by pairwise cancellation. For the
ordered HHS fixtures U=0 and V=P⁴. The skew matrix is 16 by 16 and
its upper-right block is the original 8 by 8 V. The same-coordinate
counterexample still holds. No multiplicative transport is asserted.

The test forms RCᵀ independently of the two source products. It checks
all block entries, doubled numerators and four times the trace using
bounded integers. Each of 4,096 fixtures rejects reversed labels,
collapsed order and diagonal contamination. One additional non-chiral
pair exercises half-integral parts and rejects omission of the lower
transpose. This totals 4,097 positive and 12,289 negative block checks.
The extra pair tests linear algebra only. No QSD source, VM81 admission,
native address mapping or verified joint adapter is claimed.
