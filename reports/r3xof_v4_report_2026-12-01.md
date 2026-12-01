# r3XOF v4 — integrity report

**Target:** `r3xof_v4.py` (clean module; identical to `r3xof_v3.py` except
the rate/capacity split and the digest length: rate 485 -> 445 trits,
capacity 283 -> 323 trits, digest 283 -> 323 trits).
**Date:** 2026-12-01.
**Method:** every number below was produced by running code in
`~/workspace/ternary-hash/` (consolidated battery `r3xof_v4_tests.py`,
plus the adapted v4 challenge scripts 2, 3, 4, 6 for supporting
checks). Nothing is filled in from memory or expectation. The battery
is the v3 battery adapted, not rewritten: same seeds, same beam
widths, same sample sizes — except the 2-round empirical check, which
runs at 200,000 samples (the v3 report's open item), so every number
is directly comparable to the v3 report
(`r3xof_v3_report_2026-12-01.md`). The battery ran once end-to-end
in 205 s. One number demanded a larger run before concluding (the
2-round empirical ratio, §3c): it was run at 200,000 samples and the
anomaly persisted with the same ratio, so it is reported as a real
measured effect with its mechanism named, not as noise.
**Environment:** Python 3.12.3, numpy 1.26.4 — the same as the v3
report. A shared numpy batch implementation
(`r3xof_v4_challenge_fast.py`) was cross-checked against the new
module before any measurement was trusted: **ALL PASS** — chi table
27/27, permutation agrees at rounds 1, 2, 5, 8, 14, 28 on 12 states,
digests match including multi-block and 600-trit outputs.
Module cost: `torso_permute` ~27 ms/call on this machine (both
versions — measured directly: v3 26.8 ms, v4 27.4 ms, identical
within noise; the v3 report's ~44 ms figure was measured under
different load).

## Overall verdict: NO KNOWN FLAW IN THE TESTS RUN

The capacity growth does what it was supposed to do, and nothing else
moved. The best 28-round low-weight trail found is **2^-809.94** —
bit-for-bit the v3 number, because the permutation is unchanged — now
against the new capacity design target of **2^-256**, a margin of
**+553.9 bits** (v3: 2^-809.94 against 2^-224, +585.9 bits). The
component numbers are unchanged (DDT max 3/27, LAT max 1/3, degree 5),
avalanche sits at random (0.6639 at 28 rounds), and the new 323-trit
digest is uniform (chi2 1.40, p 0.497) with 0 collisions in 4996
samples. The security numbers move exactly as the capacity arithmetic
says: classical collision 2^224 -> **2^256**, quantum (BHT) collision
2^149.5 -> **2^170.6**, Grover preimage 2^224.3 -> **2^256.0**.

**The one finding that needs stating plainly:** the 2-round empirical
check does NOT confirm the single-trail prediction — it measures the
2-round differential at ~2.4x the single-trail probability (48 hits
vs ~20.3 expected in 200,000 samples, ratio 2.36; v3 saw the same
ratio, 5 vs ~2.0, at 20,000 samples). At 200,000 samples that excess
is 6.1 sigma (P ≈ 1e-7 under Poisson noise), so it is systematic, not
a fluctuation. The mechanism is trail clustering: the differential
probability sums over ALL trails sharing the input/output difference,
and the single-trail estimate is a lower bound on it. The measured
2-round differential is 2^-12.02 against the trail's 2^-13.26 — 1.24
bits cheaper. The 28-round differential is likewise somewhat cheaper
than the single-trail 2^-809.94 by an unknown clustering factor, but
the +553.9-bit margin absorbs any plausible clustering many times
over (it would take ~2^554 of extra trails to matter; the diffusion
structure at 28 rounds, 27 active trits, does not support that).
This does not change the PASS verdict, and the report does not
pretend the empirical check confirms the trail — §3c gives the full
reading.

| Challenge | Verdict | Key number (v4) | v3 for comparison |
|---|---|---|---|
| 0. Batch cross-check | **PASS** | permutation + digests agree with the module | PASS |
| 1. Bijectivity | **PASS** | chi 27/27, theta 100/100, permutation 50/50 | PASS |
| 2. DDT / LAT of chi | **PASS** | DDT max 3/27; LAT max 1/3 | PASS: 3/27; 1/3 |
| 3. Differential trails | **PASS** | best 28-round trail 2^-809.94 vs 2^-256 target (+553.9 bits) | PASS: 2^-809.94 (+585.9 vs 2^-224) |
| 4. Diffusion / avalanche | **PASS** | 0.6639 at 28 rounds (random 0.6667); 0/323 positions biased | PASS: 0.6639; 0/283 |
| 5. Cycles / periods | **PASS** (bounded checks) | 0 fixed points, 0 2-cycles, no return in 500 steps | PASS |
| 6. Birthday / statistics | **PASS** | 4996/4996 distinct, 0 collisions; chi2 1.40, p 0.497 | PASS: chi2 1.15, p 0.562 |
| Supporting: linear (empirical) | **HOLDS** (no measurable bias) | masks at/below noise floor at N=100,000 recheck (max 0.0064 vs floor 0.0032) | HOLDS (max 0.0064) |
| Supporting: algebraic degree | **HOLDS** | saturates at 16 by round 6–8; k=10 spot check 20, 19, 20, 20 | HOLDS |
| Supporting: invariants | **HOLDS** | none survives the full permutation | HOLDS |
| Supporting: quantum margins | **Estimates only** | quantum collision 2^170.6 (BHT); no break claimed | 2^149.5 |
| Throughput cost of the growth | **MEASURED** | +6.6% at 1 KB, +6.2% at 10 KB, +3.6% at 1 MB (sponge-only); +9.0% block-count asymptote | — |

**Standing rule unchanged:** real cryptography stays standard binary.
This construction is a demo; "no known flaw in the tests run" is not
"secure", and no finding here changes that.

---

## Design (what v4 is)

768-trit sponge, 16 lanes x 48 trits, rate 445 / capacity 323,
digest 323 trits (~512 bits) squeezed from the RATE ONLY.
Head (ingest + domain separation) -> Torso (28 rounds of
theta -> rho/pi -> chi (x^17 over GF(27)) -> iota) -> Tail (squeeze).
Changes vs v3: the rate/capacity split and the digest length ONLY.
Everything else — theta, rho/pi, chi, iota (3 LFSR trits + round
number as base-3 digits, 7 trits per round), padding (+1, 0*, -1
with unpad()), domain separation (init tag at capacity[0] +
per-block framing trit at capacity[1]), round count (28 =
avalanche saturation x 2) — is byte-for-byte the v3 design. The
permutation was verified identical to v3's on 20 random states
before the battery ran, and the chi table is byte-identical.
Interface: `hash_bytes(data, out_len=323)` -> balanced trits,
`hash_trits`, `trits_to_str` (compact 'T'/'0'/'1'), `r3xof_digest`
(compact string), `r3xof_digest_hex` (128 hex chars). The v3 module
file is untouched; v4 is a separate module, and the v3 test vectors
do NOT carry over (digests differ; new test vectors are in the
Files section).

### Parameter table, v3 vs v4

| Parameter | v3 | v4 |
|---|---|---|
| State | 768 trits (16 x 48) | 768 trits (16 x 48) — unchanged |
| Rate | 485 trits (~769 bits) | **445 trits (~705 bits)** |
| Capacity | 283 trits (~448.5 bits) | **323 trits (~512 bits)** |
| Digest (default) | 283 trits (~448.5 bits) | **323 trits (~512 bits)** |
| Hex display | 57 bytes / 114 chars | **64 bytes / 128 chars** |
| Rounds | 28 | 28 — unchanged |
| Chi | x^17 over GF(27) | x^17 over GF(27) — unchanged |
| Max single-block message | 80 bytes | **73 bytes** (445 trits: 73 bytes = 438 trits + 2 padding) |
| Differential trail target | 2^-224 | **2^-256** (capacity/2 in bits: 323 trits = 511.9 bits) |
| Classical collision | 2^224.3 | **2^256.0** |
| Classical preimage | 2^448.5 (output-limited) | **2^511.9** (output-limited) |
| Quantum preimage (Grover) | 2^224.3 | **2^256.0** |
| Quantum collision (BHT) | 2^149.5 | **2^170.6** |

### Why the digest had to grow with the capacity

The collision bound of a sponge is the minimum of the capacity
bound and the output-length bound. Growing capacity 283 -> 323
trits raises the capacity bound from 2^224 to 2^256 — but a
283-trit digest would still cap collision at 2^224 by output
length alone (birthday on 283 trits is 2^224.6), and the growth
would buy nothing. The digest grows to 323 trits so the output
bound (2^256.3) sits just above the capacity bound (2^256.0) and
the capacity is the binding constraint, as designed.

### The chi (x^17 over GF(27)) — unchanged from v3

GF(27) = GF(3)[t] / (t^3 + 2t + 1). An element is a + b*t + c*t^2,
encoded as the index a + 3*b + 9*c; 0 -> 0. The chi table Y (output
index for each input index) is:

[0, 1, 2, 21, 24, 19, 15, 11, 12, 20, 26, 8, 6, 25, 23, 7, 22, 18,
 10, 4, 13, 5, 9, 17, 3, 16, 14]

**Gate step (before the battery, all exact):** the table in the v4
module was checked byte-identical to v3's, and the full permutation
was checked identical to v3's on 20 random states. DDT max 3/27,
LAT max 1/3, degree 5 — reproduced from the v4 module's own chi by
exact enumeration in §2.

---

## 0. Batch cross-check — PASS

- Chi table == module x^17 chi on 27/27 inputs.
- Batch permutation == module at rounds (1, 2, 5, 8, 14, 28) on 12 states.
- Batch digest == module digest (output 323 trits, 7 msgs incl.
  multi-block); same at 600 trits.
- Domain tag -1 separates from +1.

## 1. Bijectivity of the round function — PASS

- x^17 chi: **27/27** distinct outputs (exhaustive over 3-trit triples).
- chi_step round-trip: **100/100** random states.
- theta round-trip: **100/100** random states.
- Full permutation f (28 rounds) round-trip: **50/50** random states.
- f injective on 50 random states: yes (50 distinct outputs).
- Identical to v3 on every count (same permutation).

## 2. DDT and LAT of x^17 chi — PASS

Method: enumerated all 27 inputs x 27 input differences (DDT) and
all 27x27 mask pairs via additive characters (LAT), exactly as in the
v3 challenge. The chi is unchanged, so these numbers reproduce v3's
exactly — verified, not assumed.

- DDT cell-count distribution (count -> cells):
  {0: 390, 2: 312, 3: 26, 27: 1}. Rows sum to 27.
  The count-27 cell is the trivial zero-difference row.
- **DDT max over NONZERO input differences: 3/27 = 0.1111**.
  The worst differential costs -log2(3/27) = 3.17 bits.
- LAT max |correlation| over nonzero mask pairs: **0.333333 (1/3)**,
  at (1, 1); **130 pairs attain it**.
  Histogram of |c| over all 729 pairs:
  {0.0: 130, 0.111111: 312, 0.222222: 156, 0.333333: 130}
  (plus c(0,0) = 1).

## 3. Differential trail search — PASS (+553.9 bits)

### 3a. Beams by seed class (beam width 200, then 1000 on the binding classes)

Method: beam search over differences; theta, rho/pi and iota are
linear-or-constant on differences, so only chi needs the DDT; trail
probability = product of per-triple DDT transition probabilities.
Seeds: 1536 single-trit; 256 same-column (1,2)/(2,1) pairs (2-trit);
512 (1,1,1)/(2,2,2) triples (3-trit); 32 full columns. All 2,304
low-weight seeds verified theta-invariant (all 16 column sums 0 mod 3).
Same seeds and widths as v3 — and because the permutation is
unchanged, the beam numbers reproduce v3's bit-for-bit.

Best -log2 p by round (identical to v3 — same permutation, same seeds and widths):

| beam | 1r | 2r | 4r | 6r | 8r | 12r | 28r |
|---|---|---|---|---|---|---|---|
| single-trit (w200) | 104.61 | 358.20 | 1106.89 | 2137.11 | 3416.35 | 6215.98 | 17443.95 |
| 2-trit pairs (w200) | 3.17 | 9.51 | 22.77 | 46.72 | 77.25 | 155.08 | 862.41 |
| 2-trit pairs (w1000) | 3.17 | 9.51 | 22.77 | 45.55 | 71.49 | 165.18 | **809.94** |
| 3-trit triples (w200) | 9.51 | 117.29 | 640.91 | 1507.47 | 2814.65 | 5581.16 | 16936.17 |
| 3-trit triples (w1000) | 9.51 | 117.29 | 638.32 | 1498.54 | 2741.74 | 5429.01 | 16449.52 |
| full columns (w200) | 50.72 | 202.88 | 758.20 | 1665.38 | 2930.77 | 5575.65 | 16821.23 |

- **Best 28-round trail: 2^-809.94** (2-trit pair seed: pair col 6,
  rows 30,45, vals 1,2). **Margin above the 2^-256 target: +553.9
  bits** (v3: 2^-809.94 against 2^-224, +585.9 bits — the trail is
  the same; the target moved, so the margin fell by exactly 32 bits, the growth of the
  capacity/2 design target, 256 − 224).
- The binding class is 2-trit pairs, same as v3.

### 3b. Trail replay (exact DDT costs, parent pointers)

Replayed cumulative -log2 p: 1r 6.34, 2r 13.26, 4r 27.11, 6r 47.30,
8r 73.83, 12r 173.27, 28r **809.94** (beam reported 809.94 —
identical). Seed active positions: (486, 1), (726, 2). Final
difference: **27 active trits**; first nonzero position **12** —
the trail does not collide on the 323-trit digest (needs first
nonzero >= 323).

Cost comparison (generic birthday ~1.25 x 3^(n/2)):

| output length | generic birthday | differential (2^809.9) | differential beats generic? |
|---|---|---|---|
| 81 trits | ~2^64.5 | 2^809.9 | No |
| 100 trits | ~2^79.6 | 2^809.9 | No |
| 200 trits | ~2^158.8 | 2^809.9 | No |
| 323 trits | ~2^256.3 | 2^809.9 | No |

The trail beats generic birthday at NO output length (same as v3).

### 3c. Empirical verification (random state pairs, S vs S+seed)

| rounds | predicted p | expected hits | observed hits | ratio observed/predicted |
|---|---|---|---|---|
| 2 | 1.016e-04 (2^-13.26) | ~20.3 in 200,000 | **48** | **2.36** |
| 4 | 6.883e-09 (2^-27.11) | ~0.0 in 100,000 | **0** | — (below floor) |

**This is the finding the v3 report left open, now settled — and it
did not settle as noise.** v3 ran this check at 20,000 samples and
saw 5 hits vs ~2.0 expected (ratio 2.46, a ~2-sigma fluctuation,
P ≈ 0.056), and the report said a 200,000-sample run would settle
it. v4 ran it at 200,000 samples: 48 hits vs ~20.3 expected, ratio
2.36. Under Poisson(20.3) noise, P(X >= 48) ≈ 1.2e-07 — 6.1 sigma.
Two independent sample sizes give the same ratio (2.46, then 2.36),
so the excess is systematic: the true 2-round differential
probability for this seed is ~2.4x the single-trail prediction.

The mechanism is trail clustering, and it is what theory expects:
the differential probability is the sum over ALL trails from the
input difference to the output difference, while the beam reports
the single best trail. The measured 2-round differential is
2^-12.02 against the trail's 2^-13.26 — 1.24 bits cheaper, i.e.
roughly two to three trails of comparable weight contributing.
This check therefore does NOT confirm the trail prediction; it
measures the differential as somewhat cheaper than the single
trail, exactly as clustering predicts.

What it does NOT do is threaten the verdict. The 28-round
differential is likewise somewhat cheaper than the single-trail
2^-809.94 by an unknown clustering factor — but the margin is
+553.9 bits. Clustering would have to contribute ~2^554 of extra
trails to matter, and the diffusion structure at 28 rounds (the
difference spread over 27 active trits) does not support anything
near that. The honest statement is: the 28-round figure is a
single-trail estimate, verified by exact replay, and the true
differential is cheaper than it by a clustering factor that is
~2.4x at 2 rounds and unknown but far below 2^554 at 28 rounds.

- At 4 rounds the predicted probability (2^-27.11) is below the
  measurable floor for 100,000 samples (expected 0.0007 hits), so 0
  observed hits is consistent but NOT a verification. Same
  limitation as v3.

### 3d. Message realisation of the seed

NOT REALIZABLE in a single block: the seed's max position is 726,
which needs a 146-byte message to encode as a single-block integer
difference (max 73 bytes per 445-trit block, down from 80 in v3).
Multi-block realisation was not attempted — at 2^-810 it is moot.

**Verdict: PASS.** The differential break stays closed at the new
design target with 553.9 bits of margin. The trail is unchanged
from v3; the target moved and the margin fell by exactly 32 bits,
the growth of the capacity/2 design target (256 − 224), as designed.

## 4. Diffusion / avalanche — PASS

1-trit flips, 50 trials per round count (batch), mean fraction of
state trits changed (random: 0.6667); identical to v3 (same
permutation):

| rounds | 1 | 2 | 3 | 4 | 6 | 8 | 12 | 28 |
|---|---|---|---|---|---|---|---|---|
| fraction | 0.0831 | 0.1620 | 0.2442 | 0.2969 | 0.3966 | 0.4982 | 0.6505 | **0.6639** |

- Saturates by 12 rounds (0.6505) and sits at random (0.6639) at
  28 rounds.
- Per-position avalanche on 323-trit digests (200 base messages x
  50 flips): mean **0.6667**, min 0.6474 (pos 300), max 0.6854
  (pos 169), std 0.0061. **0 of 323 positions outside [0.64, 0.69].**
  No output position is systematically biased. (v3: mean 0.6667,
  min 0.6519 at pos 34, max 0.6842 at pos 255, std 0.0059, 0 of 283
  outside — same pattern over the longer digest.)

## 5. Cycle / period checks — PASS (bounded checks)

All on the full 28-round permutation unless stated; identical to
v3 (same permutation):

| Check | Result (v4) | v3 |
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
  incl. multi-block) -> **4996 distinct 323-trit digests, 0
  collisions.** Generic birthday bound for 323 trits is 2^256.3,
  so 0 collisions in ~5000 samples is exactly as expected.
  (Identical sample count to v3: 4996 after deduping inputs.)
