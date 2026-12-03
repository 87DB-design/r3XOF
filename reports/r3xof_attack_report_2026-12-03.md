# r3XOF v4.13 attack report — truncated collisions + reduced-round differentials

**Date:** 2026-12-03. **Status:** COMPLETE — all runs finished, all numbers verified from the run outputs.
**Scope:** attack weakened versions of r3XOF v4.13 (the v4 sponge: 768-trit state, 28 rounds of theta → rho/pi → chi x^17 over GF(27) → iota, 323-trit digest) where a break is computable, to measure whether the 28-round margin is real. **A break at reduced rounds or truncated digests is informative, NOT a "v4.13 is broken" headline.** Nothing here touches the full 28-round, 323-trit hash: no full-hash collision, preimage, or distinguisher was found, and none was attempted at full scale (generic cost 2^256).

**Method note:** nothing in `r3xof_v4.py` / `r3xof_v4_13.py` was modified. All attacks import them. Hashing uses the numpy batch implementation `r3xof_v4_challenge_fast.batch_digest`, re-verified on this VM 2026-12-03 (`r3xof_v4_challenge_fast_check.py`: ALL PASS — chi table 27/27, permutation agrees at rounds 1, 2, 5, 8, 14, 28 on 12 states, digests match incl. multi-block). The truncation packing was verified equal to `r3xof_v4.trits_to_hex` on 50 samples at n = 24, 32, 40. Every number below comes from a run done for this report.

---

## 1. Part 1 — truncated-digest collision hunt

Script: `r3xof_attack_collision_trunc_2026-12-03.py`. Results: `r3xof_attack_collision_trunc_2026-12-03.json`.

### 1.1 Truncation (exact definition)

Digest = 323 trits → packed base-3 big integer (digit = trit+1, first trit least significant) → 64 bytes → 128 hex chars = 512 bits. `trunc_n(msg) = int(hex_digest, 16) >> (512 - n)`, i.e. the FIRST n bits of the hex digest. Note: the top bits of the packing are dominated by the TAIL of the squeezed trit stream (last ~26 trits for n=40), so the truncation reads the tail of the digest, not the head. It is still a fixed deterministic n-bit function of the message, which is all a birthday search needs.

### 1.2 Hash speed (measured on this VM)

| implementation | hashes/sec |
|---|---|
| pure-Python `r3xof_v4.hash_bytes` (4-byte inputs) | 46.1 |
| numpy `batch_digest` (B=8192) | 1150 |
| end-to-end search rate (batch + exact packing) | ~420–585 |

The batch path is ~25× the pure-Python path; the exact Horner packing is the remaining bottleneck. At the end-to-end rate, n=40 (~1.3M expected trials) takes ~40 min — feasible in the background, which is why all three sizes were run.

### 1.3 Results

Inputs: sequential 4-byte big-endian counters (deterministic, reproducible). Birthday prediction for mean trials to first collision: E[T] = √(π·2ⁿ/2) = 1.2533·2^(n/2).

| n (bits) | repeat | trials to first collision | birthday mean | ratio measured/predicted | time |
|---|---|---|---|---|---|
| 24 | 1 | 7,731 | 5,134 | 1.51 | 13 s |
| 24 | 2 | 4,451 | 5,134 | 0.87 | 10 s |
| 24 | 3 | 4,493 | 5,134 | 0.88 | 10 s |
| 24 | 4 | 6,317 | 5,134 | 1.23 | 12 s |
| 24 | 5 | 8,543 | 5,134 | 1.66 | 20 s |
| 32 | 1 | 186,914 | 82,135 | 2.28 | 353 s |
| 40 | 1 | 1,124,685 | 1,314,195 | 0.86 | 2,402 s |

**n=24 (5 repeats):** mean 6,307 trials, ratio 1.23 to prediction. For a single run the std is ≈ 0.65 × mean, so the mean of 5 has σ ≈ 1,490; the observed mean is 0.8σ above prediction — consistent with the birthday model. No anomaly.

**n=32 (1 run):** 186,914 trials, ratio 2.28. That is 2.44σ above the birthday mean (σ ≈ 42,900 for n=32) — unusual (p ≈ 1.5% two-sided) on its own. The n=40 run resolves it (see below): a single 2.4σ outlier among 7 runs, with the rest of the data fitting the model, is chance.

