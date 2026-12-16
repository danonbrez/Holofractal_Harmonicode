import Std

namespace HHS.Pass220.CourseERSComposition

/-- Distinct syntax roles, not commutative scalar multiplication. -/
inductive Role where
  | x | y | z | w | xy | yx | zw | wz
  deriving Repr, DecidableEq

abbrev Term := Role × Int

def roleCode : Role → Nat
  | .x => 0 | .y => 1 | .z => 2 | .w => 3
  | .xy => 4 | .yx => 5 | .zw => 6 | .wz => 7

/-- Source-specialized M005 syntax, independently encoded from the course. -/
def sourceText : String :=
  "List(\n  List((x*y), x+y, (y*x)),\n  List((x*y)-(z*w), x+y-z-w+(x*y)+(y*x)-(z*w)-(w*z), (w*z)-(y*x)),\n  List((w*z), z+w, (z*w))\n)"

def tensor : List (List Term) :=
  [[(.xy, 1)], [(.x, 1), (.y, 1)], [(.yx, 1)],
   [(.xy, 1), (.zw, -1)],
   [(.x, 1), (.y, 1), (.z, -1), (.w, -1),
    (.xy, 1), (.yx, 1), (.zw, -1), (.wz, -1)],
   [(.wz, 1), (.yx, -1)],
   [(.wz, 1)], [(.z, 1), (.w, 1)], [(.zw, 1)]]

/-- Formal additive coefficients under the inherited opposition and
    ordered-product unit relations. These do not evaluate x or z as scalars. -/
def xCoeff : Role → Int
  | .x => 1 | .y => -1 | _ => 0

def zCoeff : Role → Int
  | .z => 1 | .w => -1 | _ => 0

def unitCoeff : Role → Int
  | .xy => 1 | .yx => -1 | .zw => 1 | .wz => -1 | _ => 0

def evaluate (f : Role → Int) (cell : List Term) : Int :=
  cell.foldl (fun acc t => acc + t.2 * f t.1) 0

def coefficients (cell : List Term) : Int × Int × Int :=
  (evaluate xCoeff cell, evaluate zCoeff cell, evaluate unitCoeff cell)

theorem ordered_product_roles_distinct :
    Role.xy ≠ Role.yx ∧ Role.zw ≠ Role.wz := by decide

theorem nine_cells : tensor.length = 9 := by decide

theorem twenty_ordered_terms : (tensor.map List.length).sum = 20 := by decide

theorem cell_term_counts :
    tensor.map List.length = [1,2,1,2,8,2,1,2,1] := by decide

theorem formal_coefficients :
    tensor.map coefficients =
      [(0,0,1),(0,0,0),(0,0,-1),
       (0,0,0),(0,0,0),(0,0,0),
       (0,0,-1),(0,0,0),(0,0,1)] := by decide

theorem normalized_ledger :
    tensor.map (evaluate unitCoeff) = [1,0,-1,0,0,0,-1,0,1] := by decide

/-- Export the independently calculated logical terms and coefficients.
    Repeating this phase-independent statement for the 81 origin labels
    permits comparison with each native origin; this does not prove
    structural phase hydration, VM81 admission, or persistence in Lean. -/
def run (args : List String) : IO Unit := do
  match args with
  | [sourcePath, outPath] =>
    let source ← IO.FS.readFile sourcePath
    if source != sourceText then
      throw (IO.userError "M005 source identity mismatch")
    let mut rows : Array String := #[]
    for origin in [:81] do
      let mut cellNo : Nat := 0
      for cell in tensor do
        let mut termNo : Nat := 0
        for (role, sign) in cell do
          rows := rows.push s!"term {origin} {cellNo} {termNo} {roleCode role} {sign}"
          termNo := termNo + 1
        let (a,b,c) := coefficients cell
        let valid : Nat := if a == 0 && b == 0 then 1 else 0
        let projected : Int := if valid == 1 then c else 0
        rows := rows.push s!"cell {origin} {cellNo} {a} {b} {c} {projected} {valid}"
        cellNo := cellNo + 1
    IO.FS.writeFile outPath (String.intercalate "\n" rows.toList ++ "\n")
  | _ => throw (IO.userError "usage: CourseERSComposition SOURCE WITNESS")

end HHS.Pass220.CourseERSComposition

def main (args : List String) : IO Unit :=
  HHS.Pass220.CourseERSComposition.run args
