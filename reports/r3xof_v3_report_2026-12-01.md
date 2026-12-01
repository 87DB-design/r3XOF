# r3XOF v3 — integrity report

**Target:** `r3xof_v3.py` (clean module; identical to `r3xof_v2.py` except
the chi, which is the x^17 power map over GF(27) found by the
2026-12-01 chi search).
**Date:** 2026-12-01.
**Method:** every number below was produced by running code in
`~/workspace/ternary-hash/` (consolidated battery `r3xof_v3_tests.py`,
plus the adapted v3 challenge scripts 2, 3, 4, 6 for supporting
checks). Nothing is filled in from memory or expectation. The battery
is the v2 battery adapted, not rewritten: same seeds, same beam
widths, same sample sizes, so every number is directly comparable to
the v2 report (`r3xof_v2_report_2026-11-20.md`). The battery ran once
end-to-end in 107 s. The one number that looked off on first pass (the
linear empirical max, §Supporting) was re-run at N=100,000 with a
different seed and resolved as noise.
**Environment:** Python 3.12.3, numpy 1.26.4 — the same as the v2
report. A shared numpy batch implementation
(`r3xof_v3_challenge_fast.py`) was cross-checked against the new
module before any measurement was trusted: **ALL PASS** — chi table
27/27, permutation agrees at rounds 1, 2, 5, 8, 14, 28 on 12 states,
digests match including multi-block and 600-trit outputs.
Module cost: `torso_permute` ~44 ms/call (same as v2).

## Overall verdict: NO KNOWN FLAW IN THE TESTS RUN