- Trit frequencies over 1,613,708 trits: {0: 537333, 1: 537823,
  2: 538552} (expected 537903 each). **chi2 = 1.40** (dof 2, 5%
  critical value 5.99); **p = 0.497**. Output trits are uniform.
  (v3: {0: 470714, 1: 471425, 2: 471729}, chi2 = 1.15, p = 0.562.)

## Supporting checks (adapted v4 challenge scripts 2, 3, 4, 6)

These test the same design (the v4 module, verified digest-identical
to the batch implementation). The permutation is unchanged from v3,
so the supporting numbers reproduce v3's — verified, not assumed.

- **Linear (exact LAT + empirical masks):** exact LAT max 1/3, 130
  pairs attain it. Empirical masks, N=20000, noise floor 0.0071:
  max observed 0.0201 (single (400,400), round 28) — the same
  reading v3 saw, because the permutation and the seed are the
  same. It was RECHECKED at N=100,000 with a fresh seed
  (20261201, floor 0.0032): max over all 35 readings 0.0064 (2.0x
  floor), and the (400,400) round-28 mask reads 0.0017 there. The
  0.0201 was sampling noise, not a bias. No linear bias was
  measurable in the full permutation. S-box level LAT max 1/3
  stands (see §2).
- **Algebraic degree (exact GF(3) interpolation, k=8):** degree
  3, 6, 8, 10, 16, 16, 16, 16 across rounds 1, 2, 3, 4, 6, 8, 12,
  28 — saturates at the maximum 16 by round 6–8. Second rest at
  28 rounds: 16, 16, 16, 16. **k=10 spot check at 28 rounds: 20,
  19, 20, 20 of max 20.** HOLDS (identical to v3).
