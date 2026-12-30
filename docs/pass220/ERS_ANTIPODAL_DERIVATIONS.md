# ERS antipodal derivations in Lane 5

Owner-supplied derivations, 2026-12-29. Candidate inspection only. Base
`e9449134ed9dcabd74214d10f54654a12ae1f7cb`, branch `codex/lane5-ers-antipodal-graph`, target main.

[Repository graph](../../REPOSITORY_INDEX.md) · [Dyadic and quartic basis](../pass191/HHS_DYADIC_QUARTIC_PHASE_LATTICE_AND_HARMONICODE_EXPLANATORY_ESSAYS.md) · [Exact witnesses](../../hhs_runtime/pass220/ers_antipodal_derivations.py) · [Hydration](../../hhs_backend/runtime/hhs_pass219_lane5_repository_hydration_knowledge_graph_1_69.py) · [Tests](../../tests/pass219/test_pass219_lane5_repository_hydration_knowledge_graph_1_69.py)

Search the hydrated database for `build_ers_radial_witness` and follow outgoing
`REFERENCES_DERIVATION` neighbors. Each edge records a direct syntactic reference,
zero-based lexical order, line and source file Hash216. Discovery does not execute
the module. Conditional calls do not imply execution. The existing declaration
edges bind all ten constructors to source. No new operation registry or receipt path.

```python
from fractions import Fraction
from hhs_runtime.pass220.ers_antipodal_derivations import build_ers_radial_witness

w = build_ers_radial_witness(1, Fraction(3, 2))
assert w["turns_and_slots"] == (Fraction(1, 54), {72: None, 216: 4, 5184: 96})
```

## Domains and proof obligations

- Positive rational scale L gives areas (L, 2/L) with fixed exterior area 4.
  Plane norms squared are (4L, 4)/(1+L), with product 8/(1+alpha)
  for alpha=(L+1/L)/2. These are separate coordinates. Geometric containment
  needs an orientation constraint. Squaring the Joukowsky channels at radius
  squared 2 yields (9/8, 1/8), using the Lo Shu values (9, 8, 1).
- Independently, s=y²>0. On x=−y the exponent is E=(s−1)/(4s³).
  The exact certificate 1/27−E=(2s−3)²(s+3)/(108s³) is nonnegative
  with equality only at s=3/2. This rational squared radius has irrational
  linear radius. The interior exponent is unbounded below.
- On the negative real base, principal power phase is E/2 turns, excluding
  the prefactor’s half-turn. The positive base has no power phase.
  Preserve winding separately. A slot exists iff size times turns is integral.
  At the maximum, 4/216 and 96/5184 are equal fractions of a turn.
  These indices do not designate Hash216 receipts or VM81 operations.
- At y=±2^(−n), n≥1, E=−2^(4n−2)(2^(2n)−1) is even.
  Store signed amplitude as sign and binary exponent n(−E−1).
- For nonzero rational x,y, interpret the input as three simultaneous
  predicates F=1, F=M and x+y=0. Euclidean M=x⁴ mod (4y⁴) becomes y⁴
  on the antidiagonal. Then y⁴=1, E=0, F=−x, leaving only (−1,1).
  This eliminates fractional powers for the conjunction alone.
- Factoring (y−1)(y+1)/4 gives consecutive integer factors for odd integer y.
  Their product is even. No general quadratic reciprocity sign rule, operator
  anticommutation, or geometric curvature equation follows from E alone.

## Restart

Run `python -m pytest -q tests/pass219/test_pass219_lane5_repository_hydration_knowledge_graph_1_69.py`.
Local selected-source result on Python 3.12 was 11 passed including SQLite
reopen, deterministic projection, missing reference rejection and off-grid checks.
The snapshot is a test fixture. Full-tree indexing, baseline suites, live receipt
evidence and production integration remain unverified. Generated artifacts remain
owned by the repository index workflow. No canonical mutation or deployment.
