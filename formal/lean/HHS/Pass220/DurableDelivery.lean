import HHS.Pass220.ExecutionAtomic

namespace HHS.Pass220.DurableDelivery
open HHS.Pass220.ExecutionAtomic

/-- Components of the VM81_EVENT_V1 key. The payload is checked separately. -/
structure Key where
  lineage : String
  consumer : String
  position : Nat
  entryHash : String
  ordinal : Nat
  kind : String
deriving DecidableEq

/-- Only the next delivery can be acknowledged. None is a reconciliation hold. -/
def consume : List Key → List Key → Option (List Key)
  | q, [] => some q
  | [], _ :: _ => none
  | k :: q, a :: tail => if a = k then consume q tail else none

theorem exact_ack_prefix (q acks rest : List Key) :
    consume q acks = some rest ↔ q = acks ++ rest := by
  induction acks generalizing q with
  | nil => simp [consume]
  | cons a tail ih =>
    cases q with
    | nil => simp [consume]
    | cons k ks =>
      by_cases h : a = k
      · subst a
        simp [consume, ih]
      · simp [consume, h, Ne.symm h]

theorem duplicate_ack_rejected (k : Key) (ks : List Key) (h : (k :: ks).Nodup) :
    consume (k :: ks) [k, k] = none := by
  have absent : k ∉ ks := (List.nodup_cons.mp h).1
  cases ks with
  | nil => simp [consume]
  | cons x xs =>
    have neq : k ≠ x := by
      intro eq
      exact absent (by simp [eq])
    simp [consume, neq]

/-- A logical inbox entry has a single canonical payload per key. -/
abbrev Inbox := Key → Option String

def deliver (i : Inbox) (k : Key) (payload : String) : Option Inbox :=
  match i k with
  | none => some (fun j => if j = k then some payload else i j)
  | some old => if old = payload then some i else none

theorem durable_effect (i j : Inbox) (k : Key) (p : String)
    (h : deliver i k p = some j) :
    j k = some p ∧ (∀ x, x ≠ k → j x = i x) := by
  cases hk : i k with
  | none =>
    simp [deliver, hk] at h
    subst j
    exact ⟨by simp, fun x hx => by simp [hx]⟩
  | some old =>
    by_cases eq : old = p
    · simp [deliver, hk, eq] at h
      subst j
      exact ⟨by rw [hk, eq], fun _ _ => rfl⟩
    · simp [deliver, hk, eq] at h

/-- Crash after the inbox write but before the ACK. Retry has no second effect. -/
theorem retry_after_effect (i j : Inbox) (k : Key) (p : String)
    (h : deliver i k p = some j) :
    deliver j k p = some j ∧ ∀ other, other ≠ p → deliver j k other = none := by
  have stored := (durable_effect i j k p h).1
  exact ⟨by simp [deliver, stored], fun other ne => by simp [deliver, stored, Ne.symm ne]⟩

/-- Any finite sequence of successful inbox operations, including retries. -/
inductive Writes : Inbox → Inbox → Prop where
  | empty (i : Inbox) : Writes i i
  | next {i j t : Inbox} {k : Key} {p : String} :
      Writes i j → deliver j k p = some t → Writes i t

theorem writes_preserve {i j : Inbox} (w : Writes i j) (k : Key) (p : String)
    (stored : i k = some p) : j k = some p := by
  induction w with
  | empty => exact stored
  | @next i j t key payload _ h ih =>
    have prev : j k = some p := ih
    obtain ⟨written, unchanged⟩ := durable_effect j t key payload h
    by_cases eq : k = key
    · subst key
      by_cases same : payload = p
      · exact written.trans (congrArg some same)
      · simp [deliver, prev, Ne.symm same] at h
    · exact (unchanged k eq).trans prev

/-- A key remains idempotent across intervening successful writes. -/
theorem retry_interleaved (i j t : Inbox) (k : Key) (p : String)
    (h : deliver i k p = some j) (w : Writes j t) :
    deliver t k p = some t ∧ ∀ other, other ≠ p → deliver t k other = none := by
  have stored := writes_preserve w k p (durable_effect i j k p h).1
  exact ⟨by simp [deliver, stored], fun other ne => by simp [deliver, stored, Ne.symm ne]⟩

/-- The verified ledger supplies the receipt plan followed by its contiguous ACKs.
    Positions may skip unrelated records. The plan order is an input from VM81. -/
structure Batch where
  tick : Attempt
  position : Nat
  entryHash : String
  plan : List Key
  acks : List Key

structure State where
  vm : View
  lineage : String
  lastPosition : Nat
  pending : List Key

def ready (s : State) (b : Batch) : Bool :=
  s.pending.isEmpty && validate s.vm b.tick &&
  decide (s.lastPosition < b.position) && !b.plan.isEmpty &&
  decide b.plan.Nodup &&
  b.plan.all (fun k => k.lineage == s.lineage && k.position == b.position &&
    k.entryHash == b.entryHash)

