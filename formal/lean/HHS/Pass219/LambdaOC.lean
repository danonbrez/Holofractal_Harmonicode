import HHS.Mathlib.Rat.ValueAlgebra

/-! Pass 219, QSDX-R7/R8. An HHS-only proof of the ordered block candidate.
    The domain is the rational value quotient. No stored pairs, operand
    addresses, or VM81 decisions are identified by these equations. -/

namespace HHS.Pass219.LambdaOC

open HHS.Mathlib.OrderRat HHS.Mathlib.Rat.Equivalence HHS.Mathlib.Rat.Congruence
open HHS.Mathlib.Rat.Value HHS.Mathlib.Rat.ValueLaws HHS.Mathlib.Rat.ValueAlgebra

abbrev Q := ExactRatValue
abbrev Matrix (ι : Type) := ι → ι → Q

/- Scalar operations are private to this proof. In particular, commuting
   two rational values in one cell does not exchange matrix operands. -/
private theorem addSwap (x y : Q) : x + y = y + x := by
  refine Quotient.inductionOn₂ x y ?_
  intro a b
  apply ExactRatValue.ofPair_eq_of_eqv (a := addExactRat a b) (b := addExactRat b a)
  simp only [ExactRat.eqv, addExactRat, Int.add_comm, Nat.mul_comm]

private theorem mulSwap (x y : Q) : x * y = y * x := by
  refine Quotient.inductionOn₂ x y ?_
  intro a b
  apply ExactRatValue.ofPair_eq_of_eqv (a := mulExactRat a b) (b := mulExactRat b a)
  simp only [ExactRat.eqv, mulExactRat, Int.mul_comm, Nat.mul_comm]

private theorem assoc (x y z : Q) : (x + y) + z = x + (y + z) :=
  value_add_assoc x y z

private theorem distribute (x y z : Q) : x * (y + z) = x * y + x * z :=
  value_left_distrib x y z

private theorem cancel (x y : Q) (h : x + y = 0) : y = -x := by
  have eq := congrArg (fun t : Q => -x + t) h
  simpa only [← assoc, value_neg_add, value_zero_add, value_add_zero] using eq

private theorem negZero : -(0 : Q) = 0 := (cancel 0 0 (value_add_zero 0)).symm
private theorem negNeg (x : Q) : -(-x) = x := (cancel (-x) x (value_neg_add x)).symm

private theorem mulZero (x : Q) : x * 0 = 0 := by
  refine Quotient.inductionOn x ?_
  intro a
  apply ExactRatValue.ofPair_eq_of_eqv (a := mulExactRat a zeroPair) (b := zeroPair)
  simp [ExactRat.eqv, mulExactRat, zeroPair]

private theorem zeroMul (x : Q) : 0 * x = 0 := (mulSwap 0 x).trans (mulZero x)

private theorem mulNeg (x y : Q) : x * (-y) = -(x * y) := by
  apply cancel
  rw [← distribute, value_add_neg, mulZero]

private theorem shuffle (w x y z : Q) : (w + x) + (y + z) = (w + y) + (x + z) := by
  rw [assoc, ← assoc x, addSwap x y, assoc y, ← assoc]

def half : Q := ExactRatValue.ofPair half12

private theorem halves : half + half = (1 : Q) := by
  apply ExactRatValue.ofPair_eq_of_eqv (a := addExactRat half12 half12) (b := onePair)
  simp [ExactRat.eqv, addExactRat, half12, onePair]

private theorem halveDouble (x : Q) : half * (x + x) = x := by
  rw [distribute, mulSwap half x, ← distribute, halves, value_mul_one]

private theorem selfOpposite (x : Q) (h : x = -x) : x = 0 := by
  have hx : x + x = 0 := (congrArg (fun y => x + y) h).trans (value_add_neg x)
  rw [← halveDouble x, hx, mulZero]

def mean (x y : Q) : Q := half * (x + y)
def twist (x y : Q) : Q := half * (x + -y)

private theorem meanSwap (x y : Q) : mean y x = mean x y := by
  unfold mean
  rw [addSwap y x]

private theorem twistSwap (x y : Q) : twist y x = -twist x y := by
  apply cancel
  unfold twist
  rw [← distribute, addSwap y (-x), shuffle, value_add_neg, value_neg_add,
      value_zero_add, mulZero]

