# r3XOF chi on quantum hardware

The chi is the only part of r3XOF that has touched real quantum
hardware. Everything here is **one chi column (3 trits) only** — the
full 768-trit statevector was never attempted and is infeasible. This
is a component demonstration, not a security claim and not
"quantum-based" cryptography. All analysis is classical emulation
unless a real job id is named.

## The real ibm_fez run — DONE 2026-12-01 (job dc78hk1hdvas73bt1q70)

Runner: `heron_chi_run.py` (run from the Mac; the VM-side IBM
credential route is a dead end — all hardware runs go from the Mac).
27 circuits (one per chi input, 0..26) x 1024 shots, SamplerV2,
transpiled WITH layout at level 3: **depth 721, CZ 377**.

- **Mean expected-outcome rate: 0.122** (worst 0.072, input 4; best
  0.211, input 1). Valid rate mean **0.896** (floor 0.875).
- **Expected outcome on top for 18/27 inputs**; second on 6 of the
  other 9, third on the remaining 3 (input 8 lost by one shot,
  117 vs 118).
- Signal check: 0.122 vs the uniform-over-valid floor 0.875/27 =
  0.0324 — about **3.8x above the floor**. The chi signal survives;
  it is not noise.
- **Against the model: FakeFez predicted 0.8455** (no-layout,
  depth 403 / CZ 142). Real is ~7x lower. Same direction as the
  earlier [E] Toffoli run (FakeFez 0.760, real 0.518), worse in
  magnitude. The [E]-scaling projection (0.9914^CZ) gives ~0.038 at
  377 CZ; real 0.122 sits above that, below the model.

**Verdict, stated plainly: the circuit runs and the signal is real,
but this build is not a clean Heron demonstration at 0.122. Depth
is the story** — 721/377 with layout vs 222/76 for the [E] run that
scored 0.518. The layout/SWAP cost is the main number: the
no-layout transpile was depth 403 / CZ 142, and routing to the
heavy-hex connectivity added 235 CZ.

Results file: `heron_chi_results_ibm_fez_2026-12-01_0246.json`
(18,911 bytes). Verified from the file: counts sum to 1024 on all
27 rows; expected indices match the x^17 Y table 27/27; expected
bitstrings match the CRT encoding 27/27; mean/worst/best/top-correct
recompute exactly.

## Why the circuit is cheap at all — the CRT encoding

The x^17 chi is the power map k -> 17k mod 26 on GF(27)*. By CRT,
Z_26 = Z_2 x Z_13, and 17 is odd and = 4 mod 13, so in the CRT code
(parity bit, residue mod 13) the chi is: parity untouched, residue
x4 mod 13 — two doublings mod 13 on a 4-bit register. Encode/decode
are classical pre/post-processing; the quantum circuit only does the
doublings. The arithmetic build is 20 qubits: parity + 5-qubit
residue pool + 14 ancillas, 22 CCX + 18 CX + 16 X.

Reference points: AerSimulator ideal 27/27; FakeFez noise model
27/27 on top at 0.8455 expected rate. A dual-rail PPRM baseline
(141 MCX + 2 X, depth 4,870 / CZ 1,390) is ~10x worse and was not
run under noise.

## The better build: MMD direct synthesis — NOT yet run on hardware

Direct permutation synthesis of the same 4-bit residue map beats the
arithmetic version on every number. Winner is the MMD circuit
(Miller-Maslov-Dueck style, transformation-based synthesis):

| | qubits | core gates | no-layout depth / CZ | with-layout depth / CZ | [E]-scaling projection |
|---|---|---|---|---|---|
| **MMD (picked)** | 5 | 11 CX, 6 CCX, 2 MCX(3) | 274 / **75** | 386 / **130** | **0.325** |
| Arithmetic baseline | 20 | 22 CCX, 18 CX, 16 X | 403 / 142 | 721 / 377 (real) | 0.041 (real 0.122) |

It wins twice: fewer core gates AND far fewer qubits (5 vs 20), so
routing adds only +55 CZ vs the baseline's +228. Calibration: the
baseline's real score (0.122) came in ~3x above its own projection
(0.041), so the projection is pessimistic — MMD plausibly lands
**0.3-0.5. That is a prediction, not a measurement.** The MMD
runner has not been built and no MMD hardware run exists. The next
step, if pursued: build the MMD runner (same shape as
`heron_chi_run.py`, 27 inputs x 1024 shots), verify on Aer, then run
on ibm_fez from the Mac.

## Files

- `heron_chi_run.py` — the Mac runner for the arithmetic CRT chi
  circuit (SamplerV2; `--backend {aer,fake,heron}`, `--shots`).
  Classically cross-checks the CRT code reproduces the Y table 27/27
  before spending shots.
- `heron_chi_results_ibm_fez_2026-12-01_0246.json` — the real-run
  results file (job dc78hk1hdvas73bt1q70).