- **Invariants:** zero state not preserved (counts {0: 261, -1: 249,
  1: 258}); sum mod 3 preserved through theta alone (200/200) but
  not through one full round (72/200) or 28 rounds (66/200, ~random
  1/3); chi alone preserves the sum on 61/200; rotation symmetry
  0/20; all-equal states do not stay all-equal; the "all column
  sums = 0" subspace is preserved through theta alone (50/50 — the
  structural root, unchanged from v3) but broken by one full round
  (0/50) and by the full 28 rounds (0/50); negation symmetry 0/50
  exact, per-position agreement 0.332 (~random 1/3); iota injections
  distinct across all 28 rounds. HOLDS (identical to v3).
- **Quantum margins (estimates only):** v4 — classical collision
  2^256.0; classical preimage 2^511.9 (output-limited); quantum
  preimage (Grover) 2^256.0; quantum collision (BHT) 2^170.6.
  v3 for comparison: 2^224.3, 2^448.5, 2^224.3, 2^149.5. (Exact
  figures: 323 trits = 511.9 bits, so BHT is 511.9/3 = 170.6 and
  collision is 511.9/2 = 256.0; the rounded "2^170.7" and "2^512"
  use 512 bits.) Simon's: no hidden period is evident
  (round-dependent constants and phase shifts break the structure
  Simon's needs) — an assessment, not a measurement. These are
  generic ideal-permutation estimates, not bounds; no quantum break
  is claimed.

## Throughput cost of the growth — MEASURED

Same harness for both versions (`hash_bytes`, pure-Python module),
same fixed inputs, same machine. The rate shrink 485 -> 445 trits
means 485/445 = 1.0899x as many absorb blocks per byte, so the
absorb-bound slowdown expectation is +9.0%. The per-permutation
cost is unchanged (~27 ms/call on this machine, both versions —
measured directly: v3 26.8 ms, v4 27.4 ms).

| Input | v3 | v4 | Slowdown (block-count expectation) |
|---|---|---|---|
| empty (0 bytes, 1 block) | 0.0204 s | 0.0200 s | -2.0% (+0.0%) — noise, one block each |
| 1 KB (1024 bytes) | 0.2776 s (3689 B/s, 13 blocks) | 0.2958 s (3462 B/s, 14 blocks) | +6.6% (+7.7%) |
| 10 KB (10240 bytes) | 3.7216 s (2752 B/s, 127 blocks) | 3.9511 s (2592 B/s, 139 blocks) | +6.2% (+9.4%) |
| 1 MB (1,048,576 bytes, sponge only — see note) | 273.4 s (3836 B/s, 12,973 blocks) | 283.1 s (3703 B/s, 14,139 blocks) | +3.6% (+9.0%) |

The measured slowdown sits below the block-count expectation at
small sizes because fixed costs (byte-to-trit conversion, the
squeeze permutation) do not scale with block count and dilute the
absorb difference. At 1 MB the measured slowdown is +3.6% against
the +9.0% block-count expectation — below expectation again, for a
different reason: per-block wall time varied between the two
sequential ~5-minute runs (v3 averaged 21.1 ms/block, v4 20.0
ms/block), which is machine-load variation, not a real speedup —
the permutation is identical and the direct per-call measurement
(v3 26.8 ms, v4 27.4 ms) shows no version difference. The honest
reading is that the wall-clock slowdown sits in the single digits
(+3.6% to +6.6% measured) and the absorb work is +9.0% by block
count; the true steady-state slowdown is bounded by that +9.0%.

**The 1 MB row is sponge-only, and that needs stating.** The first
1 MB attempt ran `hash_bytes` on real bytes and was killed after 20
minutes without finishing the v3 hash — it never left the
byte-to-trit conversion. `bytes_to_balanced_trits` converts the
whole message as ONE big integer and divmods it 6x per byte, which
is O(n^2) in message bits: measured directly, 1.20 s at 10 KB and
115.33 s at 100 KB (96x for a 10x size increase — quadratic, as
expected), extrapolating to ~3 hours at 1 MB per conversion. Both
versions share that conversion byte-for-byte, so a 1 MB
`hash_bytes` run would benchmark the encoding, not the rate
change. The 1 MB row therefore times `hash_trits` on the same
6,291,458-trit vector (the 1 MB byte equivalent, +2 padding
trits) for both versions, with the conversion excluded. The block
counts are identical to the byte route (12,973 vs 14,139). The
conversion cost is a property of the byte encoding shared by v3
and v4, not of the capacity growth — but it is a real limitation
of `hash_bytes` at large inputs, and it is recorded here rather
than hidden behind the sponge numbers. Either way the cost of the
growth is a single-digit percent of throughput, against a 32-bit
rise in the collision bound.

## Test vectors (r3xof_v4.py, 323 trits)

- TV-01 (empty input):
  `1T0T0T0T111T001111T101TT1TTT0T0T110011TT0T1T0011TT1110T0111T01T11T11101TTT101100111T0101T11TTTT001TT1T0101T1T01T0T1001T1T01TT00100T1T0000100TT0TT0001TTT110T0TT0T0111TT101T0T111011101T10T01TT011011T11000TT1TT00110T001T0T0T01T0001TTT11T1100T0TT1001T11T10100T1T1T0T11T010T10100T1001TTTTT1101T100001110010T11T0TT110111T001T0010`
- TV-02 (single null byte):
  `T1T1TT1T101T0010TTT1T0T0TT01T1T100110T0010010T0100100110T0T110T11T0101T1111T1101TT010T1T10TT0T10T010000101TT1110111T1T0101T1011T1T1101T1T00TTT11T0111100T10011TT1011T0T1100100110001110T1110000110011100T0T10T10101T00111T0TT10T01T00010T10000000110110T0T1TT000TT1T01TTT01T01110000T0TTT11T1111010T1T010T1111101101TT1T1111T1TTTTT`
- TV-03 (B.A.S. // 87DB-design):
  `1TT0T0001TT100T0T01T111T1101T1T00110T11T1TT10TT0TT10101010T110T110TTTTT0100TT01111TT1TT1TT01000001T0T0TT1T0T00010T0T10TT0TTTTT100111T100T0TT101110101T1T01011TT011100TTTT110TT0101T100TT110101TTT1010TTT00TTTTT1010111T110111001010TT1T1T101T0T10T0T1T11T010TT0TT111010TT1010TT0T0101010TT0100101TT100000000T1T0T11TT01T0TT1111T010`

Hex display (canonical): 323 trits pack to 64 bytes = 128 hex
characters (same base-3 big-integer packing as v3).

## Limitations (plain)

- **Beam search is a lower bound on attack power.** The true best
  trail could be better than 2^-809.94; a better trail makes the
  attack cheaper, never more expensive. Widths 200 and 1000 were
  run; width 10000 (as in the Row 2 rigorous tests) was not run
  here, and a different seed family could find a cheaper trail.
- **The 28-round differential probability was not measured
  directly** (infeasible at ~2^810 samples). It is the single-trail
  estimate, verified by exact replay. The 2-round empirical check
  now measures the differential at ~2.4x the single-trail
  prediction — trail clustering, not noise — so the true 28-round
  differential is likewise somewhat cheaper than 2^-809.94 by an
  unknown factor. The +553.9-bit margin absorbs any plausible
  clustering, but the report does not claim the trail number is
  the differential number.
- **The component fix did not buy trail margin.** v4's trail
  (2^-809.94, +553.9 bits vs the new target) is identical to v3's
  (2^-809.94, +585.9 bits vs the old target) — the margin fell by
  exactly 32 bits, the growth of the capacity/2 target (256 − 224),
  as designed. The gain from the growth is in the capacity bound,
  not the trail.
- **Cycle checks are bounded** (200 states, 500 steps); the full
  cycle structure of a 3^768-state permutation is infeasible to map.
- **Linear empirical testing covered 7 masks at rounds <= 28**; no
  full linear-trail search was run. The one reading above the
  pattern (0.0201) was rechecked at N=100,000 and resolved as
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

- `r3xof_v4.py` — the v4 sponge (NEW; hash_bytes / hash_trits /
  trits_to_str / r3xof_digest / r3xof_digest_hex; x^17 chi, 28
  rounds; 323-trit digest; rate 445 / capacity 323). Self-test:
  ALL PASSED (11/11).
- `r3xof_v4_tests.py` — consolidated integrity battery (sections
  0–6 above); `r3xof_v4_tests.json` — machine-readable results;
  `r3xof_v4_tests_run.log` — full battery output. Battery
  complete in 205 s.
- `r3xof_v4_challenge_fast.py`,
  `r3xof_v4_challenge_fast_check.py` — the v4 beam / trail / batch
  machinery the battery is built on; cross-check ALL PASS.
- `r3xof_v4_challenge_2_linear.py`,
  `r3xof_v4_challenge_2_linear_recheck.py`,
  `r3xof_v4_challenge_3_degree.py`,
  `r3xof_v4_challenge_4_invariants.py`,
  `r3xof_v4_challenge_6_quantum.py` — supporting checks (run);
  run logs saved alongside.
- `r3xof_v4_throughput.py`, `r3xof_v4_throughput.json` (+
  `r3xof_v4_throughput_1mb.json` — the 1 MB sponge-only
  measurement: v3 273.4 s / 3836 B/s / 12,973 blocks, v4 283.1 s /
  3703 B/s / 14,139 blocks, +3.6% vs +9.0% block-count
  expectation) — the measured cost of the growth.
- This report: `r3xof_v4_report_2026-12-01.md`.
- Prior work (read, not modified): `r3xof_v3.py`,
  `r3xof_v3_report_2026-12-01.md` (v3, for comparison),
  `r3xof_v3_tests.py` (battery adapted for v4).