private theorem recombine (x y : Q) : mean x y + twist x y = x := by
  unfold mean twist
  rw [← distribute, shuffle, value_add_neg, value_add_zero, halveDouble]

variable {ι : Type}

def zero : Matrix ι := fun _ _ => 0
def opposite (X : Matrix ι) : Matrix ι := fun i j => -X i j
def plus (X Y : Matrix ι) : Matrix ι := fun i j => X i j + Y i j
def scale (s : Q) (X : Matrix ι) : Matrix ι := fun i j => s * X i j
def transpose (K : Matrix ι) : Matrix ι := fun i j => K j i
def symPart (K : Matrix ι) : Matrix ι := fun i j => mean (K i j) (K j i)
def skewPart (K : Matrix ι) : Matrix ι := fun i j => twist (K i j) (K j i)

theorem reconstruction (K : Matrix ι) : plus (symPart K) (skewPart K) = K := by
  funext i j
  exact recombine (K i j) (K j i)

/-- Both tag and coordinate are retained. False is the first summand. -/
abbrev Block (ι : Type) := Matrix (Bool × ι)

def encode (X Y : Matrix ι) : Block ι
  | (false, i), (true, j) => X i j
  | (true, i), (false, j) => Y j i
  | _, _ => 0

def decode (K : Block ι) : Matrix ι × Matrix ι :=
  (fun i j => K (false, i) (true, j), fun i j => K (true, j) (false, i))

theorem recover (X Y : Matrix ι) : decode (encode X Y) = (X, Y) := rfl

theorem injective {X Y U V : Matrix ι} (h : encode X Y = encode U V) :
    X = U ∧ Y = V := by
  have e := congrArg decode h
  rw [recover, recover] at e
  exact Prod.mk.inj e

/-- Reject contamination anywhere in either square diagonal block. -/
theorem image_iff (K : Block ι) :
    encode (decode K).1 (decode K).2 = K ↔ ∀ b i j, K (b, i) (b, j) = 0 := by
  constructor
  · intro h b i j
    have e := congrFun (congrFun h (b, i)) (b, j)
    cases b <;> exact e.symm
  · intro h
    funext ⟨b, i⟩ ⟨c, j⟩
    cases b <;> cases c <;> simp [encode, decode, h]

theorem exchange (X Y : Matrix ι) : transpose (encode X Y) = encode Y X := by
  funext ⟨b, i⟩ ⟨c, j⟩
  cases b <;> cases c <;> rfl

theorem encode_add (X Y U V : Matrix ι) :
    encode (plus X U) (plus Y V) = plus (encode X Y) (encode U V) := by
  funext ⟨b, i⟩ ⟨c, j⟩
  cases b <;> cases c <;> simp [encode, plus, value_add_zero]

theorem encode_scale (s : Q) (X Y : Matrix ι) :
    encode (scale s X) (scale s Y) = scale s (encode X Y) := by
  funext ⟨b, i⟩ ⟨c, j⟩
  cases b <;> cases c <;> simp [encode, scale, mulZero]

def localS (X Y : Matrix ι) : Matrix ι := fun i j => mean (X i j) (Y i j)
def localN (X Y : Matrix ι) : Matrix ι := fun i j => twist (X i j) (Y i j)

theorem transport_sym (X Y : Matrix ι) :
    symPart (encode X Y) = encode (localS X Y) (localS X Y) := by
  funext ⟨b, i⟩ ⟨c, j⟩
  cases b <;> cases c
  · exact (show mean 0 0 = 0 by simp [mean, value_add_zero, mulZero])
  · rfl
  · exact meanSwap (X j i) (Y j i)
  · exact (show mean 0 0 = 0 by simp [mean, value_add_zero, mulZero])

theorem transport_skew (X Y : Matrix ι) :
    skewPart (encode X Y) = encode (localN X Y) (opposite (localN X Y)) := by
  funext ⟨b, i⟩ ⟨c, j⟩
  cases b <;> cases c
  · exact (show twist 0 0 = 0 by simp [twist, value_add_neg, mulZero])
  · rfl
  · exact twistSwap (X j i) (Y j i)
  · exact (show twist 0 0 = 0 by simp [twist, value_add_neg, mulZero])

