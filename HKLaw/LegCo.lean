import Std

/-!
# Legislative Council Ordinance (Cap. 542), s 7

香港《立法會條例》第 7 條，第 (1) 款採 1999 年第 48 號條例第 6 條修訂後的表述。
指定選舉日、就該日刊憲及所定選舉日是三個不同事實。

* Official chapter: https://www.elegislation.gov.hk/hk/cap542
* Official English XML, chapter version 2026-08-24: `cap_542_20260824000000_en_c.xml`,
  temporal IDs `s7_1` and `s7_2`, member SHA-256
  `353c95494adbe4f92dd2b1696ce386d8403e5f38b54b571d74722a92854104ea`.
  https://resource.data.one.gov.hk/doj/data/hkel_c_leg_cap_301_cap_600_en.zip
* Enacted 1997 wording: https://www.legco.gov.hk/general/chinese/procedur/companion/chapter_3/mcp-part1-ch3-n11-ce.pdf#page=11
* Amendment debate: https://www.legco.gov.hk/yr98-99/english/counmtg/hansard/99715fe2.pdf#page=75
* Post-amendment text for comparison: https://github.com/lexifina/hong-kong-law/blob/229d0dd0665358ee3dbd95d014765155e143dcb0/cap-542/s-007.md

Scope: one general-election date specified by the Chief Executive after a
qualifying dissolution. The dissolution, authority of the actor, controlling
version and provenance of the records are external premises. We do not decide
whether the election occurred, later postponements, or s 8 multi-date cases.
Day 0 denotes dissolution. Deadline computation (including any applicable
calendar, holiday and time-counting rules) is an external legal input.

The second sentence of amended s 7(1) requires Gazette notice of that date.
It supplies no separate numerical deadline. The additional publication limit
below is an explicit sensitivity test. It is not a finding about the full law.
-/

namespace HKLaw.LegCo

/-- Both endpoints are inclusive day offsets from the *same* dissolution.
The usual unadjusted designation limit is day 30. Three months is not a
fixed number of days. The caller must supply its endpoint. -/
structure Limits where
  threeMonthsEnd : Nat
  thirtyDaysEnd : Nat := 30
  deriving Repr

/-- Evidence about publication of the notice for this single specification. -/
inductive Notice where
  | unknown
  | confirmedAbsent
  | published (onDay announcedPollDay : Nat)
  deriving DecidableEq, Repr

structure Record where
  specifiedOn : Nat
  pollDay : Nat
  notice : Notice
  deriving Repr

/-- The two numerical bounds on the act of specifying and the date specified.
Chronology and Gazette evidence are checked separately. -/
def withinLimits (l : Limits) (r : Record) : Bool :=
  decide (0 < r.specifiedOn ∧ r.specifiedOn ≤ l.thirtyDaysEnd ∧
          0 < r.pollDay ∧ r.pollDay ≤ l.threeMonthsEnd)

inductive Result where
  | inconsistentRecord
  | outsideWindow
  | needNoticeEvidence
  | noNotice
  | dateMismatch
  | meetsChecks
  deriving DecidableEq, Repr

/-- Reports the first issue. Chronology is a modelling precondition.
A missing source does not establish that publication never occurred. -/
def review (l : Limits) (r : Record) : Result :=
  if r.pollDay < r.specifiedOn then .inconsistentRecord
  else if withinLimits l r then
    match r.notice with
    | .unknown => .needNoticeEvidence
    | .confirmedAbsent => .noNotice
    | .published g p =>
      if g < r.specifiedOn ∨ r.pollDay < g then .inconsistentRecord
      else if p = r.pollDay then .meetsChecks else .dateMismatch
  else .outsideWindow

theorem withinLimits_iff (l : Limits) (r : Record) :
    withinLimits l r = true ↔
      0 < r.specifiedOn ∧ r.specifiedOn ≤ l.thirtyDaysEnd ∧
      0 < r.pollDay ∧ r.pollDay ≤ l.threeMonthsEnd := by
  simp [withinLimits]

