# r3XOF v2 — integrity report

**Target:** `r3xof_v2.py` (clean module; design of `r3xof_v2_2026-11-20.py`,
verified digest-identical on 7 messages incl. multi-block).
**Date:** 2026-11-20 (resumed 22:39 CST on the user's word "V2"; the
~07:28 CST stop is lifted for this work).
**Method:** every number below was produced by running code in
`~/workspace/ternary-hash/` (consolidated battery `r3xof_v2_tests.py`,
plus the existing v2 challenge scripts 2, 3, 4, 6 for supporting
checks). Nothing is filled in from memory or expectation. The battery
ran twice end-to-end (76 s and 90 s); all numbers reproduced exactly
(deterministic seeds), except the birthday section, which was corrected
between runs (see §6).
**Environment:** Python 3.12.3, numpy 1.26.4. A shared numpy batch
implementation (`r3xof_v2_challenge_fast.py`) was cross-checked against
the new module before any measurement was trusted: **ALL PASS** —
chi table 27/27, permutation agrees at rounds 1, 2, 5, 8, 14, 28 on 12
states, digests match including multi-block and 600-trit outputs.
Module cost: `torso_permute` ~44 ms/call. VM memory tight (~600 MB
available at check time); all scripts kept under a few minutes by
design (beam widths 200 and 1000, birthday samples 5000).

## Overall verdict: NO KNOWN FLAW IN THE TESTS RUN

The headline finding is the differential trail: the best 28-round
low-weight trail found is **2^-817.0**, against the capacity design
target of **2^-224** — a margin of **+593 bits**. The v1 break
(2^-68.8 at 24 rounds, ~2^155 above target) is closed at the design
target. The trail does not beat generic birthday at any output length,
does not collide on the 283-trit digest, and was replayed with exact
DDT costs (817.01 = beam 817.01) and empirically verified at 2 rounds
(ratio 1.07).

**The essential caveat, stated up front:** the component-level
weakness is UNCHANGED from v1. Fix B chi has the same DDT max (10/27)
and the same LAT max (2/3) as the broken chi_3* — the DDT cell
distribution is identical (504 zeros, 120 twos, 8 threes, 72 fours,
18 fives, 6 tens, 1 twenty-seven). The fix works at the *permutation*
level: the trail now diffuses (~29 bits of cost per round, 23 active
trits in the final difference) instead of riding at 2 active trits
(~2.87 bits per round). The construction's differential strength now
rests on diffusion plus 28 rounds, not on a stronger S-box. A future
attack direction is a smarter trail search — the margin is 593 bits,
so it would need to improve the trail by ~2^593 to threaten the
target, but the beam search is a lower bound on attack power, and
this report is not a proof of resistance.

| Challenge | Verdict | Key number |
|---|---|---|
| 0. Batch cross-check | **PASS** | permutation + digests agree with the module |
| 1. Bijectivity | **PASS** | chi 27/27, theta 100/100, permutation 50/50 |
| 2. DDT / LAT of chi | **WARNING** (component level; unchanged from v1) | DDT max 10/27; LAT max 2/3 |
| 3. Differential trails | **PASS** | best 28-round trail 2^-817.0 vs 2^-224 target (+593 bits) |
| 4. Diffusion / avalanche | **PASS** | 0.6687 at 28 rounds (random 0.6667); 0/283 positions biased |
| 5. Cycles / periods | **PASS** (bounded checks) | 0 fixed points, 0 2-cycles, no return in 500 steps |
| 6. Birthday / statistics | **PASS** | 4996/4996 distinct, 0 collisions; chi2 1.48, p 0.478 |
| Supporting: linear (empirical) | **HOLDS** (no measurable bias) | masks at/below noise floor (max 0.0141 vs floor 0.0071) |
| Supporting: algebraic degree | **HOLDS** | saturates at 16 by round 6–8; k=10 spot check 19–20/20 |
| Supporting: invariants | **HOLDS** | none survives the full permutation |
| Supporting: quantum margins | **Estimates only** | quantum collision 2^149.5 (BHT); no break claimed |

**Standing rule unchanged:** real cryptography stays standard binary.
This construction is a demo; "no known flaw in the tests run" is not
"secure", and no finding here changes that.

---

## Design (what v2 is)