/-- Sum over the declared coordinates in order. A square of dimension n
    uses List.finRange n. The laws below even allow a repeated index. -/
def total (axis : List ι) (f : ι → Q) : Q :=
  axis.foldr (fun i acc => f i + acc) 0

private theorem total_zero (axis : List ι) : total axis (fun _ => 0) = 0 := by
  induction axis with
  | nil => rfl
  | cons _ _ ih => exact (value_zero_add _).trans ih

private theorem total_add (axis : List ι) (f g : ι → Q) :
    total axis (fun i => f i + g i) = total axis f + total axis g := by
  induction axis with
  | nil => exact (value_add_zero 0).symm
  | cons i rest ih =>
    change (f i + g i) + total rest _ = (f i + total rest f) + (g i + total rest g)
    rw [ih, shuffle]

private theorem total_swap (rows cols : List ι) (f : ι → ι → Q) :
    total rows (fun i => total cols (f i)) =
      total cols (fun j => total rows (fun i => f i j)) := by
  induction rows with
  | nil => exact (total_zero cols).symm
  | cons i rest ih =>
    change total cols (f i) + total rest _ =
      total cols (fun j => f i j + total rest (fun k => f k j))
    rw [ih, total_add]

def product (axis : List ι) (A B : Matrix ι) : Matrix ι :=
  fun i j => total axis (fun k => A i k * B k j)

def trace (axis : List ι) (A : Matrix ι) : Q := total axis (fun i => A i i)

/-- The diagonal sum of SᵀN vanishes for every square K, even outside the image. -/
theorem orthogonality (axis : List ι) (K : Matrix ι) :
    trace axis (product axis (transpose (symPart K)) (skewPart K)) = 0 := by
  let f := fun i j => symPart K j i * skewPart K j i
  have pair (i j) : f i j + f j i = 0 := by
    dsimp [f, symPart, skewPart]
    rw [meanSwap (K j i), twistSwap (K j i), mulNeg, value_add_neg]
  let t := total axis (fun i => total axis (f i))
  have twice : t + t = 0 := by
    calc
      _ = t + total axis (fun i => total axis (fun j => f j i)) :=
        congrArg (fun z => t + z) (total_swap axis axis f)
      _ = 0 := by
        unfold t
        rw [← total_add]
        simp only [← total_add, pair, total_zero]
  exact selfOpposite t (cancel t t twice)

def doubled (axis : List ι) : List (Bool × ι) :=
  axis.map (Prod.mk false) ++ axis.map (Prod.mk true)

private theorem total_doubled (axis : List ι) (f : Bool × ι → Q) :
    total (doubled axis) f =
      total axis (fun i => f (false, i)) + total axis (fun i => f (true, i)) := by
  have append (a b : List (Bool × ι)) :
      total (a ++ b) f = total a f + total b f := by
    induction a with
    | nil => exact (value_zero_add _).symm
    | cons i rest ih =>
      change f i + total (rest ++ b) f = (f i + total rest f) + total b f
      rw [ih, assoc]
  rw [doubled, append]
  simp only [total, List.foldr_map]

def reader (A : Matrix ι) : Block ι
  | (false, i), (false, j) => A i j
  | (true, i), (true, j) => A j i
  | _, _ => 0

def writer (B : Matrix ι) : Block ι := encode B B

/-- Form R Cᵀ from the two factors before reducing either product. -/
theorem factorization (axis : List ι) (A B : Matrix ι) :
    product (doubled axis) (reader A) (transpose (writer B)) =
      encode (product axis A B) (product axis B A) := by
  funext ⟨b, i⟩ ⟨c, j⟩
  cases b <;> cases c <;>
    simp only [product, total_doubled, reader, transpose, writer, encode,
               mulZero, zeroMul, total_zero, value_zero_add, value_add_zero]
  apply congrArg (total axis)
  funext k
  exact mulSwap (A k i) (B j k)

def bracket (axis : List ι) (A B : Matrix ι) : Matrix ι :=
  plus (product axis A B) (opposite (product axis B A))

