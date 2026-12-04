# r3xof-lean

Lean 4 formalization of the r3XOF chi S-box (x ↦ x¹⁷ over GF(27)).
Core Lean only, no Mathlib. Toolchain: Lean 4.36.0 (elan).

## What is proved

In `R3xofLean/GF27.lean`, `lake build` passes (2026-12-03). All proofs are
kernel `decide`; zero `sorry`, zero `native_decide`.

- `chi_table_eq : ∀ i : Fin 27, chi27 i = chiTable27 i` — the power map x¹⁷
  is exactly `_CHI_X17_TABLE` from `r3xof_v4.py` (GF(27) = GF(3)[t]/(t³+2t+1),
  digit triples, index a + 3b + 9c).
- `chi_permutation : Function.Injective chi27 ∧ Function.Surjective chi27` —
  the chi S-box is a permutation of GF(27).
- `ddt_le_three : ∀ a b : Fin 27, a ≠ 0 → DDT27 a b ≤ 3` — the chi S-box is
  differentially 3-uniform (DDT max 3/27).
- `ddt_tight : ∃ a b : Fin 27, a ≠ 0 ∧ DDT27 a b = 3` — the bound 3 is attained.

`#print axioms` for each headline theorem: `[propext, Quot.sound]` only.

## Step 2 — LAT and algebraic degree (2026-12-03)

In `R3xofLean/LAT.lean` and `R3xofLean/Degree.lean`, `lake build` passes
from a clean `.lake/build` (2026-12-03, 20/20 jobs, ~57 s). All proofs are
kernel `decide`; zero `sorry`, zero `native_decide`. Ground truth for
both was verified by computation in
`~/workspace/ternary-hash/lat_degree_check_2026-12-03.py` before
formalizing.

- `lat_le : ∀ a b : Fin 27, a ≠ 0 → b ≠ 0 → latExpr a b ≤ 81` — LAT max
  1/3. With `N_c = #{x : Tr(b·chi(x)) - Tr(a·x) = c}` (trace
  Tr(x) = x + x³ + x⁹, GF(27) → GF(3)), `latExpr` is
  N₀² + N₁² + N₂² − N₀N₁ − N₁N₂ − N₀N₂ = |Σ_x ω^(…)|², so ≤ 81 is
  exactly |correlation| ≤ 9/27 = 1/3. Proved on the chi table and a
  trace table (Tr(a + b·t + c·t²) = 2c), transferred to the power map
  by bridge theorems.
- `lat_tight : ∃ a b : Fin 27, a ≠ 0 ∧ b ≠ 0 ∧ latExpr a b = 81` — the
  bound is attained (130 pairs; e.g. (1, 1) with counts (3, 12, 12)).
- `chi_degree_five` — the chi S-box has algebraic degree 5: each output
  trit equals its canonical polynomial (each variable degree ≤ 2) on all
  27 inputs, every monomial has total degree ≤ 5, and degree 5 is
  attained (2 degree-5 monomials in the trit-0 and trit-1 polynomials,
  1 in trit-2 — nonzero degree-5 Möbius coefficients).

`#print axioms` for `lat_le`, `lat_tight`, `chi_degree_five`:
`[propext, Quot.sound]` only.

Note: an early formulation of the degree-5 witness used list
membership (`∈`) / `List.contains`, whose `decide` pulled in
`Classical.choice`; the final form counts degree-5 monomials by
`List.filter` length instead, which keeps the axioms clean.

## Notes

- Core Lean 4.36 has no `Fintype` and no `Function.Bijective`, and no
  decidable quantification over product types, so all quantified statements
  are over `Fin 27` (via `gfEncode` / `gfDecode`, proved mutually inverse),
  and bijectivity is stated as `Injective ∧ Surjective` proved through
  plain-`∀` lemmas. Decidable quantification over `Fin n` is core
  (`Nat.decidableForallFin` / `Nat.decidableExistsFin`).
- The DDT bound is proved on the table (`ddtTable27`, fast lookup) and
  transferred to the power map by the bridge theorem.
- The LAT bound is proved on the tables (`latCountT` from `chiTable27`
  and the trace table) and transferred to the power map by bridge
  theorems; the degree bound is proved the same way, polynomial by
  polynomial.
