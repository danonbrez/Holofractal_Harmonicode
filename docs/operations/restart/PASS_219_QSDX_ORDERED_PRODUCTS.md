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

## Exact channel and relative ranks

Bases are main 60035ef3bf27b0de8c0fd349d83ade168159e91a (prior C test blob
56d10479ace976c5806641a002b5495908e6e867) and PR #914 at
4666a7820b589cd39fee6ff1470f622ca51a341f. Same three files, environment
and commands as above. Both runs passed including all prior checks.

Static source coordinates for SophonticAI/Quantitative-Symbolic-Dynamics
v0.13.0 at dd7cf3b93097a829739a71d1ccae90bcc66d1f68:

- [Registry](https://github.com/SophonticAI/Quantitative-Symbolic-Dynamics/blob/dd7cf3b93097a829739a71d1ccae90bcc66d1f68/qsd/registry.py)
  fa2808e6d4485b92af573b10b7ae5df614ba7019.
- [Pointer operations](https://github.com/SophonticAI/Quantitative-Symbolic-Dynamics/blob/dd7cf3b93097a829739a71d1ccae90bcc66d1f68/qsd/pointer_action.py#L273-L320)
  a4b29be262fe9c26e01b4201eead874e0515ce29, also lines 531–533.

The local 8 by 8 bracket targets only (comm, coupling_matrix,
operator/lie_and_resolvent_q), specifically the commutator. The synthetic
reader R and writer C above target (cpl, pointer_pair,
channel/onsager_casimir_rank_q), specifically couple_pointers. Both are
16 by 16 rational matrices in the same basis. Fixed dimensions and integer
bounds are enforced by the C fixture types. Only positive bounds are valid.
The test covers neither arbitrary input conversion nor the other facets.

Let u be the all-ones vector and H the matrix of columns e_i−e_last.
For the projector J onto u-perp, rank(JKH) equals rank(HᵀKH) because
HᵀJ=Hᵀ and Hᵀ is injective on u-perp. Integer elimination on the latter
avoids projector denominators. Each row operation preserves rational rank.

In each chiral fixture K is an invertible skew signed permutation. Thus
rank(K)=16. On u-perp the kernel of JK consists precisely of multiples
of K⁻¹u, which lies in u-perp since K⁻¹ is skew. The relative rank is
therefore 15−1=14. All 4,096 cases fit a bound of 16 and exceed 15.
Substituting relative rank would incorrectly accept 15. Independent
(full, relative) controls are identity (16,15), all ones (1,0) and the
asymmetric probe (2,2). Invalid bounds and arithmetic errors stay separate
from infeasibility.

These results cover a local typed fixture. Next compare independent
foreign verdicts after source, security and license acceptance. No QSD
code was imported or run. Lambda_OC and VM81 acceptance remain pending.

## Lambda_OC source and facet audit

Main d916b8f57dcbb8fefe5b1ed514e39e714d634fc3 and PR #914
dd1cd6f80fe0668fcc8ee87cd75c763e4ec10a8f are the two bases.
This section accompanies tests/pass219/qsdx_lambda_oc_candidate.json and
tests/pass219/test_pass219_qsdx_lambda_oc.py. The JSON describes proposed
bindings. The QSD names denote target slots, with local synthetic inputs.
The map is linear on the stated ambient domain. The ordered equations
restrict the HHS fixtures only.

Run from the repository root with Python 3.10+ on Linux. For the third
command set QSD_ROOT to a directory containing the two pinned source files
from the commit above, preserving their qsd/ paths and exact bytes.

```sh
python3 -I tests/pass219/test_pass219_qsdx_ordered_products.py
python3 -I tests/pass219/test_pass219_qsdx_lambda_oc.py
python3 -I tests/pass219/test_pass219_qsdx_lambda_oc.py --source "$QSD_ROOT"
```

All three passed locally. The first replays the native fixture. The second
checks the reviewed record digest and local Git blob, including nine record
mutations and a changed source. The third independently checks the two
Git blobs and parses declarations as data. Both registered triples, their
claim flags, oracle signatures and the coupling verdict fields matched.
Six deliberately mismatched bindings failed resolution. The source check
verifies file content, not Git ancestry. The two files were fetched by
commit for this run and are excluded from the repository.

A change to the record requires review and a new digest. The first two
commands alone do not establish foreign source correspondence. No result
here enables execution, admission or equivalence. Independent foreign
execution remains subject to QSDX-R14 and R15 on the integration branch.

## HHS kernel proof of the ordered block construction

Bases are main `88fa6910c626edbcb65a2b9aaa4404017cfc157f` and PR #914
`a47ed097496970e72927e78b85aa579432bd7cab`. The existing revision 1
[candidate](../../../tests/pass219/qsdx_lambda_oc_candidate.json)
and C source pins remain unchanged. This adds an import in
`formal/lean/HHS.lean`, the [proof](../../../formal/lean/HHS/Pass219/LambdaOC.lean),
a [theorem audit](../../../tests/pass219/qsdx_lambda_oc_kernel.lean) and a
[replay script](../../../tests/pass219/replay_qsdx_lambda_oc.sh).

### What the proof establishes

`HHS.Pass219.LambdaOC` imports `HHS.Mathlib.Rat.ValueAlgebra` and works on
`ExactRatValue`. Its private scalar identities operate on values modulo
cross-product equivalence. They preserve the order of matrix factors.
For ordinary n by n matrices take the axis to be `List.finRange n`.
A Boolean tag selects one of the two copies of that axis.

| Scope | Theorems | Result |
|---|---|---|
| Arbitrary ordered pair | `recover`, `injective`, `image_iff`, `exchange`, `encode_add`, `encode_scale` | Linear embedding with inverse on precisely the matrices whose two diagonal blocks vanish. Transpose swaps X and Y. |
| Arbitrary square input | `reconstruction`, `orthogonality`, `bracket_skew` | S+N=K, Tr(SᵀN)=0 and [A,B]+[B,A]=0. |
| Doubled coordinates | `factorization`, `transport_sym`, `transport_skew` | RCᵀ=L(AB,BA). The symmetric part carries (U,U) and the skew part carries (V,−V). |
| Separate AB and BA hypotheses | `ordered_products`, `ordered_coupling`, `distinct_orders` | Bracket 2P⁴, anticommutator zero, U=0 and V=P⁴. Distinct order needs P⁴ nonzero. |
| Signed fixture | `Signed.fourth_shift`, `direct_mirror`, `mirror_direct`, `fourth_nonzero`, `no_direct_skew`, `no_order_collapse`, `signed_coupling` | The eight basis signs and four orientation signs are arbitrary. The product hypotheses follow from the weighted shifts for all 4,096 choices. |
| Signed full space | `Signed.full_space`, `Signed.outside_image` | KᵀK=I₁₆. Both factors lie in the image but I₁₆ cannot be encoded. The image is not closed under ordinary multiplication. |

### Scoped QSDX-R8 correspondence

Static comparison only, at the same QSD v0.13.0 commit as the candidate.
[EpochII.lean](https://github.com/SophonticAI/Quantitative-Symbolic-Dynamics/blob/dd7cf3b93097a829739a71d1ccae90bcc66d1f68/lean/QSD/EpochII.lean)
has blob `5325034b7366c4ab1ed020e44ab99101c7f83191` and imports
`QSD.Carriers` (blob `9b4214744a3ed1234e44991e51607f37e1e42e3d`).
Its Lean pin is 4.32.2 (toolchain blob `0ec5999cc044e45c8e7c613fc6830e018b47d595`).

| Registry law | QSD.EpochII statement | Independent HHS statement |
|---|---|---|
| cpl / bilinear_coupling | onsager_casimir_split_universal | reconstruction |
| cpl / bilinear_coupling | sym_skew_frobenius_orthogonal_universal | orthogonality via trace of SᵀN |
| comm / noncommutativity | lieBracket_skew_universal | bracket_skew |

These are partial law correspondences. Neither the translation from QRat
to ExactRatValue nor the QSD proof build is verified. Relative rank 14
remains native test evidence. The C and Lean constructions are separate
implementations, with no claim of compiler equivalence or VM81 admission.

### Replay

From the repository root on Linux with Bash and the pinned Lean 4.34.0
(commit `293d5d0c0c3f3dded4688b3ccd6a33939ac5102b`), run

```sh
bash tests/pass219/replay_qsdx_lambda_oc.sh
python3 -I tests/pass219/test_pass219_qsdx_ordered_products.py
python3 -I tests/pass219/test_pass219_qsdx_lambda_oc.py
```

The local HHS build, leanchecker, native replay and record checks passed.
The audit found 24 distinct theorems with dependencies limited to propext
and Quot.sound. Temporary mutations exercise the lower transpose, mirror
sign, duplicate theorem, definition substitution and unapproved axiom.
Foreign execution, release credit and joint acceptance remain open.
