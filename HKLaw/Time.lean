import Std

/-! A narrow, reproducible test of duration comparisons in HKeL.
Raw data and selection: screen.py, data/threshold_review.csv.
P1-01 was reported before this work:
https://github.com/stupidzhg/hkel-errata-2026-11/tree/d90de456fc29fbafb23e6db033519b5364bb785b
Cap 155L, s 205(1), bilingual version dated 2026-01-01:
https://www.elegislation.gov.hk/hk/cap155L!en
https://www.elegislation.gov.hk/hk/cap155L!zh-Hant-HK
Only an isolated necessary condition. Neither a statutory interpretation ruling
nor a sufficient test of the status of a receivable. Calendar arithmetic and
whether two phrases govern the same concept are external to this test. -/

namespace HKLaw.Time

inductive Op | lt | le | gt | ge deriving BEq, DecidableEq, Repr

def op (s : String) : Option Op :=
  match s with
  | "lt" => some .lt
  | "le" => some .le
  | "gt" => some .gt
  | "ge" => some .ge
  | _ => none

structure Test where
  cap : String
  tag : String
  tid : String
  bound : Nat
  unitName : String
  en : Op
  zh : Op
  deriving BEq, DecidableEq, Repr

def parse (s : String) : Option Test := do
  let [cap,tag,tid,n,u,e,z] := s.splitOn "|" | none
  return ⟨cap,tag,tid,← n.toNat?,u,← op e,← op z⟩

def tests := ((include_str "time.txt").splitOn "\n").filterMap parse
def oneYear : Test := ⟨"155L","subsection","s205_1",1,"year",.le,.lt⟩

theorem extracted : tests.length = 2075 ∧
    (tests.map Test.cap).eraseDups.length = 608 ∧
    tests.filter (fun r => decide (r.en ≠ r.zh)) = [oneYear] := by native_decide

/-- Input is the position relative to the legal cutoff. Never assume 365 days. -/
def accepts (o : Op) (v : Ordering) : Bool :=
  match o with
  | .lt => v == .lt
  | .le => v != .gt
  | .gt => v == .gt
  | .ge => v != .lt

theorem only_boundary (r : Test) (h : r ∈ tests) (rel : Ordering) :
    (accepts r.en rel ≠ accepts r.zh rel) ↔
      r = oneYear ∧ rel = .eq := by
  by_cases same : r.en = r.zh
  · have diff : r ≠ oneYear := by
      intro e
      subst r
      cases same
    simp [same, diff]
  · have mem : r ∈ tests.filter (fun row => decide (row.en ≠ row.zh)) := by
      exact List.mem_filter.mpr ⟨h, by simp [same]⟩
    rw [extracted.2.2, List.mem_singleton] at mem
    subst r
    cases rel <;> decide

/-- The remainder is only a parameter. All other s 205(1) conditions and
scope must be satisfied, and s 205(2) exclusions must be absent. -/
def screen (o : Op) (rel : Ordering) (other exclude : Bool) :=
  other && !exclude && accepts o rel

theorem maturity_gap (rel : Ordering) (other exclude : Bool) :
    (screen .le rel other exclude ≠ screen .lt rel other exclude) ↔
      (rel = .eq ∧ other = true ∧ exclude = false) := by
  cases rel <;> cases other <;> cases exclude <;> decide

#guard screen .le .eq true false
#guard !screen .lt .eq true false
#guard !screen .le .eq true true
#guard !screen .le .eq false false
#guard screen .lt .lt true false
#guard !screen .le .gt true false
end HKLaw.Time
