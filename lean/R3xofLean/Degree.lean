import R3xofLean.GF27

/-!
# Algebraic degree 5

Each output trit of chi is a function GF(3)³ → GF(3). Such a function
has a unique canonical polynomial representation with each variable
of degree ≤ 2, and its algebraic degree is the total degree of that
representation. The three polynomials below are the canonical
representations, computed by exact GF(3) linear algebra (27×27 system,
one per output trit) from the chi table in
`~/workspace/ternary-hash/lat_degree_check_2026-12-03.py`, which also
verifies each polynomial reproduces its output trit on all 27 inputs.

The formalization proves, for each output trit: it equals its
polynomial on all 27 inputs (kernel `decide`), every monomial of the
polynomial has total degree ≤ 5, and degree 5 is attained — the
polynomials contain degree-5 monomials with nonzero coefficient
(nonzero degree-5 Möbius coefficients). The power-map versions follow
from the table versions by the bridge theorem `chi_table_eq`, the same
pattern as the DDT bound in `GF27.lean`.
-/

/-- Power on `Fin 3` by repeated multiplication. -/
def fin3Pow (a : Fin 3) : Nat → Fin 3
  | 0 => 1
  | n + 1 => a * fin3Pow a n

/-- A monomial of the canonical polynomial form: coefficient in GF(3)
    and exponents (e0, e1, e2), each 0, 1 or 2. -/
abbrev Monom := Fin 3 × Nat × Nat × Nat

/-- Total degree of a monomial. -/
def monomDeg (m : Monom) : Nat := m.2.1 + m.2.2.1 + m.2.2.2

/-- Evaluate a monomial at a digit triple. -/
def monomEval (m : Monom) (x : GF27) : Fin 3 :=
  m.1 * fin3Pow x.1 m.2.1 * fin3Pow x.2.1 m.2.2.1 * fin3Pow x.2.2 m.2.2.2

/-- Evaluate a polynomial (a list of monomials) at a digit triple. -/
def polyEval (p : List Monom) (x : GF27) : Fin 3 :=
  p.foldl (fun acc m => acc + monomEval m x) 0

/-- Output trit 0 of chi, as a polynomial in the input trits (x0, x1, x2):
    2·x2 + x1·x2² + x0 + 2·x0·x2² + x0·x1·x2 + 2·x0²·x1
    + 2·x0²·x1·x2² + 2·x0²·x1²·x2. -/
def polyOut0 : List Monom :=
  [(2, 0, 0, 1), (1, 0, 1, 2), (1, 1, 0, 0), (2, 1, 0, 2),
   (1, 1, 1, 1), (2, 2, 1, 0), (2, 2, 1, 2), (2, 2, 2, 1)]

/-- Output trit 1 of chi, as a polynomial in the input trits:
    x1 + 2·x1·x2² + 2·x1²·x2 + x0·x1² + x0·x1²·x2² + 2·x0²·x2
    + 2·x0²·x1·x2². -/
def polyOut1 : List Monom :=
  [(1, 0, 1, 0), (2, 0, 1, 2), (2, 0, 2, 1), (1, 1, 2, 0),
   (1, 1, 2, 2), (2, 2, 0, 1), (2, 2, 1, 2)]

/-- Output trit 2 of chi, as a polynomial in the input trits:
    2·x2 + 2·x1 + x1·x2² + x1²·x2 + x0·x2² + 2·x0·x1²·x2²
    + 2·x0²·x2. -/
def polyOut2 : List Monom :=
  [(2, 0, 0, 1), (2, 0, 1, 0), (1, 0, 1, 2), (1, 0, 2, 1),
   (1, 1, 0, 2), (2, 1, 2, 2), (2, 2, 0, 1)]

/-- Output trits of chi, table version (fast lookup). -/
def chiOut0T (i : Fin 27) : Fin 3 := (gfDecode (chiTable27 i)).1
def chiOut1T (i : Fin 27) : Fin 3 := (gfDecode (chiTable27 i)).2.1
def chiOut2T (i : Fin 27) : Fin 3 := (gfDecode (chiTable27 i)).2.2

/-- Output trits of chi, power-map version. -/
def chiOut0 (i : Fin 27) : Fin 3 := (gfDecode (chi27 i)).1
def chiOut1 (i : Fin 27) : Fin 3 := (gfDecode (chi27 i)).2.1
def chiOut2 (i : Fin 27) : Fin 3 := (gfDecode (chi27 i)).2.2