/-- Exact effect of replacing the three-month endpoint by a later one.
For fixed designation bound and facts, the status flips precisely in the gap. -/
theorem endpoint_gap (l : Limits) (r : Record) (later : Nat) :
    (withinLimits l r = false ∧
      withinLimits { l with threeMonthsEnd := later } r = true) ↔
    (0 < r.specifiedOn ∧ r.specifiedOn ≤ l.thirtyDaysEnd ∧
      l.threeMonthsEnd < r.pollDay ∧ r.pollDay ≤ later) := by
  simp only [withinLimits, decide_eq_false_iff_not, decide_eq_true_eq]
  omega

/-- With an otherwise coherent chronology, all three factual dates matter.
The Gazette must announce the date that was actually specified. -/
theorem published_iff (l : Limits) (s p g q : Nat) (hsp : s ≤ p)
    (hsg : s ≤ g) (hgp : g ≤ p) :
    review l ⟨s, p, .published g q⟩ = .meetsChecks ↔
      0 < s ∧ s ≤ l.thirtyDaysEnd ∧ p ≤ l.threeMonthsEnd ∧ q = p := by
  have h₁ : ¬ p < s := Nat.not_lt.mpr hsp
  have h₂ : ¬ g < s := Nat.not_lt.mpr hsg
  have h₃ : ¬ p < g := Nat.not_lt.mpr hgp
  by_cases h : 0 < s ∧ s ≤ l.thirtyDaysEnd ∧ 0 < p ∧ p ≤ l.threeMonthsEnd
  · have hs := h.1
    have ht := h.2.1
    have hp := h.2.2.1
    have he := h.2.2.2
    by_cases hq : q = p <;> simp [review, withinLimits, h₁, h₂, h₃, hs, ht, hp, he, hq]
  · have hn : ¬ (0 < s ∧ s ≤ l.thirtyDaysEnd ∧ p ≤ l.threeMonthsEnd ∧ q = p) := by
      omega
    simp [review, withinLimits, h₁, h, hn]

/-- Alternative hypothesis: impose the same endpoint on publication.
This counts a witness only if it would pass the primary screen. -/
def withPublicationLimit (l : Limits) (s p g q : Nat) : Bool :=
  decide (review l ⟨s, p, .published g q⟩ = .meetsChecks ∧ g ≤ l.thirtyDaysEnd)

theorem publication_gap (l : Limits) (s p g q : Nat) :
    (review l ⟨s, p, .published g q⟩ = .meetsChecks ∧
      withPublicationLimit l s p g q = false) ↔
    (review l ⟨s, p, .published g q⟩ = .meetsChecks ∧ l.thirtyDaysEnd < g) := by
  by_cases h : review l ⟨s, p, .published g q⟩ = .meetsChecks
  · simp [withPublicationLimit, h]
  · simp [h]

/- Synthetic records, with assumed day offsets rather than computed legal dates. -/
private def exampleLimits : Limits := { threeMonthsEnd := 92 }

#guard review exampleLimits ⟨30, 92, .published 30 92⟩ == .meetsChecks
#guard review exampleLimits ⟨31, 92, .published 31 92⟩ == .outsideWindow
#guard review exampleLimits ⟨1, 93, .published 1 93⟩ == .outsideWindow
#guard review exampleLimits ⟨0, 80, .published 1 80⟩ == .outsideWindow
#guard review exampleLimits ⟨20, 80, .unknown⟩ == .needNoticeEvidence
#guard review exampleLimits ⟨20, 80, .confirmedAbsent⟩ == .noNotice
#guard review exampleLimits ⟨20, 80, .published 20 81⟩ == .dateMismatch
#guard review exampleLimits ⟨20, 80, .published 19 80⟩ == .inconsistentRecord
#guard review exampleLimits ⟨30, 91, .published 31 91⟩ == .meetsChecks
#guard !(withPublicationLimit exampleLimits 30 91 31 91)
#guard review { threeMonthsEnd := 89 } ⟨30, 90, .published 30 90⟩ == .outsideWindow

end HKLaw.LegCo