768-trit sponge, 16 lanes x 48 trits, rate 485 / capacity 283,
digest 283 trits (~448.5 bits) squeezed from the RATE ONLY.
Head (ingest + domain separation) -> Torso (28 rounds of
theta -> rho/pi -> chi (Fix B) -> iota) -> Tail (squeeze).
Changes vs the 2026-11-19 tracer (fixed copy): Fix B chi; digest
81 -> 283 trits; tail fold REMOVED (it linearly mixed capacity trits
into the squeezed rate); feedback fold REMOVED (linear half-mirror);
round-constant seed fixed ([1,-1,0,1,1,1,0] now satisfies its own
recurrence; measured period 26, the maximum); iota strengthened (3
LFSR trits + round number as base-3 digits, 7 trits per round);
padding settled on the demo's +1, 0*, -1 with unpad(); domain
separation strengthened (init tag at capacity[0] + per-block framing
trit at capacity[1]); round count set by measurement (avalanche
saturates at 14 rounds, so ROUNDS = 28 = saturation x 2).
Interface: `hash_bytes(data, out_len=283)` -> balanced trits,
`hash_trits`, `trits_to_str` (compact 'T'/'0'/'1'), `r3xof_digest`
(compact string). NOTE: v2's byte encoding converts the whole
message as ONE big integer (6 trits/byte); this differs from the v1
demo's per-byte encoding and is part of the v2 design.

### Sketch resolutions (head/torso/tail sketch, 2026-11-20 ~07:26–07:27)

The sketch's three open phrases are NOT written down anywhere in the
files. The resolutions below are the minimal reasoned choices
consistent with what is already established. Each is flagged as an
interpretation, not a recovered fact:

- (a) **"3^256 segments"** — INTERPRETATION. In v1 the capacity of
  512 trits gave the generic collision bound 3^256 (2^406); the
  "segments" are the capacity trits counted in halves for the
  birthday bound. In v2 the same accounting is capacity 283 trits ->
  collision 3^(283/2) ~ 2^224.3, which is the design target. Nothing
  else in the files defines a 3^256 quantity.
- (b) **"the product"** — INTERPRETATION. The product of the head
  and the torso: the 768-trit state after an absorbed block has been
  run through the torso permutation. The tail squeezes from this
  product state, never from the head alone.
- (c) **"3^27 divisor"** — INTERPRETATION. The torso divides the
  768-trit state into 256 disjoint 3-trit columns (256 = the sketch's
  "torso 256"), each governed by the 27-entry chi table: 3^3 = 27
  states per column. The divisor is the chi column alphabet; the
  state is the 256 columns it divides.

If the user corrects any of these, the module header and this report
change with it; the measured numbers below do not depend on them.

---

## 1. Bijectivity of the round function — PASS

- Fix B chi: **27/27** distinct outputs (exhaustive over 3-trit triples).
- chi_step round-trip: **100/100** random states.
- theta round-trip: **100/100** random states.
- Full permutation f (28 rounds) round-trip: **50/50** random states.
- f injective on 50 random states: yes (50 distinct outputs).

## 2. DDT and LAT of Fix B chi — WARNING (component level)

Method: enumerated all 27 inputs x 27 input differences (DDT) and
all 27x27 mask pairs via additive characters (LAT), exactly as in the
v1 challenge.

- DDT cell-count distribution (count -> cells):
  {0: 504, 2: 120, 3: 8, 4: 72, 5: 18, 10: 6, 27: 1}. Rows sum to 27.
  The count-27 cell is the trivial zero-difference row.
- **DDT max over NONZERO input differences: 10/27 = 0.3704, attained
  in 6 cells.** Identical distribution to v1's chi_3*.
- LAT max |correlation| over nonzero mask pairs: **0.666667 (2/3)**,
  at (1, 22); 6 pairs attain it. Histogram of |c| over all 729 pairs:
  {0.0: 512, 0.333333: 210, 0.666667: 6} (plus c(0,0) = 1).
  Identical to v1's chi_3*.

The S-box is no stronger than v1's: its nonlinear term fires only
when the following trit is 0 (1/3 of the time), so the output trit
equals the input trit 2/3 of the time. The DDT/LAT numbers are the
same root weakness as the v1 differential break. What changed is
what the full permutation does with it (challenge 3).

## 3. Differential trail search — PASS (+593 bits)

### 3a. Beams by seed class (beam width 200, then 1000 on the binding classes)

Method: beam search over differences; theta, rho/pi and iota are
linear-or-constant on differences, so only chi needs the DDT; trail
probability = product of per-triple DDT transition probabilities.
Seeds: 1536 single-trit; 256 same-column (1,2)/(2,1) pairs (2-trit);
512 (1,1,1)/(2,2,2) triples (3-trit); 32 full columns. All 800
low-weight seeds verified theta-invariant (all 16 column sums 0 mod 3).

