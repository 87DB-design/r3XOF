import R3xofLean

/-- Entry point: prints the headline results proved in this project.
    The proofs themselves live in `R3xofLean.GF27`, `R3xofLean.LAT`,
    and `R3xofLean.Degree`; run `lake build` to check every one. -/
def main : IO Unit := do
  IO.println "r3XOF chi S-box (x ↦ x¹⁷ over GF(27)) — Lean 4 formalization"
  IO.println "  chi is a permutation of GF(27)"
  IO.println "  DDT max 3/27 (differentially 3-uniform, tight)"
  IO.println "  LAT max 1/3 (tight)"
  IO.println "  Algebraic degree 5"
