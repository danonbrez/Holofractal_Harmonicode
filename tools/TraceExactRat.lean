import HHS.Mathlib.Rat.Equivalence

open HHS.Mathlib.OrderRat
open HHS.Mathlib.Rat.Equivalence

-- Use the inherited proof and executable operation in the same module.
example {a b : ExactRat} (h : a.eqv b) :
    (negExactRat a).eqv (negExactRat b) := eqv_neg_congr h

def main : IO Unit := do
  for d in List.range 9 do
    for k in List.range 9 do
      let q : ExactRat := ⟨2 * (Int.ofNat k - 4), 2 * d + 2, Nat.succ_pos _⟩
      let r := negExactRat q
      IO.println s!"[{q.numerator},{q.denominator},{r.numerator},{r.denominator}]"