/-- The table and power-map output trits agree, by the bridge theorem. -/
theorem chiOut0_eq : ∀ i : Fin 27, chiOut0 i = chiOut0T i := by
  intro i
  simp only [chiOut0, chiOut0T, chi_table_eq]

theorem chiOut1_eq : ∀ i : Fin 27, chiOut1 i = chiOut1T i := by
  intro i
  simp only [chiOut1, chiOut1T, chi_table_eq]

theorem chiOut2_eq : ∀ i : Fin 27, chiOut2 i = chiOut2T i := by
  intro i
  simp only [chiOut2, chiOut2T, chi_table_eq]

/-- Each output trit equals its polynomial on all 27 inputs (table version). -/
theorem out0_eq_poly : ∀ i : Fin 27, chiOut0T i = polyEval polyOut0 (gfDecode i) := by decide

theorem out1_eq_poly : ∀ i : Fin 27, chiOut1T i = polyEval polyOut1 (gfDecode i) := by decide

theorem out2_eq_poly : ∀ i : Fin 27, chiOut2T i = polyEval polyOut2 (gfDecode i) := by decide

/-- Each output trit equals its polynomial on all 27 inputs (power-map version). -/
theorem out0_eq_poly_pow : ∀ i : Fin 27, chiOut0 i = polyEval polyOut0 (gfDecode i) := by
  intro i
  rw [chiOut0_eq]
  exact out0_eq_poly i

theorem out1_eq_poly_pow : ∀ i : Fin 27, chiOut1 i = polyEval polyOut1 (gfDecode i) := by
  intro i
  rw [chiOut1_eq]
  exact out1_eq_poly i

theorem out2_eq_poly_pow : ∀ i : Fin 27, chiOut2 i = polyEval polyOut2 (gfDecode i) := by
  intro i
  rw [chiOut2_eq]
  exact out2_eq_poly i

/-- Every monomial in each polynomial has total degree ≤ 5. -/
theorem polyOut0_deg_le : (polyOut0.map monomDeg).all (fun n => decide (n ≤ 5)) = true := by decide

theorem polyOut1_deg_le : (polyOut1.map monomDeg).all (fun n => decide (n ≤ 5)) = true := by decide

theorem polyOut2_deg_le : (polyOut2.map monomDeg).all (fun n => decide (n ≤ 5)) = true := by decide

/-- Degree 5 is attained: each polynomial has degree-5 monomials with
    nonzero coefficient (nonzero degree-5 Möbius coefficients). The
    count is exact: two in `polyOut0` and `polyOut1`, one in `polyOut2`
    (the lists hold only nonzero-coefficient terms, by construction of
    the canonical form). -/
theorem polyOut0_deg_five : (polyOut0.filter (fun m => decide (monomDeg m = 5))).length = 2 := by decide

theorem polyOut1_deg_five : (polyOut1.filter (fun m => decide (monomDeg m = 5))).length = 2 := by decide

theorem polyOut2_deg_five : (polyOut2.filter (fun m => decide (monomDeg m = 5))).length = 1 := by decide

/-- The chi S-box has algebraic degree 5: every output trit is a
    polynomial of total degree ≤ 5, and degree 5 is attained. -/
theorem chi_degree_five :
    (∀ i : Fin 27, chiOut0 i = polyEval polyOut0 (gfDecode i)) ∧
    (∀ i : Fin 27, chiOut1 i = polyEval polyOut1 (gfDecode i)) ∧
    (∀ i : Fin 27, chiOut2 i = polyEval polyOut2 (gfDecode i)) ∧
    (polyOut0.map monomDeg).all (fun n => decide (n ≤ 5)) = true ∧
    (polyOut1.map monomDeg).all (fun n => decide (n ≤ 5)) = true ∧
    (polyOut2.map monomDeg).all (fun n => decide (n ≤ 5)) = true ∧
    (polyOut0.filter (fun m => decide (monomDeg m = 5))).length = 2 ∧
    (polyOut1.filter (fun m => decide (monomDeg m = 5))).length = 2 ∧
    (polyOut2.filter (fun m => decide (monomDeg m = 5))).length = 1 :=
  ⟨out0_eq_poly_pow, out1_eq_poly_pow, out2_eq_poly_pow,
   polyOut0_deg_le, polyOut1_deg_le, polyOut2_deg_le,
   polyOut0_deg_five, polyOut1_deg_five, polyOut2_deg_five⟩

#print axioms chi_degree_five