def advance (s : State) (b : Batch) (rest : List Key) : State :=
  ⟨commit s.vm b.tick, s.lineage, b.position, rest⟩

def replay : State → List Batch → Option State
  | s, [] => some s
  | s, b :: bs =>
    if ready s b then
      match consume b.plan b.acks with
      | none => none
      | some rest => replay (advance s b rest) bs
    else none

theorem pending_blocks_tick (s : State) (b : Batch) (bs : List Batch)
    (h : s.pending ≠ []) : replay s (b :: bs) = none := by
  have blocked : s.pending.isEmpty = false := by
    cases hs : s.pending with
    | nil => exact False.elim (h hs)
    | cons => rfl
  simp [replay, ready, blocked]

/-- Each admitted receipt consumes exactly its ordered prefix. The last receipt
    may still have pending deliveries. No ACK calls commit or changes the scope. -/
def Ordered : State → List Batch → State → Prop
  | s, [], t => s = t
  | s, b :: bs, t => ready s b = true ∧
      ∃ rest, b.plan = b.acks ++ rest ∧ Ordered (advance s b rest) bs t

theorem replay_sound (s t : State) (bs : List Batch)
    (h : replay s bs = some t) :
    Ordered s bs t ∧ t.vm = (bs.map Batch.tick).foldl commit s.vm := by
  induction bs generalizing s with
  | nil =>
    simp [replay] at h
    subst t
    exact ⟨rfl, rfl⟩
  | cons b bs ih =>
    cases hr : ready s b with
    | false => simp [replay, hr] at h
    | true =>
      cases hc : consume b.plan b.acks with
      | none => simp [replay, hr, hc] at h
      | some rest =>
        have tail : replay (advance s b rest) bs = some t := by
          simpa [replay, hr, hc] using h
        obtain ⟨ord, vm⟩ := ih (advance s b rest) tail
        exact ⟨⟨hr, rest, (exact_ack_prefix _ _ _).mp hc, ord⟩, vm⟩

theorem replay_complete (s t : State) (bs : List Batch) (h : Ordered s bs t) :
    replay s bs = some t := by
  induction bs generalizing s with
  | nil =>
    change s = t at h
    exact congrArg some h
  | cons b bs ih =>
    obtain ⟨hr, rest, eq, ord⟩ := h
    have hc := (exact_ack_prefix _ _ _).mpr eq
    simpa [replay, hr, hc] using ih (advance s b rest) ord

/-- A conservative extension of the existing atomic path, retaining its theorem. -/
def Accept_delivery_path (s : State) (bs : List Batch) (t : State) : Prop :=
  Accept_path s.vm (bs.map Batch.tick) ∧ Ordered s bs t

theorem compose_delivery (s t : State) (bs : List Batch) :
    replay s bs = some t ↔
      Accept_delivery_path s bs t ∧
      protectedFields t.vm.scope = protectedFields s.vm.scope := by
  constructor
  · intro success
    obtain ⟨ord, vm⟩ := replay_sound s t bs success
    obtain ⟨path, fields⟩ := compose s.vm (bs.map Batch.tick)
    exact ⟨⟨path, ord⟩, by rw [vm]; exact fields⟩
  · intro accepted
    exact replay_complete s t bs accepted.1.2

/-- Recovery replaces the volatile queue from the pinned history. It never
    appends reconstructed work to the old queue and never dispatches callbacks. -/
def restart (genesis : State) (history : List Batch) (_volatile : State) : Option State :=
  replay genesis history

theorem recovery_idempotent (g old : State) (bs : List Batch) :
    (restart g bs old).bind (restart g bs) = restart g bs old := by
  unfold restart
  cases replay g bs <;> rfl

theorem resume_after_ack (s : State) (b : Batch) (rest : List Key)
    (hr : ready s b = true) (hp : b.plan = b.acks ++ rest) :
    replay s [b] = some (advance s b rest) := by
  exact replay_complete s _ [b] ⟨hr, rest, hp, rfl⟩

/-- Effect committed, ACK lost. Recovery resumes the same head and the
    matching consumer can reply without a second write. The stored effect
    is an explicit hypothesis, never inferred from an ACK string. -/
theorem resume_unacknowledged (s : State) (b : Batch) (k : Key) (tail : List Key)
    (hr : ready s b = true) (hp : b.plan = b.acks ++ (k :: tail))
    (i j t : Inbox) (p : String) (effect : deliver i k p = some j) (w : Writes j t) :
    Accept_delivery_path s [b] (advance s b (k :: tail)) ∧
    (advance s b (k :: tail)).pending = k :: tail ∧ deliver t k p = some t := by
  have path := (compose_delivery s (advance s b (k :: tail)) [b]).mp
    (resume_after_ack s b (k :: tail) hr hp)
  exact ⟨path.1, rfl, (retry_interleaved i j t k p effect w).1⟩

end HHS.Pass220.DurableDelivery
