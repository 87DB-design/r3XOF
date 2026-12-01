# r3XOF — Specification (v4.13)

*///∆π°//ADBe-sign/∆π\\ — Property of B.A.S. / Bean Applied Sciences*

**Status: DEMO.** The verdict of the integrity batteries is
**NO KNOWN FLAW IN THE TESTS RUN** — never "secure", never "proven
secure". Proof of security needs years of public cryptanalysis, which
this construction does not have. Production security-bearing use stays
standard binary (SHAKE256, KMAC, SPHINCS+). The security claims in
§9 are stated as claims, with the measured numbers beside them.

**Current version: v4.13** (2026-12-01). The v4 sponge core, unchanged,
plus a KMAC-style keyed mode and Merkle-tree many-time signatures over
Lamport. Version history is in §10; the full measured reports are in
`reports/`.

**Naming:** v4.13 is the user's name — 3.14 backwards is 41.3, decimal
moved is 4.13.

---

## 1. Parameters

| Parameter | v4.13 / v4 | v3 | v2 |
|---|---|---|---|
| State | 768 trits (16 columns x 48 rows) | same | same |
| Rate | 445 trits (~705 bits) | 485 trits | 485 trits |
| Capacity | 323 trits (~512 bits) | 283 trits | 283 trits |
| Digest (default) | 323 trits (~512 bits) | 283 trits | 283 trits |
| Hex display | 64 bytes / 128 chars | 57 bytes / 114 chars | 57 bytes / 114 chars |
| Rounds | **28** | 28 | 28 |
| Chi | x^17 over GF(27) | x^17 over GF(27) | Fix B |
| Max single-block message | 73 bytes | 80 bytes | 80 bytes |

**28 rounds, not 27.** The round count is set by measurement:
avalanche saturates at 14 rounds, so ROUNDS = saturation x 2 = 28.
**27 is the chi's input count**: the chi takes 3 trits, so it has
3^3 = 27 possible inputs — that is why the DDT/LAT tables are 27x27
and why the hardware chi run tests 27 inputs.

A trit is an element of {-1, 0, +1}, written T / 0 / 1 in the debug
display. All arithmetic is balanced mod 3: `mod3_balanced(v)` maps any
integer to {-1, 0, +1} (residue 2 maps to -1). Addition is carry-free:
`add_r3(a, b) = mod3_balanced(a + b)`.

---

## 2. Byte and trit encoding

**Bytes to trits** (`bytes_to_balanced_trits`): the whole message is
converted as ONE big integer to balanced ternary, 6 trits per byte,
preserving leading zero bytes. (This conversion is O(n^2) in message
bits — see §11. The fast encoder in `experimental/` produces
bit-identical output faster; it is NOT adopted — see README.)

**Trits to bytes / hex** (canonical display): base-3 big-integer
packing. Digit = trit + 1 (so -1 -> 0, 0 -> 1, +1 -> 2), first trit
least-significant, big-endian, fixed length
ceil(n * log2(3) / 8) bytes — 64 bytes / 128 hex characters for a
323-trit digest. Hex is the canonical digest display; the T/0/1
string is the native view for debugging.

---

## 3. The permutation (torso): 28 rounds of theta -> rho/pi -> chi -> iota

The state is 768 trits, indexed `S[y * 16 + x]` for column x in 0..15
and row y in 0..47. One round, in order:

### 3.1 Theta (column parity diffusion)

For each column x, the column parity is the balanced sum down the
column:

```
C[x] = sum_y S[y, x]          (balanced mod 3)
D[x] = C[x-1] - C[x+1]        (indices mod 16, balanced mod 3)
S'[y, x] = S[y, x] + D[x]     (balanced mod 3)
```

Theta is invertible. The "all column sums = 0" subspace is preserved
through theta alone but broken by one full round — that is the
structural root the invariant checks measure.

### 3.2 Rho/pi (triadic phase rotation and lane transposition)

A permutation of the 768 positions with a round-dependent phase:

```
target = (i * 257 + r*(r+1)/2) mod 768
S_next[target] = S[i] + phase_shift
phase_shift = +1 if (i + r) mod 3 == 0
              -1 if (i + r) mod 3 == 1
               0 if (i + r) mod 3 == 2
```

257 is coprime to 768, so the stride is a permutation; the triangular
term r(r+1)/2 makes the transposition round-dependent.

