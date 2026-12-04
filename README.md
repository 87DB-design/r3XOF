# r3XOF — a balanced-ternary sponge hash (XOF)

**r3XOF** is a sponge hash that speaks balanced ternary. The state is
768 trits, the digest is 323 trits (~512 bits), the S-box is the
power map x^17 over GF(27), and it runs 28 rounds. It is also an XOF:
variable output length from the same sponge. The shape is an ordinary
sponge (Keccak/SHAKE shape); the alphabet is what is different.

**Current version: v4.13** (2026-12-01) — the v4 sponge core, unchanged,
plus a KMAC-style keyed mode and Merkle-tree many-time signatures
over Lamport. See `SPEC.md` for the full specification and
`reports/` for the measured integrity reports.

> **This is a demo, not a production hash.** The verdict of every
> integrity battery run so far is **NO KNOWN FLAW IN THE TESTS RUN**
> — never "secure". There is no public cryptanalysis yet. Production
> security-bearing use stays standard binary (SHAKE256, KMAC,
> SPHINCS+).

## The claims, stated plainly

| Claim | Measured number |
|---|---|
| Best 28-round differential trail | 2^-809.94 vs 2^-256 target — **+553.9 bits** of margin |
| Chi DDT max / LAT max / degree | **3/27** / **1/3** / **5** |
| Avalanche at 28 rounds | **0.6639** (random 0.6667), 0/323 positions biased |
| Birthday (4,996 digests) | 4,996 distinct, 0 collisions; chi2 1.40, p 0.497 |
| Classical collision / preimage | **2^256** / **2^512** |
| Quantum collision (BHT) / preimage (Grover) | **2^170.6** / **2^256** (estimates) |

One measured caveat, stated in the open: the 2-round differential
runs ~2.4x the single-trail prediction (48 hits vs ~20.3 expected in
200,000 samples) — trail clustering, systematic, not noise. The
28-round differential is likewise somewhat cheaper than the
single-trail 2^-809.94 by an unknown factor. The +553.9-bit margin
absorbs any plausible clustering many times over. See `SPEC.md` §9.

## What v4.13 adds over v4

- **Keyed mode** (`keyed_hash`): KMAC-style — mode tag, length
  prefixes for key/customization/output, domain tag 0. Deterministic;
  keyed output differs from unkeyed; `out_len` is bound into the
  stream. All 7 battery checks pass.
- **Merkle-tree many-time signatures** over Lamport on the 323-trit
  digest: 16 signatures per tree (h=4), public key is the 64-byte
  root, sign 0.02 s, verify ~22 s. The signature is 82,935 bytes —
  three quarters of it is the full one-time public key carried inside
  it, which Lamport forces. Tree keygen ~10 minutes, private key
  ~1 MB. One-time-per-leaf is enforced by the signer and measured:
  two signatures on one leaf expose 56.4% of its private values.

## Layout

```
r3xof_v4.py                  v4 sponge (the core; v4.13 imports it)
r3xof_v4_13.py              v4.13: v4 core + keyed mode + OTS/Merkle
r3xof_v4_tests.py           v4 integrity battery (205 s)
r3xof_v4_13_tests.py        v4.13 battery: v4 battery + keyed + Merkle (405 s)
r3xof_v4_tests.json         v4 battery results (kept as evidence)
r3xof_v4_13_tests.json      v4.13 battery results (kept as evidence)
lamport_v3_demo_2026-12-01.py    v3 Lamport one-time demo
merkle_v4_13_demo_2026-12-01.py  v4.13 Merkle demo (h measured, then picked)
SPEC.md                     the specification
TEST_VECTORS.md             test vectors, extracted from the reports
reports/                    the four version integrity reports (v2, v3, v4, v4.13)
hardware/                   the real ibm_fez chi run + MMD synthesis
experimental/               the fast byte-to-trit encoder (NOT adopted — see below)
lean/                       Lean 4 formalization of the chi S-box (permutation, DDT, LAT, degree)
```

## Running it

Requires Python 3.12 (standard library only for the modules; the
batteries use numpy).

```sh
python3 r3xof_v4_13.py            # module self-test (includes one OTS keygen
                                  # and a Merkle h=1 round-trip; a few minutes)
python3 r3xof_v4_13_tests.py      # full battery, ~405 s, writes r3xof_v4_13_tests.json
python3 r3xof_v4_tests.py         # v4 battery, ~205 s
python3 merkle_v4_13_demo_2026-12-01.py   # Merkle demo, h=4, ~10 min keygen
```

Quick check in Python:

```python
from r3xof_v4_13 import r3xof_digest_hex, keyed_digest_hex
r3xof_digest_hex(b"B.A.S. // 87DB-design")   # 128 hex chars, canonical display
keyed_digest_hex(b"key", b"message", "test")
```

Hex is the canonical digest display; T/0/1 (T = -1) is the native
view for debugging.

## Formal verification (Lean)

The chi S-box (x ↦ x¹⁷ over GF(27)) is formally proved in Lean 4
in `lean/` — core Lean only, no Mathlib, toolchain Lean 4.36.0.
`lake build` passes (20/20 jobs); every proof is kernel `decide`,
zero `sorry`, zero `native_decide`, and `#print axioms` for each
headline theorem shows `[propext, Quot.sound]` only.

- **Permutation** (`chi_permutation`) — the chi is a bijection of GF(27).
- **DDT max 3/27** (`ddt_le_three`, tight) — differentially 3-uniform.
- **LAT max 1/3** (`lat_le`, tight) — max linear correlation 1/3.
- **Algebraic degree 5** (`chi_degree_five`) — each output trit equals
  its canonical polynomial on all 27 inputs, degree 5 attained.

The GF(27) field model itself (GF(3)[t]/(t³+2t+1), digit-triple
encoding) was already formalized in Lean by jpascher in
T0-Time-Mass-Duality; the S-box layer and the DDT/LAT/degree proofs
are new here. `lean/lat_degree_check_2026-12-03.py` is the Python
ground-truth computation the formalization was checked against
before proving.

## How to attack this

Public cryptanalysis is invited — it is the one thing this
construction does not have and most needs. Concrete targets, in
order of value:

1. **Find a better differential trail than 2^-809.94 at 28 rounds.**
   Beam widths 200 and 1000 were run; width 10000 was not, and a
   different seed family could find a cheaper trail. The beam search
   is a lower bound on attack power. Note the measured trail
   clustering: the true 2-round differential is ~2.4x the
   single-trail prediction — how does clustering grow with rounds?
2. **Break the keyed mode's domain separation.** The mode tag,
   length prefixes, and domain tag 0 are designed, not
   cryptanalyzed. Find two distinct (key, custom, message) triples
   that produce the same absorbed stream, or a keyed output that
   collides with an unkeyed one.
3. **Find a collision below the 2^256 bound**, or a preimage below
   2^512. The birthday check ran 4,996 digests with 0 collisions;
   the bound itself is untested at scale, as expected.
4. **Algebraic attacks on x^17.** Degree saturates at 16 by round
   6-8; interpolation degree, Groebner resistance, and algebraic
   immunity of the chi have not been measured. A smarter algebraic
   attack is an open direction.
5. **Invariant / rotational / integral attacks.** No invariant
   survives the full permutation in the checks run; a full
   linear-trail search was not run (7 masks only, empirical).

If you find anything, open an issue with the numbers — the reports
record corrections plainly, including the ones that went against the
authors (the 2-round clustering finding, the v2 component WARNING,
the linear 0.0201 reading that resolved as noise).

## What's open

- **Public cryptanalysis** — none yet. That is the gap that matters
  most.
- **Deeper cryptanalysis here** — trail-clustering follow-up as
  rounds grow, algebraic/invariant/rotational/integral attacks, and
  one more chi hunt judged by the trail, not by summary statistics.
- **Fast-encoder swap, undecided.** `experimental/bytes_to_trits_fast_2026-12-01.py`
  replaces the O(n^2) byte-to-trit conversion (1.20 s at 10 KB,
  115.33 s at 100 KB, ~3 h at 1 MB) with a chunked divmod + one
  linear pass. Output is proven identical on all tested cases, but
  the swap changes the encoding function, so it stays out of the
  modules until the author decides.
- **MMD chi on hardware, not yet run.** The direct-synthesis MMD
  circuit (5 qubits, 130 CZ with layout) is projected to score
  ~0.3-0.5 on ibm_fez vs the arithmetic build's measured 0.122 —
  a prediction, not a measurement. See `hardware/HARDWARE.md`.
- **Capacity past 323 trits** would raise the collision bound past
  2^256, but that is past any standard target and costs speed; not
  planned.

## Attribution

Anthony Bean / B.A.S. (Bean Applied Sciences), 2026. MIT license —
see `LICENSE`.

The construction grew out of the 42...43 prime-family hunt and the
balanced-ternary work around it; the chi search, the quantum chi
analysis, and the hardware runs are all recorded in `reports/` and
`hardware/`.
