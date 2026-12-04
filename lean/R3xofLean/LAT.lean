import R3xofLean.GF27

/-!
# Linear approximation table: max correlation 1/3

For masks `a` (input) and `b` (output), both nonzero, the linear
approximation `Tr(a·x) = Tr(b·chi(x))` has correlation
`(1/27) · Σ_x ω^(Tr(b·chi(x)) - Tr(a·x))`, where `ω` is a primitive
cube root of unity and `Tr` is the trace GF(27) → GF(3).

With `N_c = #{x : Tr(b·chi(x)) - Tr(a·x) = c}` for `c ∈ {0, 1, 2}`,
the squared modulus of the character sum is
  |N₀ + N₁ω + N₂ω²|² = N₀² + N₁² + N₂² - N₀N₁ - N₁N₂ - N₀N₂,
because `ω + ω² = -1`. So `|correlation| ≤ 1/3` is exactly the
count expression `≤ 81 = 9²`, and it is tight when the expression
equals 81. (The Nat subtractions below are exact: every partial
difference is ≥ 0, since the full expression is a squared modulus.)

The bound is proved on the chi table and the trace table (fast
lookup) and transferred to the power map by bridge theorems, the
same pattern as the DDT bound in `GF27.lean` and the count-formulation
+ table pattern of keithadler/lean-aes `AES/SBoxProps.lean`.

Ground truth, verified by computation in
`~/workspace/ternary-hash/lat_degree_check_2026-12-03.py` before
formalizing: max over all 676 nonzero (a, b) is 81, attained by
130 pairs, e.g. (1, 1) with counts (3, 12, 12); the S-values
distribute as {0: 78, 9: 312, 36: 156, 81: 130}.
-/

set_option maxHeartbeats 0

/-- Trace GF(27) → GF(3): Tr(x) = x + x^3 + x^9, as a `Fin 3` value. -/
def trace27 (i : Fin 27) : Fin 3 :=
  (gfDecode i + (gfDecode i) ^ 3 + (gfDecode i) ^ 9).1

/-- The trace lands in GF(3): the other two components vanish. -/
theorem trace27_in_GF3 : ∀ i : Fin 27,
    (gfDecode i + (gfDecode i) ^ 3 + (gfDecode i) ^ 9).2.1 = 0 ∧
    (gfDecode i + (gfDecode i) ^ 3 + (gfDecode i) ^ 9).2.2 = 0 := by decide

/-- The trace table, computed from the definition above (indices 0..26):
    Tr = 0 on the first nine, 2 on the next nine, 1 on the last nine,
    i.e. Tr(a + b·t + c·t²) = 2c. -/
def traceTable : List (Fin 3) :=
  [0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 2, 2, 2, 2, 2, 2, 2, 2,
   1, 1, 1, 1, 1, 1, 1, 1, 1]

/-- The trace as a table lookup. -/
def traceT (i : Fin 27) : Fin 3 := traceTable.getD i.val 0

/-- The table is the trace. -/
theorem trace27_eq_table : ∀ i : Fin 27, trace27 i = traceT i := by decide

/-- Field multiplication, transported to indices. -/
def mul27 (i j : Fin 27) : Fin 27 := gfEncode (gfDecode i * gfDecode j)

/-- LAT count: #{x : Tr(b·chi(x)) - Tr(a·x) = c}. -/
def latCount (a b : Fin 27) (c : Fin 3) : Nat :=
  ((List.finRange 27).filter fun x =>
    trace27 (mul27 b (chi27 x)) - trace27 (mul27 a x) = c).length

/-- Same count, computed from the chi table and the trace table. -/
def latCountT (a b : Fin 27) (c : Fin 3) : Nat :=
  ((List.finRange 27).filter fun x =>
    traceT (mul27 b (chiTable27 x)) - traceT (mul27 a x) = c).length

/-- The two LAT counts agree, by the bridge theorems. -/
theorem latCount_eq : ∀ a b : Fin 27, ∀ c : Fin 3,
    latCount a b c = latCountT a b c := by
  intro a b c
  simp only [latCount, latCountT, chi_table_eq, trace27_eq_table]

/-- |Σ_x ω^(Tr(b·chi(x)) - Tr(a·x))|², from the counts. -/
def latExpr (a b : Fin 27) : Nat :=
  latCount a b 0 ^ 2 + latCount a b 1 ^ 2 + latCount a b 2 ^ 2
  - latCount a b 0 * latCount a b 1
  - latCount a b 1 * latCount a b 2
  - latCount a b 0 * latCount a b 2

/-- Same expression, from the table counts. -/
def latExprT (a b : Fin 27) : Nat :=
  latCountT a b 0 ^ 2 + latCountT a b 1 ^ 2 + latCountT a b 2 ^ 2
  - latCountT a b 0 * latCountT a b 1
  - latCountT a b 1 * latCountT a b 2
  - latCountT a b 0 * latCountT a b 2

/-- The two expressions agree. -/
theorem latExpr_eq : ∀ a b : Fin 27, latExpr a b = latExprT a b := by
  intro a b
  simp only [latExpr, latExprT, latCount_eq]

/-- LAT bound, proved on the tables (fast lookup) rather than the power map. -/
theorem lat_table_le : ∀ a b : Fin 27, a ≠ 0 → b ≠ 0 → latExprT a b ≤ 81 := by decide

/-- LAT max is 1/3: |correlation| ≤ 1/3 for every nonzero pair of masks. -/
theorem lat_le : ∀ a b : Fin 27, a ≠ 0 → b ≠ 0 → latExpr a b ≤ 81 := by
  intro a b ha hb
  rw [latExpr_eq]
  exact lat_table_le a b ha hb

/-- The bound 81 is attained (on the tables): (a, b) = (1, 1) has
    counts (N₀, N₁, N₂) = (3, 12, 12). -/
theorem lat_table_tight : ∃ a b : Fin 27, a ≠ 0 ∧ b ≠ 0 ∧ latExprT a b = 81 := by decide

/-- The bound 81 is attained (for the power map). -/
theorem lat_tight : ∃ a b : Fin 27, a ≠ 0 ∧ b ≠ 0 ∧ latExpr a b = 81 := by
  obtain ⟨a, b, ha, hb, h⟩ := lat_table_tight
  exact ⟨a, b, ha, hb, by rw [latExpr_eq]; exact h⟩

#print axioms lat_le
#print axioms lat_tight