**n=40 (1 run):** 1,124,685 trials in 2,402 s, ratio **0.86** — right on the birthday prediction (1,314,195). Colliding pair: inputs 660241 and 1124684 (xor 1784413, Hamming 13 bits — unrelated), truncated digest `0x4ea09c15d8` (first 10 hex chars of both digests match, verified), full digests differ in 210/323 trits. No structure.

**Joint check across all 7 runs:** z-scores per run (birthday mean and std per size) are 0.78, −0.20, −0.18, 0.35, 1.02 (n=24 ×5), 2.44 (n=32), −0.28 (n=40); Σz² = 7.9 on 7 degrees of freedom (p ≈ 0.35). **All 7 runs jointly fit the birthday model.** The n=32 outlier is absorbed — no systematic effect, and the planned chi-square uniformity check on the truncation distribution is not needed: the collision-time data already test the distribution, and they pass.

**Colliding pairs — structure check:** none found. n=24 pairs have input Hamming distances 4–9 bits out of 32 (unrelated counters) and their full digests differ in 202–210 of 323 trits (~64%, random ≈ 2/3 — avalanche working). n=32 pair: inputs 147327 and 186913 (xor 58718, Hamming 10 bits), truncated digest `0x2d3d3325`, full digests differ in 198/323 trits. n=40 pair: inputs 660241 and 1124684 (xor 1784413, Hamming 13 bits), truncated digest `0x4ea09c15d8`, full digests differ in 210/323 trits. Collisions are exactly what the birthday model predicts: unrelated inputs whose digests happen to agree on the truncated bits, with everything else random.

---

## 2. Part 2 — reduced-round differentials

Script: `r3xof_attack_diff_reduced_2026-12-03.py` (+ follow-ups `..._followup_...py`, `..._followup2_...py`). Results: `r3xof_attack_diff_reduced_2026-12-03.json`, `r3xof_attack_diff_followup_2026-12-03.json`, `r3xof_attack_diff_followup2_2026-12-03.json`.

The challenge-1/1b/1c machinery was adapted to the V4 permutation (x^17 chi, 28-round structure, NO feedback fold, NO tail fold). Only the technique was reused; the DDT, round structure and all trail numbers here were computed fresh for v4.

### 2.1 Exact DDT of the v4 x^17 chi

Computed exhaustively from `r3xof_v4._chi_x17_col` (27×27, rows sum to 27). Histogram of cell counts: **{0: 390, 2: 312, 3: 26, 27: 1}**. The 27/27 cell is the trivial zero-difference row (input diff 0 → output diff 0 always). **Max over nonzero input differences: 3/27** (26 cells), matching the battery's DDT max. 390/729 cells are zero (impossible transitions). The DDT is sparse, which is what lets a beam search find low-cost trails — but with max 3/27 (vs the old Fix B chi's 10/27), every active S-box costs at least −log2(3/27) = 3.17 bits.

### 2.2 Beam search — best trail weights (measured)

Beam width 200, greedy best-chi successor + 3 random variants per state from round 2 on (rng seeded 20261203, reproducible). Difference propagation is exact through theta (GF(3)-linear), rho/pi (position permutation; phase shifts cancel) and iota (constants cancel); only chi needs the DDT. A beam search FINDS a trail; the true best could be better, so every weight is a LOWER bound on attack power.

| rounds | seed set A: single-trit (generic) | seed set B: theta-invariant low-weight |
|---|---|---|
| 1 | 104.61 (97 active trits) | 3.17 (2 active trits) |
| 2 | 358.20 (206) | 12.68 (4) |
| 4 | 1109.47 (285) | 29.11 (4) |
| 6 | 2176.32 (378) | 58.23 (8) |
| 8 | 3475.99 (435) | 89.93 (9) |

Seed set A dies immediately: a single-trit difference spreads through theta to ~97 active trits in one round, and the trail costs 104.61 bits at round 1 alone. The attack lives entirely in seed set B — differences whose 16 column sums are all 0 mod 3 pass through theta unchanged (800/800 seeds verified theta-invariant).