Best -log2 p by round:

| beam | 1r | 2r | 4r | 6r | 8r | 12r | 28r |
|---|---|---|---|---|---|---|---|
| single-trit (w200) | 89.59 | 299.36 | 818.33 | 1595.31 | 2629.58 | 4704.03 | 13268.66 |
| 2-trit pairs (w200) | 2.43 | 10.60 | 38.62 | 85.40 | 155.62 | 290.71 | 841.36 |
| 2-trit pairs (w1000) | 2.43 | 10.60 | 36.76 | 79.35 | 137.65 | 275.85 | **817.01** |
| 3-trit triples (w200) | 4.30 | 14.79 | 290.70 | 795.75 | 1614.99 | 3716.28 | 12298.04 |
| 3-trit triples (w1000) | 4.30 | 14.79 | 46.68 | 101.68 | 175.64 | 309.78 | 854.14 |
| full columns (w200) | 44.08 | 176.31 | 586.14 | 1247.23 | 2213.85 | 4310.27 | 12811.54 |

- **Best 28-round trail: 2^-817.01** (2-trit pair seed: pair col 15,
  rows 24,9, vals 2,1). **Margin above the 2^-224 target: +593.0 bits.**
- The binding class is 2-trit pairs, same as v1 — but the cost grows
  ~29 bits per round (v1: ~2.87 per round, steady). The trail does
  NOT stay at 2 active trits; it diffuses.
- The wider beam (1000) found a better trail than width 200
  (817.01 vs 841.36 for 2-trit; 854.14 vs 12298.04 for 3-trit — the
  width-200 3-trit beam missed badly, which is why the wide run
  matters). A still wider or smarter search could find a cheaper
  trail; the margin is 593 bits.

### 3b. Trail replay (exact DDT costs, parent pointers)