### 3.3 Chi (x^17 over GF(27))

Applied to every disjoint row-triple in every column: rows (0,1,2),
(3,4,5), ..., (45,46,47) — 16 triples per column, 256 triples total.

GF(27) = GF(3)[t] / (t^3 + 2t + 1). An element is a + b*t + c*t^2,
encoded as the index a + 3*b + 9*c; 0 -> 0. The chi is the power map
x -> x^17. Its table Y (output index for each input index) is:

```
Y = [0, 1, 2, 21, 24, 19, 15, 11, 12, 20, 26, 8, 6, 25, 23, 7, 22, 18,
     10, 4, 13, 5, 9, 17, 3, 16, 14]
```

The table was verified against the GF(27) power map computed
independently from the modulus — all 27 entries match x^17 exactly,
and x^26 = 1 on all 26 nonzero elements. x^23 and x^25 are
Frobenius-conjugates of x^17 with identical measured numbers; only
x^17 is used. Measured component numbers (exact enumeration):
DDT max **3/27** (distribution {0: 390, 2: 312, 3: 26, 27: 1}),
LAT max **1/3** (130 of 729 mask pairs attain it), algebraic degree
**5** per coordinate, fixed points [0, 9, 18].

### 3.4 Iota (round-constant injection)

7 trits injected at state positions 0..6, added balanced mod 3:

- 3 LFSR trits: sequence positions r, r+1, r+2 of the LFSR.
- The round number r as base-3 digits, least significant first
  (digit d in {0,1,2} maps to balanced 0, +1, -1). At ROUNDS = 28
  the round numbers run 0..27, so 4 digits are used.

LFSR: seed [1, -1, 0, 1, 1, 1, 0], recurrence
x_{n+3} = (x_{n+1} - x_n) mod 3 (balanced). Measured period **26**,
the maximum for this recurrence. Every round's injection differs.

There is no feedback fold and no tail fold (both were removed in v2:
the fold was a linear half-mirror; the tail fold linearly mixed
capacity trits into the squeezed rate).

---

## 4. The sponge

### 4.1 Padding (pad10*1 analogue)

Append +1, then 0s until the length is rate - 1 mod rate, then a
final -1. A message already block-aligned still gets a full padding
block. `unpad()` reverses it (round-trip tested in the module
self-test).

### 4.2 Absorb

State starts at all zeros. The domain tag is added at capacity[0]
(state position 445). Each 445-trit block is added (balanced) into
state[0:445]; a framing trit is added at capacity[1] (state position
446): +1 for the first block, -1 for continuation blocks. The torso
permutation runs after every block.

### 4.3 Squeeze (XOF)

Output is read from the RATE ONLY. Longer outputs take 445 trits per
block with a permutation between blocks. Default output is 323 trits;
`out_len` is a parameter (`hash_bytes(data, out_len=323)`). The
construction is an XOF: variable output length, same sponge.

### 4.4 Domain tags (capacity[0])

| Tag | Use |
|---|---|
| +1 | Unkeyed message hashing (default) |
| 0 | Keyed mode (v4.13, §5) |
| -1 | Lamport private-value hashing (v4.13, §6) |

### 4.5 Interface

`hash_bytes(data, out_len=323)` -> balanced trits;
`hash_trits(trits, out_len=323, domain_tag=1)`;
`trits_to_str` (compact T/0/1); `r3xof_digest` (compact string);
`r3xof_digest_hex` (canonical hex).

---

## 5. Keyed mode (v4.13, KMAC-style)

`keyed_hash(key: bytes, message: bytes, custom: str = "", out_len: int = 323)`
returns `out_len` balanced trits (default 323, ~512 bits).
Deterministic. Empty key and empty customization are allowed
(length 0, no trits follow). Key, customization, and output longer
than 265,720 (bytes / bytes / trits) raise `ValueError`.

Exact absorbed trit stream, in order (all lengths via
`int_to_balanced_trits(n, 12)`, least significant first):

| # | Field | Trits |
|---|-------|-------|
| 0 | Mode tag: `bytes_to_balanced_trits(b"r3XOF-v4.13-KMAC")` | 96 (16 bytes x 6) |
| 1 | Key length in bytes, 12-trit balanced integer | 12 |
| 2 | Key: `bytes_to_balanced_trits(key)` | 6 per byte |
| 3 | Customization length in bytes, 12-trit balanced integer | 12 |
| 4 | Customization: `bytes_to_balanced_trits(custom.encode("utf-8"))` | 6 per byte |
| 5 | Message: `bytes_to_balanced_trits(message)` | 6 per byte |
| 6 | Output length, 12-trit balanced integer | 12 |