The set-B trail (best at 8 rounds, replayed with exact per-round DDT costs — replay 89.93, identical to the beam's 89.93): seed is a (1,2) pair at state positions 12 and 300 (same column 12); per-round replayed costs 3.17 → 12.68 → 29.11 (best-at-4; the extracted 8-round trail's own 4-round prefix is 31.70) → 58.23 → 89.93. Final difference has 9 active trits, first nonzero at position 48 — so this trail collides on any output of length ≤ 48 trits (at 8 rounds, at cost 2^89.93 pairs).

**Comparison with the full-28-round bound:** the battery's best 28-round trail is 2^-809.94. My 8-round measurement (89.93) is consistent with that trajectory: the per-round cost grows as the trail spreads (increments per 2 rounds: 9.5 → 16.4 → 29.1 → 31.7), so reaching ~810 at 28 rounds requires the per-round cost to settle in the 30s in the diffuse regime, which is what the beam shows happening by round 6–8. The differential attack passes the 2^-256 level (where it would beat generic collision security on the full digest) only if the weight stays below 256 — my numbers put that crossing around rounds 18–20 by extrapolation (not measurement). Either way, at 28 rounds the trail is ~2^-810, ~550 bits of margin over the 2^-256 target. The differential attack dies long before 28 rounds — on trail weight alone.

### 2.3 Empirical verification of the trail (is it real, or a Markov artefact?)

Random state pairs (S, S+seed) through the batch permutation; count exact matches of the trail's predicted output difference.

| rounds | predicted p | pairs | expected hits | observed | ratio |
|---|---|---|---|---|---|
| 2 | 1.524e-04 (2^-12.68) | 20,000 | ~3.0 | 4 | 1.31 |
| 4 | 2.868e-10 (2^-31.70) | 100,000 | ~0.00003 | 0 | — |

At 2 rounds the prediction is essentially exact (4 hits vs 3.0 expected; Poisson noise on 3 is ±1.7, so 4 is unremarkable) — the trail is real, as in challenge 1c (ratio 1.01 there). At 4 rounds the prediction is too small to test directly (0 hits is exactly what is expected when 0.00003 are); the 4-round trail is supported by the exact DDT replay and the verified 2-round anchor, not by direct sampling. The 6-round prediction (2^-61.40) was skipped as unmeasurable (would need ~3×10^18 pairs).

### 2.4 The finding that matters: structural prefix collisions (diffusion, not trails)

The first Part 2 run reported a "collision" at 2 rounds on the first 13 trits, found on the very first sampled pair. That looked too lucky for a 2^-12.68 trail — and it was. Follow-up measurements show the hit rate for "output difference zero on the first m trits" for random pairs (S, S+seed):

| rounds | m=3 | m=13 | m=48 |
|---|---|---|---|
| 2 | 1.0000 (20,000/20,000) | 0.6218 | 0.1448 |
| 4 | 1.0000 | 0.0324 | 0.0082 |
| 6 | 0.0707 | 0.0336 | 0.0006 |
| 8 | 0.0393 (≈ random 0.037) | 0.0034 | 0.0002 |
| 10 | — | 0.00025 | 0.00005 |
| 12 | — | 0/20,000 | 0/20,000 |
| 14 | — | 0/20,000 | 0/20,000 |

Random baseline for comparison: 3^-m (m=3: 0.037; m=13: 6.3e-07; m=48: 1.3e-23). At 2 rounds the m=13 rate is ~10^6× random; at 8 rounds it is still ~5,500× random; by 12 rounds it is unmeasurable in 20,000 pairs (< 1.5e-4 at 95% confidence).

**Mechanism (verified by the column arithmetic):** rho/pi maps column x → column x + tri(r) (mod 16), and theta spreads a column's difference only to its two neighbouring columns — so the difference's column support grows slowly and drifts. Starting from column 12, after 2 rounds the difference can only be in columns 12–14, so output positions 0–11 (row 0, columns 0–11) are unreachable: in 20,000 pairs the minimum first-nonzero output-diff position at 2 rounds was 12 — never below. At 4 rounds positions 0–2 are still never reached (min first-nonzero 3); they become reachable around round 6 (m=3 rate falls to ~random by round 8). The "collision" is therefore a **structural diffusion gap**, not a differential-trail success: at 2 rounds, 62% of pairs collide on the first 13 trits and 14.5% on the first 48, for any pair differing by this seed — no trail-following needed.