theorem bracket_skew (axis : List ι) (A B : Matrix ι) :
    plus (bracket axis A B) (bracket axis B A) = zero := by
  funext i j
  let x := product axis A B i j
  let y := product axis B A i j
  change (x + -y) + (y + -x) = 0
  rw [addSwap y (-x), shuffle, value_add_neg, value_neg_add, value_zero_add]

def fourth (axis : List ι) (P : Matrix ι) : Matrix ι :=
  let square := product axis P P
  product axis square square

/-- Ordered guards are separate hypotheses. They are not inferred from a zero sum. -/
theorem ordered_products (axis : List ι) (A B P : Matrix ι)
    (ab : product axis A B = fourth axis P)
    (ba : product axis B A = opposite (fourth axis P)) :
    bracket axis A B = plus (fourth axis P) (fourth axis P) ∧
    plus (product axis A B) (product axis B A) = zero ∧
    localS (product axis A B) (product axis B A) = zero ∧
    localN (product axis A B) (product axis B A) = fourth axis P := by
  unfold bracket
  rw [ab, ba]
  refine ⟨?_, ?_, ?_, ?_⟩ <;> funext i j <;>
    simp only [plus, opposite, zero, localS, localN, mean, twist,
               value_add_neg, negNeg, mulZero, halveDouble]

/-- A doubled skew block has the intended upper right entry and a
    negative transposed lower left entry. Both orders are recoverable. -/
theorem ordered_coupling (axis : List ι) (A B P : Matrix ι)
    (ab : product axis A B = fourth axis P)
    (ba : product axis B A = opposite (fourth axis P)) :
    let K := product (doubled axis) (reader A) (transpose (writer B))
    decode K = (product axis A B, product axis B A) ∧
    symPart K = zero ∧
    skewPart K = encode (fourth axis P) (opposite (fourth axis P)) ∧
    trace (doubled axis) (product (doubled axis) (transpose (symPart K)) (skewPart K)) = 0 := by
  obtain ⟨_, _, hs, hn⟩ := ordered_products axis A B P ab ba
  refine ⟨?_, ?_, ?_, orthogonality _ _⟩
  · rw [factorization, recover]
  · rw [factorization, transport_sym, hs]
    funext ⟨b, i⟩ ⟨c, j⟩
    cases b <;> cases c <;> rfl
  · rw [factorization, transport_skew, hn]

theorem distinct_orders (axis : List ι) (A B P : Matrix ι)
    (ab : product axis A B = fourth axis P)
    (ba : product axis B A = opposite (fourth axis P))
    (nz : fourth axis P ≠ zero) :
    product axis A B ≠ product axis B A ∧
    encode (product axis A B) (product axis B A) ≠ encode (product axis B A) (product axis A B) := by
  have diff : product axis A B ≠ product axis B A := by
    rw [ab, ba]
    intro eq
    apply nz
    funext i j
    exact selfOpposite _ (congrFun (congrFun eq i) j)
  exact ⟨diff, fun eq => diff (injective eq).1⟩

/- The concrete signed shift family in test_pass219_qsdx_ordered_products.c.
   One Boolean for each sign makes both choices explicit, without enumerating
   the 256 × 16 inputs in the proof. -/
namespace Signed

private theorem single [DecidableEq ι] (axis : List ι) (d : ι) (f : ι → Q)
    (nodup : axis.Nodup) :
    total axis (fun k => if k = d then f k else 0) = if d ∈ axis then f d else 0 := by
  induction axis with
  | nil => simp [total]
  | cons i rest ih =>
    obtain ⟨absent, tail⟩ := List.nodup_cons.mp nodup
    change (if i = d then f i else 0) + total rest _ = _
    rw [ih tail]
    by_cases h : i = d
    · subst i
      simp [absent, value_add_zero]
    · simp [h, Ne.symm h, value_zero_add]

def weighted {n : Nat} (dest : Fin n → Fin n) (weight : Fin n → Q) : Matrix (Fin n) :=
  fun i j => if i = dest j then weight j else 0

private theorem compose {n : Nat} (f g : Fin n → Fin n) (a b : Fin n → Q) :
    product (List.finRange n) (weighted f a) (weighted g b) =
      weighted (fun j => f (g j)) (fun j => a (g j) * b j) := by
  funext i j
  unfold product
  have col (k) : weighted f a i k * weighted g b k j =
      if k = g j then weighted f a i k * b j else 0 := by
    by_cases h : k = g j <;> simp [weighted, h, mulZero]
  simp only [col]
  rw [single _ _ _ (List.nodup_finRange n), ite_eq_left (List.mem_finRange _)]
  by_cases h : i = f (g j) <;> simp [weighted, h, zeroMul]