Then the standard pad10*1 inside `hash_trits`, squeezed to `out_len`
trits, with domain tag **0** at capacity[0].

The length prefixes make the key/custom/message boundaries
unambiguous: no two distinct (key, custom, message) triples produce
the same absorbed stream. Binding `out_len` into the stream (field 6,
KMAC-style) means the 100-trit output is NOT a prefix of the
323-trit output for the same inputs.

Tests (battery §7, all 7 pass): deterministic; keyed differs from
unkeyed; key-sensitive; customization-sensitive; empty key/custom
handled and differ from unkeyed; `out_len` bound; a hand-built
absorbed stream (fields 0-6 assembled manually) reproduces
`keyed_hash` exactly. Test vectors are in `TEST_VECTORS.md`.

---

## 6. Merkle-tree many-time signatures over Lamport (v4.13)

### 6.1 One-time signatures (Lamport, ported to the 323-trit digest)

Per digest position there are 3 private values (one per trit value
-1, 0, +1), each a fresh random 323-trit string via `secrets`; the
public key is the v4 hash of each private value with domain tag -1.
Signing reveals, per position, the private value matching that
position's digest trit; verification re-hashes each revealed value
and checks it against the matching public-key entry.

OTS sizes (measured, base-3 big-integer packing):

| | Trits | Packed bytes |
|---|---|---|
| Private key (969 values x 323 trits) | 312,987 | 62,010 |
| Public key (same) | 312,987 | 62,010 |
| Signature (323 values x 323 trits) | 104,329 | 20,670 |

### 6.2 Merkle tree

- **Leaf** = `hash_trits([+1] + flatten(pk), domain_tag=0)` — the
  hash of the full OTS public key (969 entries), with a +1 type trit
  in front.
- **Node** = `hash_trits([-1] + left + right, domain_tag=0)` — a -1
  type trit in front.
- **Public key** = the root (323 trits, 64 bytes packed).
- **Private key** = all OTS secret keys (h=4: 5,007,792 trits,
  992,160 bytes packed).
- **Signature** = leaf index + OTS signature + the full OTS public
  key + authentication path (bottom-up siblings).
- **Verification**: (a) each revealed OTS value must hash (domain
  tag -1) to the matching entry of the carried public key; (b) the
  leaf is the hash of the carried public key; (c) the authentication
  path hashes up to the root. Malformed input fails, never raises.
- **One-time-per-leaf is enforced by the signer**: `sign()` refuses
  a leaf that has already signed, and refuses once all leaves are
  used.

The signature carries the full OTS public key because Lamport only
lets verification recompute the revealed third (323 of 969 entries);
the leaf is the hash of the FULL public key, which the verifier
cannot rebuild from the signature alone. This is the standard Merkle
construction. The carried public key is 62,010 of the 82,935
signature bytes (75%) at h=4 — the price of Lamport; a WOTS-style
scheme would not need it. `ots_pk_from_signature` returns exactly
the 323 revealed entries with `None` in the other two slots per
position.

### 6.3 Measured sizes and timings (demo, h=4, 16 leaves)

| | Measured |
|---|---|
| One OTS keypair (probe) | 20.1 s |
| Tree keygen (16 OTS keypairs) | 587.2 s |
| Sign | 0.02 s |
| Verify | 22.1 s |
| Private key (16 OTS secret keys) | 5,007,792 trits / 992,160 B packed |
| Public key (root) | 323 trits / 64 B packed |
| Signature | 418,608 trits / 82,935 B packed (**324.0x RSA-2048**) |
| Root (hex) | see `TEST_VECTORS.md` |

Signature breakdown: OTS signature 104,329 trits (20,670 B) +
carried public key 312,987 trits (62,010 B) + path 1,292 trits
(256 B). Timings are load-dependent; one OTS keypair measured
20.1 s (fresh boot, idle) to 77.5 s (heavy load) on the build VM.
Do not quote the 587.2 s as a fixed cost.

### 6.4 One-time-per-leaf, measured