Replayed cumulative -log2 p: 1r 2.87, 2r 10.92, 4r 39.51, 6r 80.35,
8r 138.29, 12r 280.18, 28r **817.01** (beam reported 817.01 —
identical). Seed active positions: (159, 1), (399, 2). Final
difference: **23 active trits** (v1's break ended at 2); first
nonzero position **5** — the trail does **not** collide on the
283-trit digest (needs first nonzero >= 283).

Cost comparison (generic birthday ~1.25 x 3^(n/2)):

| output length | generic birthday | differential (2^817.0) | differential beats generic? |
|---|---|---|---|
| 81 trits | ~2^64.5 | 2^817.0 | No |
| 100 trits | ~2^79.6 | 2^817.0 | No |
| 200 trits | ~2^158.8 | 2^817.0 | No |
| 283 trits | ~2^224.6 | 2^817.0 | No |

The trail beats generic birthday at NO output length.

### 3c. Empirical verification (random state pairs, S vs S+seed)

| rounds | predicted p | expected hits | observed hits | ratio observed/predicted |
|---|---|---|---|---|
| 2 | 5.162e-04 (2^-10.92) | ~10.3 in 20,000 | **11** | **1.07** |
| 4 | 1.274e-12 (2^-39.51) | ~0.0 in 100,000 | **0** | — (below floor) |

- At 2 rounds the Markov prediction is essentially exact (ratio
  1.07). The trail is real.
- At 4 rounds the predicted probability (2^-39.5) is below the
  measurable floor for 100,000 samples (expected 0.0001 hits), so 0
  observed hits is consistent but NOT a verification. Stated plainly:
  the empirical check validates the trail at 2 rounds only; the
  28-round figure is the single-trail estimate, verified by exact
  replay, not by direct measurement (infeasible at ~2^817 samples).

### 3d. Message realisation of the seed

NOT REALIZABLE in a single block: the seed's max position is 399,
which needs an 81-byte message to encode as a single-block integer
difference (max 80 bytes per 485-trit block). Multi-block
realisation was not attempted — at 2^-817 it is moot. (In v1 the
seed WAS realisable in 16 bytes; here it is not even encodable in
one block.)

### Note on the earlier Fix B numbers

The draft header cites "best 24-round low-weight trail 2^-3106.0"
for Fix B. That number was measured on the TRACER geometry
(3 rows x 256 cols, 24 rounds) with Fix B chi, not on the v2
geometry (16x48, 28 rounds). The v2 theta-invariant subspace is
larger (768-16 = 752 dimensions vs the tracer's 768-256 = 512),
which plausibly explains the cheaper trail. The 817.01 measured
here supersedes 3106.0 for v2. Likewise the Row 2 rigorous tests'
2^-1786.08 (beam width 10000) was for the COUPLED Row 2
construction, not the bare v2 sponge. The v2 number is 817.01 at
width 1000, 28 rounds.

**Verdict: PASS.** The differential break is closed at the design
target with 593 bits of margin. The trail is a verified
distinguisher no longer: it costs 2^817, far above anything
reachable, and it does not survive as a low-weight difference.

## 4. Diffusion / avalanche — PASS

1-trit flips, 50 trials per round count (batch), mean fraction of
state trits changed (random: 0.6667):

| rounds | 1 | 2 | 3 | 4 | 6 | 8 | 12 | 28 |
|---|---|---|---|---|---|---|---|---|
| fraction | 0.0995 | 0.1727 | 0.2408 | 0.3103 | 0.4049 | 0.5426 | 0.6542 | **0.6687** |

- Saturates by 12 rounds (0.6542) and sits at random (0.6687) at
  28 rounds. (The module's own self-test, 20 trials, gives
  0.103 -> 0.667 — same curve.)
- Per-position avalanche on 283-trit digests (200 base messages x
  50 flips): mean **0.6672**, min 0.6500 (pos 204), max 0.6833
  (pos 185), std 0.0059. **0 of 283 positions outside [0.64, 0.69].**
  No output position is systematically biased.

## 5. Cycle / period checks — PASS (bounded checks)

All on the full 28-round permutation unless stated:

| Check | Result |
|---|---|
| Fixed points of f in 200 random states | **0** |
| 2-cycles (f(f(S)) == S) in 200 random states | **0** |
| Iteration: return to start within 500 steps (5 states) | **none** |
| LFSR round-constant period | **26** (maximum for this recurrence) |
| Zero state after f (trit counts) | {0: 257, 1: 237, 2: 274} — roughly uniform; zero is not a fixed point |

Stated plainly: a full cycle-structure analysis of a 3^768-state
permutation is infeasible; these are bounded checks (200 states for
fixed points/2-cycles, 500 steps on 5 states). They rule out short
cycles and fixed points in the sampled range, nothing more.

## 6. Birthday / statistics — PASS

- **4996 distinct random messages** (mixed lengths 1–119 bytes,
  incl. multi-block) -> **4996 distinct 283-trit digests, 0
  collisions.** Generic birthday bound for 283 trits is 2^224.6,
  so 0 collisions in ~5000 samples is exactly as expected.
- Trit frequencies over 1,413,868 trits: {0: 470778, 1: 471155,
  2: 471935} (expected 471289 each). **chi2 = 1.48** (dof 2, 5%
  critical value 5.99); **p = 0.478**. Output trits are uniform.
- Correction, stated plainly: the first run of this section
  reported "4 collisions in 5000 digests". Those were 4 duplicate
  1-byte MESSAGES (identical inputs, which must give identical
  digests) — a counting error in the test, not a construction flaw.
  The test was fixed to dedupe inputs first and re-run; the
  corrected result is 4996/4996 distinct, 0 collisions, and the
  whole battery reproduced its other numbers exactly on re-run.

## Supporting checks (existing v2 challenge scripts 2, 3, 4, 6)

These test the same design (the draft module, verified
digest-identical to `r3xof_v2.py`):

- **Linear (empirical masks, N=20000, noise floor 0.0071):** all 7
  masks at rounds 1, 2, 4, 8, 28 stay at or near the noise floor.
  Max observed: 0.0141 (single (0,0), round 8); other readings
  0.0100–0.0105. With 35 measurements, a few at 1.4–2x the floor
  is consistent with noise (same pattern as v1: max 0.0120). No
  linear bias was measurable in the full permutation. S-box level
  LAT max 2/3 stands as the warning (see §2).
- **Algebraic degree (exact GF(3) interpolation, k=8):** degree
  2, 4, 6, 8, 16, 16, 16, 15 across rounds 1, 2, 3, 4, 6, 8, 12,
  28 — saturates at the maximum 16 by round 6–8. Second rest at 28
  rounds: 15, 16, 16, 15. **k=10 spot check at 28 rounds:
  19, 20, 20, 20 of max 20.** HOLDS.
- **Invariants:** zero state not preserved; sum mod 3 preserved
  through theta alone (200/200) but not through one full round
  (52/200) or 28 rounds (69/200, ~random 1/3); rotation symmetry
  0/20; all-equal states do not stay all-equal; the "all column
  sums = 0" subspace is preserved through theta alone (50/50 —
  the structural root, unchanged from v1) but broken by one full
  round (0/50) and by the full 28 rounds (0/50); negation symmetry
  0/50 exact, per-position agreement 0.335 (~random 1/3); iota
  injections distinct across all 28 rounds. HOLDS.
- **Quantum margins (estimates only):** classical collision
  2^224.3; classical preimage 2^448.5 (output-limited); quantum
  preimage (Grover) 2^224.3; quantum collision (BHT) 2^149.5.
  Simon's: no hidden period is evident (round-dependent constants
  and phase shifts break the structure Simon's needs) — an
  assessment, not a measurement. These are generic ideal-permutation
  estimates, not bounds; no quantum break is claimed.

## Test vectors (r3xof_v2.py, 283 trits)

- TV-01 (empty input):
  `TTT01T1T01T0010TT1111TT0T0001TT1T00011T0T0T10TT01T011T0TT1T1101T11101011T10T1001TTTT01TT01000TT1T00110TTT1TTT1T01110T11T1T10T110TT01T1T100T0T1TTT00T0111T01T11T01TT0T01000101001TT11TTT0100T01T001TT0101000TTTTT101T100T00TT1T011T10T00T1T10T0010TTT1T1TT011T10111100T01T1T0T1T1T101T1T000T`
- TV-02 (single null byte):
  `T000TTTT0T01T11T001T1T101T001T00T01TTT1010101001TT10T0001T1T11TT001TT111T111TT1110T1T001011T1TTT10101T101001110101T1010T0000T0T00T0TT1010TT01001TT11TT1T0T00101T01100TT001TT11101TT01T1101T110000T0110000TT11T1T111111T1111T10TT0101111011T1T1T011010100111TTT001011T01T100101111TT1100100T`
- TV-03 (B.A.S. // 87DB-design):
  `101110101TT1T100101001110T0T000T100T101TT01000110T10100110TT01T1001T1TT101TTT1TT011T0000T1T010T10T1T1T0000TT101011T00TT010TTT10100T0111000T11000T1T101T010TT11T1T0T1T1111TT0TT101T000T011101TTT0T1T111TT00T001TT101TT1T11T0TT0010TTTT100TTT00T011T100T0000T0011T11011101TTT0T1TT0T01T0T11T1`

## Limitations (plain)

- **Beam search is a lower bound on attack power.** The true best
  trail could be better than 2^-817.01; a better trail makes the
  attack cheaper, never more expensive. Widths 200 and 1000 were
  run; width 10000 (as in the Row 2 rigorous tests) was not run
  here, and a different seed family could find a cheaper trail.
- **The 28-round differential probability was not measured
  directly** (infeasible at ~2^817 samples). It is the single-trail
  estimate, verified exactly at 2 rounds (ratio 1.07) and by exact
  replay; the 4-round empirical check is below its measurable
  floor and is consistent, not verifying.
- **The S-box weakness is unchanged** (DDT 10/27, LAT 2/3). The
  construction's differential strength rests on diffusion and 28
  rounds. A stronger chi would be the direct fix for the component
  weakness.
- **Cycle checks are bounded** (200 states, 500 steps); the full
  cycle structure of a 3^768-state permutation is infeasible to map.
- **Linear empirical testing covered 7 masks at rounds <= 28**; no
  full linear-trail search was run.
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

- `r3xof_v2.py` — the v2 sponge (NEW; hash_bytes / hash_trits /
  trits_to_str / r3xof_digest; Fix B chi; 28 rounds; 283-trit
  digest). Self-test: ALL PASSED (10/10).
- `r3xof_v2_tests.py` — consolidated integrity battery (sections
  0–6 above); `r3xof_v2_tests.json` — machine-readable results.
- `r3xof_v2_2026-11-20.py` — the 2026-11-20 draft this module
  implements (untouched); digests verified identical.
- `r3xof_v2_beams.py`, `r3xof_v2_challenge_1c_trail_verify.py`,
  `r3xof_v2_challenge_fast.py`, `r3xof_v2_challenge_fast_check.py`
  — the v2 beam / trail / batch machinery the battery is built on.
- `r3xof_v2_challenge_2_linear.py`,
  `r3xof_v2_challenge_3_degree.py`,
  `r3xof_v2_challenge_4_invariants.py`,
  `r3xof_v2_challenge_6_quantum.py` — supporting checks (run).
- This report: `r3xof_v2_report_2026-11-20.md`.
- Prior work (read, not modified): `r3xof_demo.py` (v1),
  `r3xof_challenge_2026-11-19.md` (v1 BROKEN: 2^-68.8 trail),
  `r3xof_fix_test_2026-11-19.md` (Fix B analysis).
