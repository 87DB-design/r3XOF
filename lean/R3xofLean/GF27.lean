/-- GF(27) = GF(3)[t] / (t^3 + 2t + 1), the field of the r3XOF chi S-box.
    Elements are digit triples (a, b, c) = a + b*t + c*t^2, index a + 3b + 9c.
    The modulus and the table below were verified against _CHI_X17_TABLE in
    r3xof_v4.py: table == x^17 on all 27 entries, permutation 27/27,
    fixed points [0, 1, 2], DDT max 3.
    Two views are used: the triple view below is the field model; the
    `Fin 27` view (via `gfEncode` / `gfDecode`) is the interface for the
    theorems, because core Lean has decidable quantification over `Fin n`
    but no `Fintype` and no decidable quantification over product types. -/
abbrev GF27 := Fin 3 × Fin 3 × Fin 3

/-- Componentwise addition mod 3. -/
def gfAdd (x y : GF27) : GF27 :=
  (x.1 + y.1, x.2.1 + y.2.1, x.2.2 + y.2.2)

instance : Add GF27 := ⟨gfAdd⟩

instance : Zero GF27 := ⟨(0, 0, 0)⟩

instance : One GF27 := ⟨(1, 0, 0)⟩

/-- Componentwise subtraction mod 3. -/
def gfSub (x y : GF27) : GF27 :=
  (x.1 - y.1, x.2.1 - y.2.1, x.2.2 - y.2.2)

instance : Sub GF27 := ⟨gfSub⟩

/-- Multiplication: polynomial multiply, then reduce t^3 = t + 2 and t^4 = t^2 + 2t.
    Raw product coefficients p0..p4 give
    ((p0 + 2*p3) % 3, (p1 + p3 + 2*p4) % 3, (p2 + p4) % 3). -/
def gfMul (x y : GF27) : GF27 :=
  let a := x.1; let b := x.2.1; let c := x.2.2
  let d := y.1; let e := y.2.1; let f := y.2.2
  let p0 := a * d
  let p1 := a * e + b * d
  let p2 := a * f + b * e + c * d
  let p3 := b * f + c * e
  let p4 := c * f
  (p0 + 2 * p3, p1 + p3 + 2 * p4, p2 + p4)

instance : Mul GF27 := ⟨gfMul⟩

/-- Power by repeated multiplication. -/
def gfPow : GF27 → Nat → GF27
  | _, 0 => 1
  | x, n + 1 => x * gfPow x n

instance : HPow GF27 Nat GF27 where
  hPow := gfPow

/-- The chi S-box: x -> x^17 over GF(27). -/
def chi (x : GF27) : GF27 := x ^ 17

/-- The chi table, exactly _CHI_X17_TABLE from r3xof_v4.py, as digit triples,
    listed by index a + 3b + 9c. -/
def chiTableList : List GF27 :=
  [(0, 0, 0), (1, 0, 0), (2, 0, 0), (0, 1, 2), (0, 2, 2), (1, 0, 2),
   (0, 2, 1), (2, 0, 1), (0, 1, 1), (2, 0, 2), (2, 2, 2), (2, 2, 0),
   (0, 2, 0), (1, 2, 2), (2, 1, 2), (1, 2, 0), (1, 1, 2), (0, 0, 2),
   (1, 0, 1), (1, 1, 0), (1, 1, 1), (2, 1, 0), (0, 0, 1), (2, 2, 1),
   (0, 1, 0), (1, 2, 1), (2, 1, 1)]

/-- Index of a digit triple: a + 3b + 9c. -/
def gfIdx (x : GF27) : Nat := x.1.val + 3 * x.2.1.val + 9 * x.2.2.val

/-- The chi S-box as an explicit table lookup. -/
def chiTable (x : GF27) : GF27 := chiTableList.getD (gfIdx x) (0, 0, 0)

/-- Encode a digit triple as its index in `Fin 27`. -/
def gfEncode (x : GF27) : Fin 27 :=
  ⟨gfIdx x, by
    have h1 := x.1.isLt
    have h2 := x.2.1.isLt
    have h3 := x.2.2.isLt
    unfold gfIdx
    omega⟩

/-- Decode an index in `Fin 27` to its digit triple. -/
def gfDecode (i : Fin 27) : GF27 :=
  (⟨i.val % 3, Nat.mod_lt _ (by decide)⟩,
   ⟨(i.val / 3) % 3, Nat.mod_lt _ (by decide)⟩,
   ⟨i.val / 9, by have h := i.isLt; omega⟩)