**Concrete realization (verified):** the seed IS realizable as a difference of two single-block messages (fixed construction: base offset trit above the highest seed position; 62-byte messages, padded-block difference == seed on all 445 trits, verified). That message pair, run through a reduced-round sponge built from `r3xof_v4`'s own functions, collides on the first **48 trits at 2 rounds** (first-nonzero output-diff position 48) — a real, verified break of the 2-round reduced hash on a 48-trit prefix. At 4 rounds the same pair's first-nonzero output-diff position is 5 (no collision); at 6 and 8 rounds it is 2; at the full 28 rounds it is 1. The concrete attack dies between 2 and 4 rounds for this pair; the population rate for the 13-trit prefix dies around rounds 10–12.

### 2.5 Where the attacks die, and what it means for the 28-round margin

| attack | dies at (measured) |
|---|---|
| Differential trail (set B) | weight passes 2^-256 only by extrapolation (~rounds 18–20); measured 89.93 at 8 rounds, battery 809.94 at 28 |
| Structural prefix collision, m=13 | rate unmeasurable by round 12 (was 62% at 2, 3.2% at 4, 3.4% at 6, 0.34% at 8, 0.025% at 10) |
| Structural prefix collision, m=48 | 14.5% at 2 → 0.82% at 4 → 0.06% at 6 → 0.02% at 8 → 0.005% at 10 → 0/20,000 at 12 |
| Concrete message pair (48-trit prefix) | collides at 2 rounds, dead at 4 |

The reduced-round versions are genuinely weak — at 2 rounds a 48-trit prefix collision is a coin flip away, and at 8 rounds a 13-trit prefix collision still costs only ~300 pairs (vs ~1,260 by birthday). But both attack families die well short of 28 rounds: the diffusion gap closes around rounds 10–12 (avalanche saturates at 14 rounds per the battery), and the differential trail weight is ~2^-810 at 28 rounds, ~550 bits past the 2^-256 target. **The 28-round margin is real on both axes measured here.** Nothing in this report weakens the full hash; what it does is locate exactly where the weakened versions stop being breakable.

---

## 3. Files

- `r3xof_attack_collision_trunc_2026-12-03.py` — Part 1 script
- `r3xof_attack_collision_trunc_2026-12-03.json` (+ `.pkl` checkpoints) — Part 1 results
- `r3xof_attack_diff_reduced_2026-12-03.py` — Part 2 script (DDT + beam + trail + empirical + attempts)
- `r3xof_attack_diff_reduced_2026-12-03.json` — Part 2 results (incl. full trail states)
- `r3xof_attack_diff_followup_2026-12-03.py` / `.json` — collision re-verification + hit rates + message realisation
- `r3xof_attack_diff_followup2_2026-12-03.py` / `.json` — diffusion-frontier map (r=2–14) + concrete message pair through reduced-round sponges
- This report: `r3xof_attack_report_2026-12-03.md`

## 4. Open items / caveats

- **Part 1 n=40 is complete** (ratio 0.86; §1.3). The joint chi-square check across all 7 runs (Σz² = 7.9, 7 dof, p ≈ 0.35) replaces the planned uniformity check — the collision-time data already test the distribution, and they pass.
- **Beam search is a lower bound on attack power:** the true best trail could be better than 89.93 at 8 rounds; the 28-round figure (809.94) is the battery's, quoted here only as a consistency check against my own 8-round trajectory, not as my measurement.
- **The 4-round trail is not directly verified by sampling** (prediction 2^-31.70 is too small for 100k pairs); it rests on the exact DDT replay and the verified 2-round anchor.
- **0/20,000 at rounds 12–14** bounds the prefix-collision rate below ~1.5e-4 (95%); it does not prove the rate equals the random baseline (6e-07 for m=13) — distinguishing those would need millions of pairs.
- **DD/twirling-style error suppression is irrelevant here** (classical attack, no quantum hardware involved).
- The structural diffusion gap is a property of this permutation's slow column spread (rho/pi shifts columns by tri(r), theta spreads ±1 column). A future permutation revision that mixed columns faster would close the low-round prefix gap sooner; at 28 rounds it makes no difference.