Measured on a standalone OTS keypair: coverage after 2 signatures
on one leaf — 99 positions reveal 1 value, 224 reveal 2, 0 reveal
all 3 (547/969 private values exposed, 56.4%). Forgery attempt on
a third message: 197/323 positions covered; verify -> False.
Expected random messages to try before finding a fully covered third
message: 2^287.9 (this run's draw). One-time means one-time: the
key degrades with every reuse.

---

## 7. Rationale (why these choices)

- **Balanced ternary throughout.** The alphabet is {-1, 0, +1}; the
  digest is 323 trits (~512 bits); the S-box is a power map over
  GF(27), characteristic 3; the construction is qutrit-native by
  design. The shape is an ordinary sponge (Keccak/SHAKE shape) and
  the analysis is the standard toolset.
- **28 rounds** because avalanche saturates at 14 — the round count
  is twice saturation, not a guess.
- **x^17 chi** because the chi search (Dec 1, 2026) measured it as
  the strongest candidate that also passes the trail test: DDT 3/27,
  LAT 1/3, degree 5. Summary statistics do NOT determine the trail
  — an annealed table with the same DDT/LAT numbers had a 28-round
  trail of only 2^-192.72, failing the target. x^17 passes both
  tests, which is why it is the chi.
- **Capacity 323 trits** because the collision bound is
  min(capacity/2, digest/2) in bits: 323 trits = 511.9 bits gives
  classical collision 2^256. The digest had to grow with the
  capacity, else the output-length bound would cap collision at
  2^224 and the growth would buy nothing.
- **Lamport + Merkle** because it is the simplest many-time
  signature over the hash, with the one-time property measured
  rather than asserted. The 62 KB carried public key is stated as
  its cost, not hidden.

---

## 8. Version history

- **v2** (2026-11-20): Fix B chi (DDT 10/27, LAT 2/3 — component
  WARNING, unchanged from the broken v1); best 28-round trail
  2^-817.01 vs 2^-224 target (+593.0 bits); avalanche 0.6687;
  classical collision 2^224.3, BHT 2^149.5. The v1 break
  (2^-68.8 at 24 rounds) is closed at the design target.
- **v3** (2026-12-01): chi only — x^17 over GF(27). DDT 3/27,
  LAT 1/3, degree 5 (v2 WARNING fixed). Best 28-round trail
  2^-809.94 vs 2^-224 (+585.9 bits) — equivalent to v2 within beam
  noise; the gain is at the S-box level, not the trail.
- **v4** (2026-12-01): rate/capacity split and digest length only
  (rate 485 -> 445, capacity 283 -> 323, digest 283 -> 323).
  Classical collision 2^224 -> **2^256**, BHT 2^149.5 -> **2^170.6**,
  Grover preimage 2^224.3 -> **2^256.0**. Trail unchanged
  (2^-809.94), margin +553.9 bits vs the new 2^-256 target.
  Throughput cost of the growth: +3.6% to +6.6% measured
  (sponge-only), +9.0% by block count.
- **v4.13** (2026-12-01): v4 core imported unchanged + keyed mode
  (§5) + Merkle-tree Lamport (§6). Battery reproduces v4 exactly.
  Name: 3.14 backwards is 41.3, decimal moved is 4.13.

---

## 9. Security claims (stated as claims)

Verdict: **NO KNOWN FLAW IN THE TESTS RUN.** The battery passes;
the additions pass their tests; none of it is a proof of security.

| Claim | Measured number |
|---|---|
| Best 28-round differential trail | **2^-809.94** vs 2^-256 target, margin **+553.9 bits** (beam width 1000; exact replay 809.94 = beam 809.94) |
| Chi DDT max | **3/27** (dist {0: 390, 2: 312, 3: 26, 27: 1}) |
| Chi LAT max | **1/3** (130 of 729 mask pairs attain it) |
| Chi algebraic degree | **5** |
| Avalanche at 28 rounds | **0.6639** (random 0.6667); 0/323 positions biased |
| Avalanche curve (1/2/3/4/6/8/12/28 r) | 0.0831 / 0.1620 / 0.2442 / 0.2969 / 0.3966 / 0.4982 / 0.6505 / 0.6639 |
| Birthday (4,996 digests) | **4,996 distinct, 0 collisions**; chi2 1.40, p 0.497 |
| Fixed points / 2-cycles (200 states) | 0 / 0; no return in 500 steps (5 states) |
| LFSR period | 26 (maximum) |
| Classical collision | **2^256.0** |
| Classical preimage | **2^511.9** (output-limited) |
| Quantum preimage (Grover) | **2^256.0** (estimate) |
| Quantum collision (BHT) | **2^170.6** (estimate) |

**Trail clustering (measured, not hidden):** the 2-round empirical
check does NOT confirm the single-trail prediction — it measures the
2-round differential at ~2.4x the single-trail probability (48 hits
vs ~20.3 expected in 200,000 samples, ratio 2.36, 6.1 sigma,
P ~ 1.2e-07). The measured 2-round differential is 2^-12.02 against
the trail's 2^-13.26. The mechanism is trail clustering: the
differential probability sums over ALL trails sharing the
input/output difference, and the single-trail estimate is a lower
bound on it. The 28-round differential is likewise somewhat cheaper
than the single-trail 2^-809.94 by an unknown clustering factor, but
the +553.9-bit margin absorbs any plausible clustering many times
over (it would take ~2^554 of extra trails to matter). The 4-round
empirical check is below its measurable floor (0 hits vs ~0.0007
expected) — consistent, not verifying.

The linear 0.0201 reading seen in the first pass was rechecked at
N=100,000 and resolved as sampling noise (max 0.0064). No linear
bias was measurable in the full permutation. Algebraic degree
saturates at 16 by round 6-8. No invariant survives the full
permutation.

---

## 10. Honest limits

- **Demo only, no public cryptanalysis.** The keyed mode and the
  Merkle tree add construction, not proof. A finding that an attack
  fails is evidence, not proof of security.
- **The keyed mode is unreviewed.** Its domain separation (tag 0 +
  mode tag + length prefixes) is designed, not cryptanalyzed. It has
  not been tested against the standard KMAC test vectors (those are
  for SHAKE, not this sponge).
- **The Merkle tree is a demo.** 16 signatures per tree at h=4,
  ~10 minutes and ~1 MB of private key per tree, 82,935-byte
  signatures. A real many-time scheme (XMSS/SPHINCS+) uses WOTS
  precisely to avoid carrying the OTS public key; Lamport forces
  the 62 KB carry. Key management is manual: lose track of which
  leaves are used and the one-time property is gone (the
  implementation refuses reuse only inside one `MerkleKey` object
  in one process).
- **Timings are load-dependent.** Do not quote the 587.2 s tree
  build or the 20.1 s keypair probe as fixed costs.
- **The fast byte-to-trit encoder was not swapped in.** The O(n^2)
  encoder is still in the module: `bytes_to_balanced_trits`
  converts the whole message as one big integer, 1.20 s at 10 KB,
  115.33 s at 100 KB, extrapolating to ~3 hours at 1 MB. It does
  not dominate the OTS/Merkle timings (those hash trit strings
  directly), but `hash_bytes` on large inputs is slow. The fast
  encoder in `experimental/` is output-identical on all tested
  cases; adopting it is a pending decision.
- **Beam search is a lower bound on attack power.** The true best
  trail could be better than 2^-809.94. Widths 200 and 1000 were
  run; width 10000 was not, and a different seed family could find
  a cheaper trail.
- **The 28-round differential probability was not measured
  directly** (infeasible at ~2^810 samples). It is the single-trail
  estimate, verified by exact replay.
- **Cycle checks are bounded** (200 states, 500 steps); the full
  cycle structure of a 3^768-state permutation is infeasible to map.
- **Linear empirical testing covered 7 masks at rounds <= 28**; no
  full linear-trail search was run.
- **Quantum numbers are estimates**, not bounds; Simon's assessment
  (no hidden period evident) is not a measurement.

---

## 11. References

- `reports/r3xof_v2_report_2026-11-20.md` — v2 baseline (Fix B chi).
- `reports/r3xof_v3_report_2026-12-01.md` — v3 (x^17 chi).
- `reports/r3xof_v4_report_2026-12-01.md` — v4 (capacity growth).
- `reports/r3xof_v4_13_report_2026-12-01.md` — v4.13 (keyed mode,
  Merkle-tree Lamport).
- `TEST_VECTORS.md` — test vectors, extracted from the reports.
- `hardware/HARDWARE.md` — the real ibm_fez chi run and the MMD
  synthesis result.