/-- Encode after decode is the identity. -/
theorem gfEncode_gfDecode : ∀ i : Fin 27, gfEncode (gfDecode i) = i := by decide

/-- Decode after encode is the identity. -/
theorem gfDecode_gfEncode : ∀ x : GF27, gfDecode (gfEncode x) = x := by
  intro x
  obtain ⟨a, b, c⟩ := x
  have ha := a.isLt
  have hb := b.isLt
  have hc := c.isLt
  apply Prod.ext
  · apply Fin.ext
    show (a.val + 3 * b.val + 9 * c.val) % 3 = a.val
    omega
  · apply Prod.ext
    · apply Fin.ext
      show ((a.val + 3 * b.val + 9 * c.val) / 3) % 3 = b.val
      omega
    · apply Fin.ext
      show (a.val + 3 * b.val + 9 * c.val) / 9 = c.val
      omega

/-- The chi S-box, transported to indices. -/
def chi27 (i : Fin 27) : Fin 27 := gfEncode (chi (gfDecode i))

/-- The chi table, transported to indices. -/
def chiTable27 (i : Fin 27) : Fin 27 := gfEncode (chiTable (gfDecode i))

/-- Field addition, transported to indices. -/
def add27 (i j : Fin 27) : Fin 27 := gfEncode (gfDecode i + gfDecode j)

/-- Field subtraction, transported to indices. -/
def sub27 (i j : Fin 27) : Fin 27 := gfEncode (gfDecode i - gfDecode j)

/-- Difference distribution table entry: #{x : chi (x + a) - chi x = b}. -/
def DDT27 (a b : Fin 27) : Nat :=
  ((List.finRange 27).filter fun x => sub27 (chi27 (add27 x a)) (chi27 x) = b).length

/-- Same count, computed from the table instead of the power map. -/
def ddtTable27 (a b : Fin 27) : Nat :=
  ((List.finRange 27).filter fun x => sub27 (chiTable27 (add27 x a)) (chiTable27 x) = b).length

/-- Bridge: the power map x^17 is exactly the table from r3xof_v4.py. -/
theorem chi_table_eq : ∀ i : Fin 27, chi27 i = chiTable27 i := by decide

/-- The chi S-box is injective (stated as a plain `∀`, since core Lean has no
    decidable instance for the `Function.Injective` wrapper itself). -/
theorem chi_injective : ∀ a b : Fin 27, chi27 a = chi27 b → a = b := by decide

/-- The chi S-box is surjective. -/
theorem chi_surjective : ∀ b : Fin 27, ∃ a : Fin 27, chi27 a = b := by decide

/-- The chi S-box is a permutation of GF(27). -/
theorem chi_permutation : Function.Injective chi27 ∧ Function.Surjective chi27 :=
  ⟨chi_injective, chi_surjective⟩

/-- DDT bound, proved on the table (fast lookup) rather than the power map. -/
theorem ddt_table_le_three : ∀ a b : Fin 27, a ≠ 0 → ddtTable27 a b ≤ 3 := by decide

/-- The two DDT counts agree, by the bridge theorem. -/
theorem ddt_eq : ∀ a b : Fin 27, DDT27 a b = ddtTable27 a b := by
  intro a b
  simp only [DDT27, ddtTable27, chi_table_eq]

/-- DDT max is 3/27: the chi S-box is differentially 3-uniform. -/
theorem ddt_le_three : ∀ a b : Fin 27, a ≠ 0 → DDT27 a b ≤ 3 := by
  intro a b ha
  rw [ddt_eq]
  exact ddt_table_le_three a b ha

/-- The bound 3 is attained (on the table). -/
theorem ddt_table_tight : ∃ a b : Fin 27, a ≠ 0 ∧ ddtTable27 a b = 3 := by decide

/-- The bound 3 is attained (for the power map). -/
theorem ddt_tight : ∃ a b : Fin 27, a ≠ 0 ∧ DDT27 a b = 3 := by
  obtain ⟨a, b, ha, h⟩ := ddt_table_tight
  exact ⟨a, b, ha, by rw [ddt_eq]; exact h⟩

#print axioms chi_table_eq
#print axioms chi_permutation
#print axioms ddt_le_three
#print axioms ddt_tight