The headline finding is the component-level fix, now measured in the
full construction: the chi's DDT max falls from 10/27 (v2) to **3/27**
and its LAT max from 2/3 (v2) to **1/3**, with algebraic degree 5
(v2: 3). The best 28-round low-weight trail found is **2^-809.94**,
against the capacity design target of **2^-224** — a margin of
**+585.9 bits** (v2: 2^-817.01, +593.0 bits). The 7-bit trail gap
against v2 is beam noise; treat the trails as equivalent. The trail
does not beat generic birthday at any output length, does not collide
on the 283-trit digest, and was replayed with exact DDT costs
(809.94 = beam 809.94) and checked empirically at 2 rounds (see §3c
for the honest reading of that check: 5 hits against ~2.0 expected
is a ~2-sigma fluctuation, weaker evidence than v2's 11 vs 10.3).

**What changed vs v2, stated up front:** the chi is the only change,
and it is a real component-level improvement — but the construction's
differential strength still rests on diffusion plus 28 rounds, not on
the S-box alone. The chi search proved that summary statistics do not
determine the trail: an annealed table with the same DDT/LAT numbers
as x^17 (3/27, 1/3) had a 28-round trail of only 2^-192.72, failing
the target. x^17 passes both tests — component and trail — which is
why it is the v3 chi. The beam search is a lower bound on attack
power, and this report is not a proof of resistance.

| Challenge | Verdict | Key number (v3) | v2 for comparison |
|---|---|---|---|
| 0. Batch cross-check | **PASS** | permutation + digests agree with the module | PASS |
| 1. Bijectivity | **PASS** | chi 27/27, theta 100/100, permutation 50/50 | PASS |
| 2. DDT / LAT of chi | **PASS (fixed)** | DDT max 3/27; LAT max 1/3 | WARNING: 10/27; 2/3 |
| 3. Differential trails | **PASS** | best 28-round trail 2^-809.94 vs 2^-224 target (+585.9 bits) | PASS: 2^-817.01 (+593.0) |
| 4. Diffusion / avalanche | **PASS** | 0.6639 at 28 rounds (random 0.6667); 0/283 positions biased | PASS: 0.6687 |
| 5. Cycles / periods | **PASS** (bounded checks) | 0 fixed points, 0 2-cycles, no return in 500 steps | PASS |
| 6. Birthday / statistics | **PASS** | 4996/4996 distinct, 0 collisions; chi2 1.15, p 0.562 | PASS: chi2 1.48, p 0.478 |
| Supporting: linear (empirical) | **HOLDS** (no measurable bias) | masks at/below noise floor at N=100,000 recheck (max 0.0064 vs floor 0.0032) | HOLDS (max 0.0141) |
| Supporting: algebraic degree | **HOLDS** | saturates at 16 by round 6–8; k=10 spot check 20–20/20 | HOLDS |
| Supporting: invariants | **HOLDS** | none survives the full permutation | HOLDS |
| Supporting: quantum margins | **Estimates only** | quantum collision 2^149.5 (BHT); no break claimed | identical (same geometry) |

**Standing rule unchanged:** real cryptography stays standard binary.
This construction is a demo; "no known flaw in the tests run" is not
"secure", and no finding here changes that.

---

## Design (what v3 is)

768-trit sponge, 16 lanes x 48 trits, rate 485 / capacity 283,
digest 283 trits (~448.5 bits) squeezed from the RATE ONLY.
Head (ingest + domain separation) -> Torso (28 rounds of
theta -> rho/pi -> chi (x^17 over GF(27)) -> iota) -> Tail (squeeze).
Changes vs v2: the chi ONLY. Everything else — theta, rho/pi, iota
(3 LFSR trits + round number as base-3 digits, 7 trits per round),
padding (+1, 0*, -1 with unpad()), domain separation (init tag at
capacity[0] + per-block framing trit at capacity[1]), round count
(28 = avalanche saturation x 2) — is byte-for-byte the v2 design.
Interface: `hash_bytes(data, out_len=283)` -> balanced trits,
`hash_trits`, `trits_to_str` (compact 'T'/'0'/'1'), `r3xof_digest`
(compact string). The v2 module file is untouched; v3 is a separate
module, and the v2 test vectors do NOT carry over (digests differ;
new test vectors are in the Files section).

### The chi (x^17 over GF(27))

GF(27) = GF(3)[t] / (t^3 + 2t + 1). An element is a + b*t + c*t^2,
encoded as the index a + 3*b + 9*c; 0 -> 0. The chi table Y (output
index for each input index) is:

[0, 1, 2, 21, 24, 19, 15, 11, 12, 20, 26, 8, 6, 25, 23, 7, 22, 18,
 10, 4, 13, 5, 9, 17, 3, 16, 14]

**Verification of the chi before the battery (gate step, all exact):**
the table was checked against the GF(27) power map computed
independently from the modulus — all 27 entries match x^17 exactly,
and x^26 = 1 on all 26 nonzero elements (the field check). Then the
search's numbers were reproduced from the v3 module's own chi by
exact enumeration: DDT max 3/27, DDT distribution
{0: 390, 2: 312, 3: 26, 27: 1}, LAT max 1/3, degree 5 per coordinate
[5, 5, 5], chi(0,0,0) = (0,0,0), 3 fixed points. All agree with the
search. x^23 and x^25 are Frobenius-conjugates of x^17 with identical
measured numbers; only x^17 was built and tested.

---

## 0. Batch cross-check — PASS

- Chi table == module x^17 chi on 27/27 inputs.
- Batch permutation == module at rounds (1, 2, 5, 8, 14, 28) on 12 states.
- Batch digest == module digest (output 283 trits, 7 msgs incl.
  multi-block); same at 600 trits.
- Domain tag -1 separates from +1.

## 1. Bijectivity of the round function — PASS

- x^17 chi: **27/27** distinct outputs (exhaustive over 3-trit triples).
- chi_step round-trip: **100/100** random states.
- theta round-trip: **100/100** random states.
- Full permutation f (28 rounds) round-trip: **50/50** random states.
- f injective on 50 random states: yes (50 distinct outputs).
- Identical to v2 on every count.

## 2. DDT and LAT of x^17 chi — PASS (the v2 WARNING is fixed)

Method: enumerated all 27 inputs x 27 input differences (DDT) and
all 27x27 mask pairs via additive characters (LAT), exactly as in the
v2 challenge.

- DDT cell-count distribution (count -> cells):
  {0: 390, 2: 312, 3: 26, 27: 1}. Rows sum to 27.
  The count-27 cell is the trivial zero-difference row.
- **DDT max over NONZERO input differences: 3/27 = 0.1111** (v2: 10/27
  = 0.3704, attained in 6 cells). The worst differential now costs
  -log2(3/27) = 3.17 bits instead of 1.42 bits.
- LAT max |correlation| over nonzero mask pairs: **0.333333 (1/3)**,
  at (1, 1); **130 pairs attain it** (v2: 0.666667 (2/3), 6 pairs).
  Histogram of |c| over all 729 pairs:
  {0.0: 130, 0.111111: 312, 0.222222: 156, 0.333333: 130}
  (plus c(0,0) = 1). (v2: {0.0: 512, 0.333333: 210, 0.666667: 6}.)

The S-box is genuinely stronger than v2's on both axes: the worst
differential is 3.3x less likely, the worst linear correlation is
halved, and the degree is 5 (v2: 3). The distribution is also
flatter — no cell above 3, no correlation above 1/3. What has NOT
changed is the structural fact the v2 report flagged: the
construction's differential strength still rests on diffusion and 28
rounds, because the chi search showed a table with these same
component numbers can still fail the trail test (annealed table,
2^-192.72). The trail is the deciding test, and it is §3.

## 3. Differential trail search — PASS (+585.9 bits)

### 3a. Beams by seed class (beam width 200, then 1000 on the binding classes)

Method: beam search over differences; theta, rho/pi and iota are
linear-or-constant on differences, so only chi needs the DDT; trail
probability = product of per-triple DDT transition probabilities.
Seeds: 1536 single-trit; 256 same-column (1,2)/(2,1) pairs (2-trit);
512 (1,1,1)/(2,2,2) triples (3-trit); 32 full columns. All 800
low-weight seeds verified theta-invariant (all 16 column sums 0 mod 3).
Same seeds and widths as v2.

Best -log2 p by round (v2 in parentheses):

| beam | 1r | 2r | 4r | 6r | 8r | 12r | 28r |
|---|---|---|---|---|---|---|---|
| single-trit (w200) | 104.61 (89.59) | 358.20 (299.36) | 1106.89 (818.33) | 2137.11 (1595.31) | 3416.35 (2629.58) | 6215.98 (4704.03) | 17443.95 (13268.66) |
| 2-trit pairs (w200) | 3.17 (2.43) | 9.51 (10.60) | 22.77 (38.62) | 46.72 (85.40) | 77.25 (155.62) | 155.08 (290.71) | 862.41 (841.36) |
| 2-trit pairs (w1000) | 3.17 (2.43) | 9.51 (10.60) | 22.77 (36.76) | 45.55 (79.35) | 71.49 (137.65) | 165.18 (275.85) | **809.94 (817.01)** |
| 3-trit triples (w200) | 9.51 (4.30) | 117.29 (14.79) | 640.91 (290.70) | 1507.47 (795.75) | 2814.65 (1614.99) | 5581.16 (3716.28) | 16936.17 (12298.04) |
| 3-trit triples (w1000) | 9.51 (4.30) | 117.29 (14.79) | 638.32 (46.68) | 1498.54 (101.68) | 2741.74 (175.64) | 5429.01 (309.78) | 16449.52 (854.14) |
| full columns (w200) | 50.72 (44.08) | 202.88 (176.31) | 758.20 (586.14) | 1665.38 (1247.23) | 2930.77 (2213.85) | 5575.65 (4310.27) | 16821.23 (12811.54) |

- **Best 28-round trail: 2^-809.94** (2-trit pair seed: pair col 6,
  rows 30,45, vals 1,2). **Margin above the 2^-224 target: +585.9
  bits** (v2: 2^-817.01, +593.0 bits).
- The binding class is 2-trit pairs, same as v2. The trail costs
  ~29 bits per round on average, same as v2. The 7-bit gap is beam
  noise: the wider beam found 809.94 vs 862.41 at width 200, and the
  v2 numbers moved by similar amounts between widths (841.36 ->
  817.01). Treat the trails as equivalent.
- Note the shape change: v3's trail is MORE expensive in the first
  rounds (1r 3.17 vs v2's 2.43; the replayed cumulative at 1 round is
  6.34 vs v2's 2.87) and cheaper in the middle (12r 165.18 vs 275.85),
  converging to nearly the same 28-round cost. The stronger chi
  charges more up front; diffusion does the rest.

### 3b. Trail replay (exact DDT costs, parent pointers)

Replayed cumulative -log2 p (v2 in parentheses): 1r 6.34 (2.87), 2r
13.26 (10.92), 4r 27.11 (39.51), 6r 47.30 (80.35), 8r 73.83 (138.29),
12r 173.27 (280.18), 28r **809.94 (817.01)** (beam reported 809.94 —
identical). Seed active positions: (486, 1), (726, 2). Final
difference: **27 active trits** (v2: 23); first nonzero position
**12** (v2: 5) — the trail does not collide on the 283-trit digest
(needs first nonzero >= 283).

Cost comparison (generic birthday ~1.25 x 3^(n/2)):

| output length | generic birthday | differential (2^809.9) | differential beats generic? |
|---|---|---|---|
| 81 trits | ~2^64.5 | 2^809.9 | No |
| 100 trits | ~2^79.6 | 2^809.9 | No |
| 200 trits | ~2^158.8 | 2^809.9 | No |
| 283 trits | ~2^224.6 | 2^809.9 | No |

The trail beats generic birthday at NO output length (same as v2).

### 3c. Empirical verification (random state pairs, S vs S+seed)

| rounds | predicted p | expected hits | observed hits | ratio observed/predicted |
|---|---|---|---|---|
| 2 | 1.016e-04 (2^-13.26) | ~2.0 in 20,000 | **5** | **2.46** |
| 4 | 6.883e-09 (2^-27.11) | ~0.0 in 100,000 | **0** | — (below floor) |

- At 2 rounds the observed count is higher than predicted, ratio
  2.46 — stated plainly, this check is WEAKER than v2's (v2: 11 hits
  vs ~10.3 expected, ratio 1.07). The v3 prediction is a much smaller
  probability (2^-13.26 vs v2's 2^-10.92), so the expected count in
  20,000 samples is only ~2.0, and 5 hits against a Poisson(2.03)
  expectation is a ~2-sigma fluctuation (P(X>=5) ≈ 0.05). It is
  consistent with the prediction within sampling noise, but it is not
  a tight confirmation the way v2's was. A larger run (200,000
  samples, expected ~20 hits) would settle it; it was not run, and
  the report does not pretend otherwise.
- At 4 rounds the predicted probability (2^-27.11) is below the
  measurable floor for 100,000 samples (expected 0.0007 hits), so 0
  observed hits is consistent but NOT a verification. Same
  limitation as v2.
- The solid verification is the exact replay: the beam's 809.94 is
  reproduced to the bit by exact DDT costs along the parent-pointer
  trail. The 28-round figure is the single-trail estimate, verified
  by exact replay, not by direct measurement (infeasible at ~2^810
  samples).

### 3d. Message realisation of the seed

NOT REALIZABLE in a single block: the seed's max position is 726,
which needs a 146-byte message to encode as a single-block integer
difference (max 80 bytes per 485-trit block). Multi-block
realisation was not attempted — at 2^-810 it is moot. (In v2 the
seed was also not realisable in one block: max position 399, 81
bytes needed.)

**Verdict: PASS.** The differential break stays closed at the design
target with 585.9 bits of margin. The component fix did not buy a
cheaper trail — it bought a stronger S-box at the same trail cost,
which is the honest reading: v3 is better at the component level and
equivalent at the trail level.

## 4. Diffusion / avalanche — PASS

1-trit flips, 50 trials per round count (batch), mean fraction of
state trits changed (random: 0.6667); v2 in parentheses:

| rounds | 1 | 2 | 3 | 4 | 6 | 8 | 12 | 28 |
|---|---|---|---|---|---|---|---|---|
| fraction | 0.0831 (0.0995) | 0.1620 (0.1727) | 0.2442 (0.2408) | 0.2969 (0.3103) | 0.3966 (0.4049) | 0.4982 (0.5426) | 0.6505 (0.6542) | **0.6639 (0.6687)** |

- Saturates by 12 rounds (0.6505) and sits at random (0.6639) at
  28 rounds. (The module's own self-test, 20 trials, gives
  0.085 -> 0.668 — same curve.)
- Diffusion is marginally SLOWER in the middle rounds than v2
  (round 8: 0.4982 vs 0.5426) but reaches the same saturated level;
  at 28 rounds the difference (0.6639 vs 0.6687) is within sampling
  noise for n=50 (std ~0.0059). No action follows from this.
- Per-position avalanche on 283-trit digests (200 base messages x
  50 flips): mean **0.6667** (v2: 0.6672), min 0.6519 (pos 34; v2:
  0.6500 at pos 204), max 0.6842 (pos 255; v2: 0.6833 at pos 185),
  std 0.0059 (v2: 0.0059). **0 of 283 positions outside [0.64, 0.69].**
  No output position is systematically biased.

## 5. Cycle / period checks — PASS (bounded checks)

All on the full 28-round permutation unless stated:

| Check | Result (v3) | v2 |
|---|---|---|
| Fixed points of f in 200 random states | **0** | 0 |
| 2-cycles (f(f(S)) == S) in 200 random states | **0** | 0 |
| Iteration: return to start within 500 steps (5 states) | **none** | none |
| LFSR round-constant period | **26** (maximum for this recurrence) | 26 |
| Zero state after f (trit counts) | {0: 261, 1: 258, 2: 249} — roughly uniform; zero is not a fixed point | {0: 257, 1: 237, 2: 274} |

Stated plainly: a full cycle-structure analysis of a 3^768-state
permutation is infeasible; these are bounded checks (200 states for
fixed points/2-cycles, 500 steps on 5 states). They rule out short
cycles and fixed points in the sampled range, nothing more.

## 6. Birthday / statistics — PASS

- **4996 distinct random messages** (mixed lengths 1–119 bytes,
  incl. multi-block) -> **4996 distinct 283-trit digests, 0
  collisions.** Generic birthday bound for 283 trits is 2^224.6,
  so 0 collisions in ~5000 samples is exactly as expected.
  (Identical sample count to v2: 4996 after deduping inputs.)
- Trit frequencies over 1,413,868 trits: {0: 470714, 1: 471425,
  2: 471729} (expected 471289 each). **chi2 = 1.15** (dof 2, 5%
  critical value 5.99); **p = 0.562**. Output trits are uniform.
  (v2: {0: 470778, 1: 471155, 2: 471935}, chi2 = 1.48, p = 0.478.)

## Supporting checks (adapted v2 challenge scripts 2, 3, 4, 6)

These test the same design (the v3 module, verified digest-identical
to the batch implementation):

- **Linear (exact LAT + empirical masks):** exact LAT max 1/3, 130
  pairs attain it (v2: 2/3, 6 pairs). Empirical masks, N=20000,
  noise floor 0.0071: max observed 0.0201 (single (400,400), round
  28); other readings 0.0009–0.0143. That max is 2.8x the floor,
  higher than v2's max (0.0141), so it was RECHECKED at N=100,000
  with a different seed (floor 0.0032): max over all 35 readings
  0.0064 (2.0x floor), and the (400,400) round-28 mask reads 0.0017
  there. The 0.0201 was sampling noise, not a bias. No linear bias
  was measurable in the full permutation. S-box level LAT max 1/3
  stands as the improved component number (see §2).
- **Algebraic degree (exact GF(3) interpolation, k=8):** degree
  3, 6, 8, 10, 16, 16, 16, 16 across rounds 1, 2, 3, 4, 6, 8, 12,
  28 — saturates at the maximum 16 by round 6–8 (v2: 2, 4, 6, 8, 16,
  16, 16, 15). Second rest at 28 rounds: 16, 16, 16, 16 (v2: 15,
  16, 16, 15). **k=10 spot check at 28 rounds: 20, 19, 20, 20 of
  max 20** (v2: 19, 20, 20, 20). HOLDS.
- **Invariants:** zero state not preserved (counts {0: 261, -1: 249,
  1: 258}); sum mod 3 preserved through theta alone (200/200) but
  not through one full round (72/200) or 28 rounds (66/200, ~random
  1/3) (v2: 200/200, 52/200, 69/200); chi alone preserves the sum on
  61/200 (v2's chi was not measured this way); rotation symmetry
  0/20; all-equal states do not stay all-equal; the "all column
  sums = 0" subspace is preserved through theta alone (50/50 — the
  structural root, unchanged from v2) but broken by one full round
  (0/50) and by the full 28 rounds (0/50); negation symmetry 0/50
  exact, per-position agreement 0.332 (~random 1/3) (v2: 0.335);
  iota injections distinct across all 28 rounds. HOLDS.
- **Quantum margins (estimates only):** classical collision
  2^224.3; classical preimage 2^448.5 (output-limited); quantum
  preimage (Grover) 2^224.3; quantum collision (BHT) 2^149.5.
  Identical to v2 (same geometry). Simon's: no hidden period is
  evident (round-dependent constants and phase shifts break the
  structure Simon's needs) — an assessment, not a measurement.
  These are generic ideal-permutation estimates, not bounds; no
  quantum break is claimed.

## Test vectors (r3xof_v3.py, 283 trits)

- TV-01 (empty input):
  `110TT0000T1TT10T1TTT101011T10111T111T1000T001T0T001010T1T10T00TTT01T00TT0101T11T0T10T0T11T10T0100111110000T11110001001110T0T0101T11000T01TTT0TT1010T11T110111000T0T0TT1T1100T11T0TTTT0T0111111011T0TTT011TT0110TT1111011T0000T000100TTT0TT01TTTT110111110T11TTT01T1TTT00TTT1110T1TT00001000`
- TV-02 (single null byte):
  `T01010T0T00TT0T0T000000T1000T111T1001T1TT1TT001T0100001TTT111010TT10T1001011110TTT00T11T10T011T110TT1T11T10111T1TTTTT010T01TT1T1T00T00T111100100101T111T110TTTT1TTTT1010TTTT1TT01TT1T001TT10T0TTTT0TTTTT00TT0000T1TTT1010110T01111TTT01T01T00110000000T111111TT0T00T1100TT01T00TT00T110T011`
- TV-03 (B.A.S. // 87DB-design):
  `T01T011T0T11101T0T000T0010T01100T1101TT0T1TT0001T10T00T1010100000T01T0T111T1T1T1TT1TT111TTT011TT10T11T010101T0T101TTT1TT01TT001101T0011110T10T0010T0T0TT010T1TT0TT01T1T10111T01101T01T100TTTT1TT0110000TT0T1110TT000TT0T1111T111T0000T00101T11T01TT10TT0TTT0T11T110TTTT1101T01011TT0TTTT1T1`

## Limitations (plain)

- **Beam search is a lower bound on attack power.** The true best
  trail could be better than 2^-809.94; a better trail makes the
  attack cheaper, never more expensive. Widths 200 and 1000 were
  run; width 10000 (as in the Row 2 rigorous tests) was not run
  here, and a different seed family could find a cheaper trail.
- **The 28-round differential probability was not measured
  directly** (infeasible at ~2^810 samples). It is the single-trail
  estimate, verified by exact replay; the 2-round empirical check
  is weaker than v2's (5 hits vs ~2.0 expected, ratio 2.46 — a
  ~2-sigma fluctuation, not a tight confirmation), and the 4-round
  empirical check is below its measurable floor and is consistent,
  not verifying. A 200,000-sample 2-round run (expected ~20 hits)
  would settle the empirical ratio; it was not run.
- **The component fix did not buy trail margin.** v3's trail
  (2^-809.94, +585.9 bits) is equivalent to v2's (2^-817.01, +593.0
  bits) within beam noise. The gain is at the S-box level (DDT 3/27,
  LAT 1/3, degree 5), not at the construction level. A future
  attack direction is still a smarter trail search.
- **Cycle checks are bounded** (200 states, 500 steps); the full
  cycle structure of a 3^768-state permutation is infeasible to map.
- **Linear empirical testing covered 7 masks at rounds <= 28**; no
  full linear-trail search was run. The one reading above the
  v2 pattern (0.0201) was rechecked at N=100,000 and resolved as
  noise, but a full linear-trail search remains undone.
- **Quantum numbers are estimates**, not bounds; Simon's assessment
  is not a measurement.
- **A finding that an attack fails is evidence, not proof of
  security.** The differential, degree, invariant and statistical
  challenges holding does not make the construction secure — only
  public cryptanalysis over time could ever establish security,
  which this demo does not have and does not claim.

## Files

Scripts and reports (all under `~/workspace/ternary-hash/`, all run
for this report):

- `r3xof_v3.py` — the v3 sponge (NEW; hash_bytes / hash_trits /
  trits_to_str / r3xof_digest; x^17 chi; 28 rounds; 283-trit
  digest). Self-test: ALL PASSED (10/10).
- `r3xof_v3_tests.py` — consolidated integrity battery (sections
  0–6 above); `r3xof_v3_tests.json` — machine-readable results.
  Battery complete in 107 s.
- `r3xof_v3_challenge_fast.py`,
  `r3xof_v3_challenge_fast_check.py` — the v3 beam / trail / batch
  machinery the battery is built on; cross-check ALL PASS.
- `r3xof_v3_challenge_2_linear.py`,
  `r3xof_v3_challenge_3_degree.py`,
  `r3xof_v3_challenge_4_invariants.py`,
  `r3xof_v3_challenge_6_quantum.py` — supporting checks (run).
- This report: `r3xof_v3_report_2026-12-01.md`.
- Prior work (read, not modified): `r3xof_v2.py`,
  `r3xof_v2_report_2026-11-20.md` (v2, for comparison),
  `chi_search_2026-12-01.md` / `.json` (the search that found
  x^17), `r3xof_v2_tests.py` (battery adapted for v3).