abbrev Basis := Fin 8 → Bool
abbrev Orientation := Fin 4 → Bool
def axis := List.finRange 8
def sign (b : Bool) : Q := if b then -1 else 1
def phase (o : Orientation) (i : Fin 8) : Bool :=
  o ⟨i.val % 4, Nat.mod_lt _ (by decide)⟩ ^^ decide (4 ≤ i.val)

def shift (s : Basis) (d : Fin 8) : Matrix (Fin 8) :=
  weighted (fun i => i + d) (fun i => sign (s i) * sign (s (i + d)))

def direct (o : Orientation) : Matrix (Fin 8) :=
  weighted id (fun i => sign (phase o i))

def mirror (s : Basis) (o : Orientation) : Matrix (Fin 8) :=
  weighted (fun i => i + 4)
    (fun i => -sign (phase o i) * sign (s i) * sign (s (i + 4)))

private theorem negMul (x y : Q) : (-x) * y = -(x * y) := by
  rw [mulSwap, mulNeg, mulSwap y x]

private theorem squareShift (s : Basis) (d : Fin 8) :
    product axis (shift s d) (shift s d) = shift s (d + d) := by
  have step : ∀ i k : Fin 8, i + k + k = i + (k + k) := by decide
  unfold axis shift
  rw [compose]
  simp only [step]
  apply congrArg (weighted _)
  funext i
  cases s (i + d) <;> simp [sign, negMul, mulNeg, negNeg, value_mul_one, value_one_mul] <;>
    exact mulSwap _ _

theorem fourth_shift (s : Basis) : fourth axis (shift s 1) = shift s 4 := by
  simp only [fourth, squareShift]
  rfl

private theorem phaseFlip (o : Orientation) (i : Fin 8) : phase o (i + 4) = !phase o i := by
  have mod4 : ∀ j : Fin 8, (j + 4).val % 4 = j.val % 4 := by decide
  have flip : ∀ j : Fin 8, decide (4 ≤ (j + 4).val) = !decide (4 ≤ j.val) := by decide
  simp only [phase, flip, Bool.xor_not, mod4]

theorem direct_mirror (s : Basis) (o : Orientation) :
    product axis (direct o) (mirror s o) = fourth axis (shift s 1) := by
  rw [fourth_shift]
  unfold direct mirror axis shift
  rw [compose]
  apply congrArg (weighted _)
  funext i
  rw [phaseFlip]
  cases phase o i <;> simp [sign, negMul, negNeg, value_one_mul]

theorem mirror_direct (s : Basis) (o : Orientation) :
    product axis (mirror s o) (direct o) = opposite (fourth axis (shift s 1)) := by
  rw [fourth_shift]
  unfold direct mirror axis shift
  rw [compose]
  funext i j
  by_cases h : i = j + 4
  · cases hp : phase o j <;> simp [weighted, h, hp, opposite, sign, negMul, mulNeg,
      negNeg, value_one_mul, value_mul_one]
  · simp [weighted, h, opposite, negZero]

private theorem unitNonzero : (1 : Q) ≠ 0 := by
  intro h
  have eq := (ExactRatValue.ofPair_eq_iff_eqv onePair zeroPair).mp h
  simp [ExactRat.eqv, onePair, zeroPair] at eq

private theorem signPairNonzero (a b : Bool) : sign a * sign b ≠ 0 := by
  have negUnit : -(1 : Q) ≠ 0 := by
    intro h
    apply unitNonzero
    rw [← negNeg (1 : Q), h, negZero]
  cases a <;> cases b <;>
    simp [sign, negMul, mulNeg, negNeg, value_one_mul, unitNonzero, negUnit]

theorem fourth_nonzero (s : Basis) : fourth axis (shift s 1) ≠ zero := by
  rw [fourth_shift]
  intro eq
  have entry := congrFun (congrFun eq 4) 0
  exact signPairNonzero (s 0) (s 4) entry

