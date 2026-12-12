import Std

/-! Hong Kong e-Legislation, catalogue snapshot 2026-12-07.
The two source files contain chapter metadata, not legal translations.
Numbers refer to current-version records, including those no longer in effect.
The finite computations use Lean's native_decide. Cross-record implications
below are derived from these computations. File and XML integrity are checked
separately in build_catalog.py. -/
namespace HKLaw

inductive Kind | ordinance | subsidiary | instrument
  deriving BEq, DecidableEq, Repr
inductive Status | inEffect | notYet | former
  deriving BEq, DecidableEq, Repr

structure Chapter where
  key : String
  parent : String
  kind : Kind
  category : Status
  code : Nat
  version : String
  pencil : Bool
  current : Bool
  deriving BEq, Repr

def decode (s : String) : Option Chapter := do
  let [k,p,t,c,n,v,b,h] := s.splitOn "|" | none
  let kind ← match t with
    | "O" => some Kind.ordinance
    | "S" => some Kind.subsidiary
    | "I" => some Kind.instrument
    | _ => none
  let status ← match c with
    | "InEffect" => some Status.inEffect
    | "NotYetInEffect" => some Status.notYet
    | "NoLongerInEffect" => some Status.former
    | _ => none
  let code ← n.toNat?
  guard (!k.isEmpty && !p.isEmpty && !v.isEmpty && (b == "0" || b == "1") && h == "1")
  return ⟨k,p,kind,status,code,v,b == "1",h == "1"⟩

def enSource : String := include_str "en.txt"
def zhSource : String := include_str "zh-Hant.txt"
def lines (s : String) := (s.splitOn "\n").filter (· != "")
def roster (s : String) := (lines s).filterMap decode
def chapters := roster enSource

/-- Equality of the eight projected metadata fields in order, in both languages. -/
theorem metadata_agree : enSource = zhSource := by native_decide

theorem total_decode :
    (lines enSource).length = 3174 ∧ chapters.length = 3174 ∧
    (chapters.map Chapter.key).eraseDups.length = 3174 := by native_decide

/-- Keep instruments as a separate collection, even when their titles include
the word 'Ordinance'. This definition describes catalogue types O and S. -/
def numbered (d : Chapter) := d.kind != .instrument
def strict (d : Chapter) := numbered d && d.code == 1
def broad (d : Chapter) := numbered d && d.category == .inEffect
def countKind (k : Kind) := chapters.countP (·.kind == k)
def countActive (k : Kind) := chapters.countP (fun d => d.kind == k && d.code == 1)

theorem inventory :
    countKind .ordinance = 840 ∧ countKind .subsidiary = 2272 ∧
    countKind .instrument = 62 ∧ countActive .ordinance = 723 ∧
    countActive .subsidiary = 1574 ∧ chapters.countP strict = 2297 ∧
    chapters.countP broad = 2301 := by native_decide

def affected := chapters.filter (fun d => broad d && !strict d)
theorem suspended_keys :
    affected.map Chapter.key = ["372A", "372B", "372D", "372E"] ∧
    affected.all (·.code == 5) = true := by native_decide

/-- Cross-check the parent field against an actual O record. -/
def isParent (child parent : Chapter) : Prop :=
  parent.kind = .ordinance ∧ parent.key = child.parent
instance (c p : Chapter) : Decidable (isParent c p) := by
  unfold isParent; infer_instance

def checkLink (child parent : Chapter) : Prop :=
  isParent child parent ∧ (child.code = 1 → parent.code = 1)
instance (c p : Chapter) : Decidable (checkLink c p) := by
  unfold checkLink; infer_instance

def linksValid (xs : List Chapter) : Bool :=
  xs.all fun c => decide (c.kind ≠ .subsidiary) ||
    xs.any (fun p => decide (checkLink c p))

theorem finite_check : linksValid chapters = true := by native_decide

theorem valid_implies_link {xs : List Chapter} (h : linksValid xs = true)
    {c : Chapter} (hc : c ∈ xs) (hs : c.kind = .subsidiary) :
    ∃ p ∈ xs, checkLink c p := by
  unfold linksValid at h
  have fact := List.all_eq_true.mp h c hc
  simpa [hs, List.any_eq_true] using fact

/-- Existence of an active catalogue parent; no claim of substantive vires. -/
theorem live_subsidiary_has_live_parent {c : Chapter}
    (hc : c ∈ chapters) (hs : c.kind = .subsidiary) (ha : c.code = 1) :
    ∃ p ∈ chapters, isParent c p ∧ p.code = 1 := by
  obtain ⟨p,hp,link,active⟩ := valid_implies_link finite_check hc hs
  exact ⟨p,hp,link,active ha⟩

/-- Counting former S records with an extant O parent illustrates why a
parent-only filter cannot reconstruct the list of live subsidiary laws. -/
def formerWithActiveParent (xs : List Chapter) :=
  xs.filter fun c => c.kind == .subsidiary && c.category == .former &&
    xs.any fun p => decide (isParent c p) && p.code == 1

theorem naive_filter_gap :
    (formerWithActiveParent chapters).length = 430 := by native_decide

-- Mutation controls over synthetic records, including an orphan and a mismatched parent.
private def testO : Chapter := ⟨"9999","9999",.ordinance,.inEffect,1,"T",false,true⟩
private def testS := { testO with key := "9999A", kind := .subsidiary }
#guard linksValid [testO, testS]
#guard !linksValid [testS]
#guard !linksValid [testO, {testS with parent := "9998"}]
#guard !linksValid [{testO with code := 17, category := .former}, testS]
#guard linksValid [testO, {testS with code := 17, category := .former}]
#guard !strict {testS with code := 5}
#guard (decode "1|1|X|InEffect|1|T|0|1").isNone
end HKLaw
