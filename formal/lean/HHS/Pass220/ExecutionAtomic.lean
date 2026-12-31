import HHS.Pass220.AgentScopeBoundary

namespace HHS.Pass220.ExecutionAtomic
open HHS.Pass220.AgentScopeBoundary

-- A candidate is private. The durable state is the only recovery authority.
structure View where
  scope : Scope
  step : Nat
  receipt : String

structure Attempt where
  admission : Admission
  bound : Bool
  receiptAudit : Bool
  tickAudit : Bool
  packetOK : Bool
  nextReceipt : String

def validate (s : View) (a : Attempt) : Bool :=
  admitted s.scope a.admission && a.bound && a.receiptAudit && a.tickAudit && a.packetOK

def evaluate (s : View) (a : Attempt) : View :=
  ⟨agentNext s.scope a.admission, s.step + 1, a.nextReceipt⟩

def commit (s : View) (a : Attempt) : View :=
  if validate s a then evaluate s a else s

def publish (s : View) (a : Attempt) : List View :=
  if validate s a then [commit s a] else []

def Accept_ExecutionAtomic (s : View) (a : Attempt) : Prop :=
  (validate s a = false → commit s a = s ∧ publish s a = []) ∧
  (validate s a = true → commit s a = evaluate s a ∧ publish s a = [commit s a])

theorem execution_atomic (s : View) (a : Attempt) : Accept_ExecutionAtomic s a := by
  constructor
  · intro h
    simp [publish, commit, h]
  · intro h
    simp [publish, commit, h]

def protectedFields (s : Scope) :=
  (s.capabilities, s.readable, s.writable, s.interfaces, s.semanticRoot)

theorem preserves (s : View) (a : Attempt) :
    protectedFields (commit s a).scope = protectedFields s.scope := by
  unfold commit
  split
  · simp [evaluate, protectedFields, agent_preserves_capabilities,
      agent_preserves_readable, agent_preserves_writable, agent_preserves_interfaces,
      agent_preserves_semantic_root]
  · rfl

def Accept_path : View → List Attempt → Prop
  | _, [] => True
  | s, a :: tail => Accept_ExecutionAtomic s a ∧ Accept_path (commit s a) tail

theorem compose (s : View) (xs : List Attempt) :
    Accept_path s xs ∧
    protectedFields (xs.foldl commit s).scope = protectedFields s.scope := by
  induction xs generalizing s with
  | nil => exact ⟨True.intro, rfl⟩
  | cons a tail ih =>
    obtain ⟨path, eq⟩ := ih (commit s a)
    exact ⟨⟨execution_atomic s a, path⟩, eq.trans (preserves s a)⟩

-- Restart rehydrates the durable view irrespective of the old visible view.
def recover (durable _visible : View) : View := durable

theorem restart_after_commit (s : View) (a : Attempt) (h : validate s a = true) :
    recover (commit s a) s = evaluate s a := by
  simp [recover, commit, h]

end HHS.Pass220.ExecutionAtomic