/-- Transpose in the original eight coordinates cannot implement the
    required sign reversal. This is why the extra block tag matters. -/
theorem no_direct_skew (s : Basis) :
    transpose (fourth axis (shift s 1)) ≠ opposite (fourth axis (shift s 1)) := by
  rw [fourth_shift]
  intro eq
  have entry := congrFun (congrFun eq 0) 4
  change sign (s 0) * sign (s 4) = -(sign (s 4) * sign (s 0)) at entry
  rw [mulSwap (sign (s 4))] at entry
  exact signPairNonzero _ _ (selfOpposite _ entry)

theorem no_order_collapse (s : Basis) (o : Orientation) :
    product axis (direct o) (mirror s o) ≠ product axis (mirror s o) (direct o) :=
  (distinct_orders axis _ _ _ (direct_mirror s o) (mirror_direct s o) (fourth_nonzero s)).1

/-- Closed form of the actual doubled product for the signed family. -/
theorem signed_coupling (s : Basis) (o : Orientation) :
    let K := product (doubled axis) (reader (direct o)) (transpose (writer (mirror s o)))
    symPart K = zero ∧ skewPart K = encode (shift s 4) (opposite (shift s 4)) ∧
    trace (doubled axis) (product (doubled axis) (transpose (symPart K)) (skewPart K)) = 0 := by
  have h := (ordered_coupling axis _ _ _ (direct_mirror s o) (mirror_direct s o)).2
  rw [fourth_shift] at h
  exact h

/-- Coordinate identity. -/
def eye {α : Type} [DecidableEq α] : Matrix α := fun i j => if i = j then 1 else 0

private theorem involution (s : Basis) :
    product axis (shift s 4) (shift s 4) = eye := by
  rw [squareShift]
  change shift s 0 = eye
  funext i j
  by_cases h : i = j
  · cases hs : s j <;> simp [shift, weighted, eye, h, hs, sign, negMul, mulNeg,
      value_one_mul, negNeg]
  · simp [shift, weighted, eye, h]

private theorem symmetricShift (s : Basis) (i j : Fin 8) :
    shift s 4 j i = shift s 4 i j := by
  have flip : ∀ a : Fin 8, a + 4 + 4 = a := by decide
  by_cases h : j = i + 4
  · subst j
    simp only [shift, weighted, flip, ite_true]
    exact mulSwap _ _
  · have rev : i ≠ j + 4 := by
      intro e
      apply h
      rw [e, flip]
    simp [shift, weighted, h, rev]

/-- The transpose is a left inverse of the 16-coordinate coupling.
    This tests full space, without projecting out the common direction. -/
theorem full_space (s : Basis) (o : Orientation) :
    let K := product (doubled axis) (reader (direct o)) (transpose (writer (mirror s o)))
    product (doubled axis) (transpose K) K = eye := by
  dsimp only
  rw [factorization, direct_mirror, mirror_direct, fourth_shift]
  funext ⟨b, i⟩ ⟨c, j⟩
  have sq := congrFun (congrFun (involution s) i) j
  change total axis (fun k => shift s 4 i k * shift s 4 k j) = eye i j at sq
  cases b <;> cases c <;>
    simp only [product, total_doubled, transpose, encode, opposite, mulZero, zeroMul,
               total_zero, value_add_zero, value_zero_add, negMul, mulNeg, negNeg, negZero]
  · simp only [symmetricShift s _ j, sq, eye, Prod.mk.injEq, true_and]
  · simp [eye]
  · simp [eye]
  · simp only [symmetricShift s i, sq, eye, Prod.mk.injEq, true_and]

/-- Both K and Kᵀ are in the image by factorization and exchange, but
    their product is not. Linearity cannot license product transport. -/
theorem outside_image (s : Basis) (o : Orientation) (X Y : Matrix (Fin 8)) :
    let K := product (doubled axis) (reader (direct o)) (transpose (writer (mirror s o)))
    product (doubled axis) (transpose K) K ≠ encode X Y := by
  have inv := full_space s o
  dsimp only at inv ⊢
  rw [inv]
  intro h
  have entry := congrFun (congrFun h (false, 0)) (false, 0)
  apply unitNonzero
  simpa [eye, encode] using entry

end Signed
end HHS.Pass219.LambdaOC
