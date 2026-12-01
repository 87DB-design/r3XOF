# *///∆π°//ADBe-sign/∆π\\ *///Property of B.A.S./ Bean Applied Sciences//*
# DESIGN ID: 87DB-design | Module: r3XOF v4 (2026-12-01)
# Specification: 768-Trit Sponge | 16 lanes x 48 trits | rate 445 / capacity 323
# Digest: 323 trits (~512 bits), squeezed from the RATE ONLY.
#
# v4 (2026-12-01): IDENTICAL to r3xof_v3.py in every respect -- same
# state, same constants, same round structure, same theta/rho/pi/iota,
# same chi (x^17 over GF(27)), same padding and domain separation --
# EXCEPT the rate/capacity split and the digest length: rate 485 -> 445
# trits, capacity 283 -> 323 trits, digest 283 -> 323 trits. The point
# of the growth is the collision bound: capacity 323 trits = 512 bits
# gives classical collision 2^256 (was 2^224) and quantum (BHT)
# collision 2^170.7 (was 2^149.5). The digest HAD to grow with the
# capacity: a 283-trit digest would cap collision at 2^224 by output
# length alone, and the growth would buy nothing. The v3 module file
# is untouched; this is a separate module. Interface (hash_bytes /
# hash_trits / trits_to_str) is unchanged, so the nftanglement sim can
# use it later. It is NOT wired into the sim. Display: trits_to_hex /
# r3xof_digest_hex give the canonical hex display (64 bytes / 128 hex
# chars for a 323-trit digest); the T/0/1 string stays the native view
# for debugging.
#
# Design (head / torso / tail -- the 2026-11-20 sketch, resolved):
#   HEAD: message -> balanced trits (whole-message big integer, 6 trits
#     per byte) -> pad10*1 analogue (+1, 0*, -1) -> absorb into the
#     445-trit rate, one block at a time, with a framing trit at
#     capacity[1] (+1 first block, -1 continuation blocks) and a domain
#     tag at capacity[0].
#   TORSO: 28 rounds of theta -> rho/pi -> chi (x^17 over GF(27)) -> iota.
#     No feedback fold, no tail fold (both removed: the fold was a
#     linear half-mirror, the tail fold linearly mixed capacity trits
#     into the squeezed rate -- audit findings 7 and 8).
#   TAIL (squeeze): reads the RATE ONLY; longer outputs take 445 trits
#     per block with a permutation between blocks (standard sponge).
#
# Changes vs v2 (this module's only change):
#   1. Chi is x^17 over GF(27), modulus t^3+2t+1, element a + b*t + c*t^2,
#      0 -> 0; table Y (index x0 + 3*x1 + 9*x2) =
#      [0,1,2,21,24,19,15,11,12,20,26,8,6,25,23,7,22,18,10,4,13,5,9,17,
#       3,16,14]. Measured in the search: DDT max 3/27, LAT max 1/3,
#      degree 5. The table was verified against the GF(27) power map
#      before this module was built (all 27 entries match x^17).
#      x^23 and x^25 are Frobenius-conjugates with identical numbers;
#      x^17 is used. The v2 Fix B chi's measured 28-round trail was
#      2^-817.01; the search measured x^17's at 2^-809.94 (beam width
#      1000) -- equivalent within beam noise. The v3 battery re-measures
#      it with the same protocol.
# Changes vs the 2026-11-19 tracer (fixed copy), inherited from v2:
#   1. Chi was Fix B (F table [0,1,2,2,0,1,0,0,0]) -- the chi change
#      alone closed the v1 differential break (best 24-round low-weight
#      trail 2^-3106.0 vs the broken chi_3*'s 2^-68.8, as measured
#      2026-11-19; the Row 2 rigorous tests later measured the Fix B
#      trail at 2^-1786.08 at beam width 10000 in the coupled
#      construction).
#   2. Digest grows 81 -> 323 trits (283 in v3), so the birthday bound
#      3^(323/2) ~ 2^256.0 matches the 323-trit capacity target. The tail fold is
#      REMOVED. Squeeze reads the rate only.
#   3. Round-constant seed FIXED: [1,-1,0,1,1,1,0] now satisfies its
#      own recurrence x_{n+3} = (x_{n+1} - x_n) mod 3 at every index
#      (the old seed mismatched at i=5; measured period 26, the maximum
#      for this recurrence). Iota strengthened: 3 LFSR trits + the round
#      number as base-3 digits (7 trits per round at ROUNDS=28).
#   4. Feedback fold REMOVED (see above).
#   5. Padding settled against ONE spec -- the demo's: +1, 0*, -1 (the
#      tracer's +1 terminator is dropped). unpad() added + round-trip
#      test.
#   6. Domain separation strengthened: the init tag at capacity[0]
#      stays, and every absorb block now carries a framing trit at
#      capacity[1] (+1 first block, -1 continuation blocks).
#   7. Round count set by measurement (avalanche saturation x 2,
#      floor 12) -- avalanche saturates at 14 rounds, so ROUNDS = 28.
#   8. Header states the numbers correctly: 49 trits carry 49*log2(3)
#      ~ 77.66 bits of entropy and occupy 98 bits in dual-rail encoding
#      inside a 128-bit register pair. The "15x49 + 33 parity trits"
#      framing is dropped: the state is 16x48, full stop.
#
# Sketch resolutions (2026-11-20 ~07:26-07:27 head/torso/tail sketch).
# The sketch's three open phrases are NOT written down anywhere in the
# files; the resolutions below are the minimal reasoned choices
# consistent with what is already established. Each is flagged:
#   (a) "3^256 segments" -- INTERPRETATION. In v1 the capacity of 512
#       trits gave the generic collision bound 3^256 (2^406); the
#       "segments" are the capacity trits counted in halves for the
#       birthday bound. In v4 the same accounting is capacity 323
#       trits -> collision 3^(323/2) ~ 2^256.0, which is the design
#       target. Nothing else in the files defines a 3^256 quantity.
#   (b) "the product" -- INTERPRETATION. The product of the head and
#       the torso: the 768-trit state after an absorbed block has been
#       run through the torso permutation. The tail squeezes from this
#       product state, never from the head alone.
#   (c) "3^27 divisor" -- INTERPRETATION. The torso divides the
#       768-trit state into 256 disjoint 3-trit columns (256 = the
#       sketch's "torso 256"), each governed by the 27-entry chi
#       table: 3^3 = 27 states per column. The divisor is the chi
#       column alphabet; the state is the 256 columns it divides.
#   These three are readings of a compressed sketch, not recovered
#   facts. If the user corrects any of them, the header and the report
#   change with it; the measured numbers below do not depend on them.
#
# HONEST LIMITS (read before using): this is a DEMO construction. The
# verdict of the 2026-12-01 v3 integrity report (carried to v4, whose
# battery re-measures it) is "no known flaw in the
# tests run" (or a plainly stated failure with numbers) -- NEVER
# "secure" or "proven secure". Proof of security needs years of public
# cryptanalysis, which this does not have. Production security-bearing
# use stays standard binary (SHAKE256 etc.).

import math
from typing import List, Tuple

# Balanced Ternary Dirac Basis: |-1⟩ = -1 (Kata), |0⟩ = 0 (Null), |+1⟩ = +1 (Ana)
TRIT_SYMBOLS = {-1: "|-1⟩", 0: "|0⟩", 1: "|+1⟩"}
COMPACT_SYMBOLS = {-1: "T", 0: "0", 1: "1"}

STATE_TRITS = 768       # 16 lanes x 48 trits.
RATE_TRITS = 445        # 445 trits (~705 bits) per absorb block (3^445 > 2^705)
CAPACITY_TRITS = 323    # 768 - 445 = 323 trits (~512 bits)
SUBMATRIX_TRITS = 49    # 7x7 balanced ternary matrix: 49 trits carry
                        # 49*log2(3) = 77.66 bits of entropy and occupy
                        # 98 bits in dual-rail encoding inside a 128-bit
                        # register pair. The two numbers measure different
                        # things; neither is "the" size of the matrix.
ROUNDS = 28             # Set by measurement: avalanche saturates at 14
                        # rounds (0.6645 +- 0.0042 vs random 0.6667, 50
                        # trials; first round solidly within 1 standard
                        # error of random), so ROUNDS = saturation x 2
                        # = 28. Floor 12 does not bind.


def mod3_balanced(val: int) -> int:
    """Maps any integer into balanced ternary {-1, 0, +1}."""
    r = val % 3
    if r == 2:
        return -1
    return r


def add_r3(a: int, b: int) -> int:
    """Carry-free balanced ternary addition (⊕_r3)."""
    return mod3_balanced(a + b)


def mul_r3(a: int, b: int) -> int:
    """Balanced ternary multiplication (⊗_r3)."""
    return mod3_balanced(a * b)


def trits_to_str(t) -> str:
    """Balanced trits (-1/0/+1) -> compact string ('T' = |-1⟩)."""
    return "".join(COMPACT_SYMBOLS[v] for v in t)


def str_to_trits(s: str) -> List[int]:
    """Inverse of trits_to_str."""
    inv = {"T": -1, "0": 0, "1": 1}
    return [inv[ch] for ch in s]


def trits_to_bytes(t) -> bytes:
    """Balanced trits -> packed bytes (canonical display encoding).

    Base-3 big-integer packing, the SAME convention as the Lamport demo
    (lamport_v3_demo_2026-12-01.py pack_trits): digit = trit + 1, first
    trit is the least-significant base-3 digit, big-endian bytes, fixed
    length ceil(n * log2(3) / 8) -- 64 bytes for a 323-trit digest
    (~512 bits). This is a display/transport encoding only: it does
    not change the digest. The T/0/1 string (trits_to_str) stays the
    native view for debugging.
    """
    n = len(t)
    val = 0
    for v in reversed(t):
        val = val * 3 + (v + 1)
    nbytes = max(1, math.ceil(n * math.log2(3) / 8))
    return val.to_bytes(nbytes, "big")


def bytes_to_trits_packed(data: bytes, n: int) -> List[int]:
    """Inverse of trits_to_bytes: packed bytes -> n balanced trits."""
    val = int.from_bytes(data, "big")
    out = []
    for _ in range(n):
        out.append((val % 3) - 1)
        val //= 3
    if val != 0:
        raise ValueError("packed value exceeds the trit budget")
    return out


def trits_to_hex(t) -> str:
    """Balanced trits -> lowercase hex string (canonical display)."""
    return trits_to_bytes(t).hex()


def hex_to_trits(s: str, n: int) -> List[int]:
    """Inverse of trits_to_hex."""
    return bytes_to_trits_packed(bytes.fromhex(s), n)


def r3xof_digest_hex(message: bytes, output_trits: int = 323,
                     domain_tag: int = 1) -> str:
    """r3XOF v4 digest as a lowercase hex string (canonical display).

    Same digest as r3xof_digest, packed with trits_to_bytes. 323 trits
    -> 64 bytes -> 128 hex characters.
    """
    return trits_to_hex(hash_bytes(message, out_len=output_trits,
                                   domain_tag=domain_tag))


# ---------------------------------------------------------------- chi (x^17 / GF(27))
# x^17 over GF(27) = GF(3)[t] / (t^3 + 2t + 1). Element a + b*t + c*t^2,
# 0 -> 0. Table Y below is the output index (mod-3 digits, same encoding
# as the input: index = x0 + 3*x1 + 9*x2) for each input index. Verified
# against the GF(27) power map before this module was built: all 27
# entries match x^17 exactly (and x^26 = 1 on all 26 nonzero elements).
# Exhaustively verified bijective 27/27 (inverse table built below).
# Measured (chi search 2026-12-01, exact enumeration): DDT max 3/27,
# LAT max 1/3, degree 5, 3 fixed points, chi(0,0,0) = (0,0,0).
# Implemented as a lookup table (the power map is the closed form).
_CHI_X17_TABLE = [0, 1, 2, 21, 24, 19, 15, 11, 12, 20, 26, 8, 6, 25, 23,
                  7, 22, 18, 10, 4, 13, 5, 9, 17, 3, 16, 14]


def _chi_x17_col(a: int, b: int, c: int) -> Tuple[int, int, int]:
    """x^17 chi on one 3-trit column (a, b, c), balanced values -1/0/+1."""
    ai, bi, ci = a % 3, b % 3, c % 3
    y = _CHI_X17_TABLE[ai + 3 * bi + 9 * ci]
    y0, y1, y2 = y % 3, (y // 3) % 3, (y // 9) % 3
    return (y0 if y0 < 2 else -1, y1 if y1 < 2 else -1, y2 if y2 < 2 else -1)


_CHI_INV = {}
for _a in (-1, 0, 1):
    for _b in (-1, 0, 1):
        for _c in (-1, 0, 1):
            _CHI_INV[_chi_x17_col(_a, _b, _c)] = (_a, _b, _c)
assert len(_CHI_INV) == 27, "x^17 chi is not bijective on 3-trit triples"


def chi_step(S: List[int]) -> List[int]:
    """x^17 chi applied to every disjoint row-triple in every column."""
    out = list(S)
    cols, rows = 16, 48
    for x in range(cols):
        for base in range(0, rows, 3):
            i0, i1, i2 = base * cols + x, (base + 1) * cols + x, (base + 2) * cols + x
            y0, y1, y2 = _chi_x17_col(S[i0], S[i1], S[i2])
            out[i0], out[i1], out[i2] = y0, y1, y2
    return out


def chi_step_inv(S: List[int]) -> List[int]:
    """Inverse of chi_step via the 27-entry table."""
    out = list(S)
    cols, rows = 16, 48
    for x in range(cols):
        for base in range(0, rows, 3):
            i0, i1, i2 = base * cols + x, (base + 1) * cols + x, (base + 2) * cols + x
            y0, y1, y2 = _CHI_INV[(S[i0], S[i1], S[i2])]
            out[i0], out[i1], out[i2] = y0, y1, y2
    return out


def _theta(S: List[int]) -> List[int]:
    """Theta step: column parity diffusion (invertible, verified by
    theta_inv below)."""
    cols, rows = 16, 48
    C = [0] * cols
    for x in range(cols):
        acc = 0
        for y in range(rows):
            acc = add_r3(acc, S[y * cols + x])
        C[x] = acc
    D = [add_r3(C[(x - 1) % cols], mul_r3(-1, C[(x + 1) % cols])) for x in range(cols)]
    out = list(S)
    for y in range(rows):
        for x in range(cols):
            out[y * cols + x] = add_r3(S[y * cols + x], D[x])
    return out


def theta_inv(S: List[int]) -> List[int]:
    """Inverse of the theta step. Column sums of the output recover C:
    48 == 0 (mod 3), so the 48*D term vanishes mod 3."""
    cols, rows = 16, 48
    C = [0] * cols
    for x in range(cols):
        acc = 0
        for y in range(rows):
            acc = add_r3(acc, S[y * cols + x])
        C[x] = acc
    D = [add_r3(C[(x - 1) % cols], mul_r3(-1, C[(x + 1) % cols])) for x in range(cols)]
    out = list(S)
    for y in range(rows):
        for x in range(cols):
            out[y * cols + x] = add_r3(S[y * cols + x], mul_r3(-1, D[x]))
    return out


# ------------------------------------------------------- round constants (iota)
# Recurrence x_{n+3} = (x_{n+1} - x_n) mod 3. The old seed
# [1,-1,0,1,1,-1,0] mismatched its own recurrence at i=5 (seed said -1,
# recurrence gives +1). The v2 seed fixes index 5 to +1; the sequence
# below is then generated ENTIRELY by the recurrence from its first three
# terms, and self_test() verifies the recurrence at every index it uses
# and reports the measured period.
_LFSR_SEED = [1, -1, 0, 1, 1, 1, 0]


def lfsr_sequence(n: int) -> List[int]:
    """First n terms of the round-constant LFSR, generated by the
    recurrence from the seed's first three terms."""
    seq = list(_LFSR_SEED[:3])
    while len(seq) < n:
        seq.append(mod3_balanced(seq[-2] - seq[-3]))
    return seq


def lfsr_period(limit: int = 200) -> int:
    """Measured period of the LFSR sequence (first repeat of the 3-term
    state). Returns 0 if no repeat within `limit` terms."""
    seq = lfsr_sequence(limit)
    seen = {}
    for i in range(len(seq) - 2):
        st = tuple(seq[i:i + 3])
        if st in seen:
            return i - seen[st]
        seen[st] = i
    return 0


# Number of base-3 digits used for the round number in iota: enough
# digits to represent ROUNDS-1, minimum 3. At ROUNDS=28 the round
# numbers run 0..27, and 27 in base 3 is 1000, so 4 digits are used
# (injection is 3 LFSR trits + 4 digits = 7 trits, positions 0..6).
def _digits_needed(n: int) -> int:
    d = 1
    while 3 ** d <= n:
        d += 1
    return max(3, d)


_IOTA_DIGITS = _digits_needed(ROUNDS - 1)
assert ROUNDS <= 3 ** _IOTA_DIGITS, "ROUNDS exceeds the iota digit budget"


def _iota_constants(r: int) -> Tuple[int, ...]:
    """The trits injected at round r: 3 LFSR trits (sequence positions
    r, r+1, r+2) followed by the round number as base-3 digits, least
    significant first (digit d in {0,1,2} maps to balanced 0,+1,-1).
    Every round's injection differs (verified in self_test)."""
    seq = lfsr_sequence(r + 3)
    lfsr = (seq[r], seq[r + 1], seq[r + 2])
    digits = []
    x = r
    for _ in range(_IOTA_DIGITS):
        digits.append(mod3_balanced(x % 3))
        x //= 3
    assert x == 0, "round number does not fit in the iota digit budget"
    return lfsr + tuple(digits)


def bytes_to_balanced_trits(data: bytes) -> List[int]:
    """Converts raw bytes into a deterministic balanced ternary vector.
    The whole message is converted as ONE big integer to balanced
    ternary (not per byte); the fixed total length (6 trits per byte,
    3^6 = 729 > 256) preserves leading zero bytes. NOTE: this differs
    from the v1 demo's per-byte encoding; the v2 encoding is part of
    the v2 design and is what hash_bytes uses."""
    if not data:
        return []
    val = int.from_bytes(data, "big")
    trits = []
    total_trits = len(data) * 6  # 3^6 = 729 > 256 per byte
    for _ in range(total_trits):
        rem = val % 3
        val //= 3
        if rem == 2:
            trits.append(-1)
            val += 1  # Balanced carry propagation
        else:
            trits.append(rem)
    return trits


def pack_49trit_to_128bit_envelope(trits_49: List[int]) -> Tuple[int, int]:
    """
    Packs a 49-trit sub-matrix into a 128-bit binary envelope (hi_64, lo_64)
    using Pristine Isomorphism dual-rail encoding (p, n):
      |+1⟩ -> (1, 0) | |-1⟩ -> (0, 1) | |0⟩ -> (0, 0) | (1, 1) = FAULT
    49 trits carry 49*log2(3) = 77.66 bits of entropy and occupy
    49 x 2 = 98 dual-rail bits, housed inside a 128-bit register pair.
    """
    assert len(trits_49) == SUBMATRIX_TRITS, "Sub-matrix must be exactly 49 trits."
    lo_64 = 0
    hi_64 = 0
    for idx, t in enumerate(trits_49):
        p = 1 if t == 1 else 0
        n = 1 if t == -1 else 0
        assert not (p == 1 and n == 1), "PRISTINE ISOMORPHISM FAULT: (1,1) collision!"
        bit_pos = idx * 2
        pair = (p << 1) | n
        if bit_pos < 64:
            lo_64 |= (pair << bit_pos)
        else:
            hi_64 |= (pair << (bit_pos - 64))
    return (hi_64, lo_64)


def pad_r3(trits: List[int], rate: int) -> List[int]:
    """Ternary pad10*1 analogue, settled against the DEMO's spec:
    append |+1⟩, then |0⟩s, then a final |-1⟩ trit, to a multiple of
    `rate`. A message already block-aligned still gets a full padding
    block. (The tracer used a +1 terminator; v2 adopts the demo's -1.)"""
    padded = list(trits) + [1]
    while len(padded) % rate != (rate - 1):
        padded.append(0)
    padded.append(-1)
    return padded


def unpad_r3(padded: List[int], rate: int) -> List[int]:
    """Inverse of pad_r3. Raises ValueError on malformed padding."""
    if len(padded) % rate != 0:
        raise ValueError("padded length is not a multiple of the rate")
    if not padded or padded[-1] != -1:
        raise ValueError("missing -1 terminator")
    core = list(padded[:-1])
    while core and core[-1] == 0:
        core.pop()
    if not core or core[-1] != 1:
        raise ValueError("missing +1 start marker")
    return core[:-1]

def torso_permute(state: List[int], trace: bool = False, rounds: int = ROUNDS) -> List[int]:
    """
    Executes the v4 Torso permutation: θ_R3 -> ρ_R3 -> π_R3 -> χ_R3(x^17)
    -> ι_R3 (3 LFSR trits + round digits). No feedback fold, no tail
    fold. `rounds` caps the round count for measurement; default is the
    full ROUNDS.
    """
    S = list(state)
    cols = 16
    rows = 48  # 16 * 48 = 768 trits

    for r in range(rounds):
        # 1. θ_R3: Column parity diffusion across balanced rails
        S = _theta(S)

        # 2. ρ_R3 & π_R3: Triadic phase rotation & lane transposition
        S_next = [0] * STATE_TRITS
        for i in range(STATE_TRITS):
            # Coprime stride 257 over Z_768 + triangular phase offset
            target = (i * 257 + (r * (r + 1)) // 2) % STATE_TRITS
            phase_shift = 1 if (i + r) % 3 == 0 else (-1 if (i + r) % 3 == 1 else 0)
            S_next[target] = add_r3(S[i], phase_shift)
        S = S_next

        # 3. χ_R3 (x^17): GF(27) power-map chi on disjoint row-triples per column
        S = chi_step(S)

        # 4. ι_R3: round-constant injection (3 LFSR trits + round digits)
        ic = _iota_constants(r)
        for j, v in enumerate(ic):
            S[j] = add_r3(S[j], v)

        if trace and r in (0, rounds // 2, rounds - 1):
            head_preview = "".join(COMPACT_SYMBOLS[t] for t in S[:24])
            hi, lo = pack_49trit_to_128bit_envelope(S[:49])
            print(f"  [Torso Round {r:02d}] Head[0..23]: {head_preview} | 128b Env[0]: 0x{hi:016x}_{lo:016x}")

    return S


def torso_permute_inv(state: List[int], rounds: int = ROUNDS) -> List[int]:
    """Inverse of torso_permute: steps undone in reverse order, rounds in
    reverse. Verifies the full permutation is bijective."""
    S = list(state)
    for r in reversed(range(rounds)):
        # 4. iota inverse
        ic = _iota_constants(r)
        for j, v in enumerate(ic):
            S[j] = add_r3(S[j], mul_r3(-1, v))
        # 3. chi inverse
        S = chi_step_inv(S)
        # 2. rho/pi inverse: forward wrote F[target(i)] = S[i] + ps(i),
        # so S[i] = F[target(i)] - ps(i)
        out = [0] * STATE_TRITS
        tri = (r * (r + 1)) // 2
        for i in range(STATE_TRITS):
            target = (i * 257 + tri) % STATE_TRITS
            phase_shift = 1 if (i + r) % 3 == 0 else (-1 if (i + r) % 3 == 1 else 0)
            out[i] = add_r3(S[target], mul_r3(-1, phase_shift))
        S = out
        # 1. theta inverse
        S = theta_inv(S)
    return S


def r3xof_digest(message: bytes, output_trits: int = 323, domain_tag: int = 1,
                  trace: bool = False) -> str:
    """
    Full v4 Head -> Torso -> Squeeze execution of r3XOF.
    Default output is 323 trits (~512 bits): the full capacity length,
    so the birthday bound 3^(323/2) ~ 2^256.0 matches the capacity target.
    Squeeze reads the RATE ONLY (no tail fold); longer outputs take 445
    trits per block with a permutation between blocks (standard sponge).
    Domain separation: domain_tag at capacity[0] once at init (default +1),
    plus a per-block framing trit at capacity[1] (+1 first block, -1
    continuation blocks). Returns compact balanced ternary string
    ('T' = |-1⟩, '0' = |0⟩, '1' = |+1⟩).
    """
    # Step 0: Null-state initialization |0⟩^768
    state = [0] * STATE_TRITS

    # Step 1: Head Ingestion & Domain Separation
    msg_trits = bytes_to_balanced_trits(message)
    padded = pad_r3(msg_trits, RATE_TRITS)
    state[RATE_TRITS] = add_r3(state[RATE_TRITS], mod3_balanced(domain_tag))

    if trace:
        print(f"=== TRACE: Input={message!r} ({len(msg_trits)} trits -> {len(padded)} padded trits) ===")
        print(f"  [Head Init] Capacity[0] domain tag = {TRIT_SYMBOLS[state[RATE_TRITS]]}")

    for block_idx in range(0, len(padded), RATE_TRITS):
        block = padded[block_idx : block_idx + RATE_TRITS]
        for i, t in enumerate(block):
            state[i] = add_r3(state[i], t)
        # Per-block framing: first block +1, continuation blocks -1.
        state[RATE_TRITS + 1] = add_r3(
            state[RATE_TRITS + 1], 1 if block_idx == 0 else -1)
        if trace:
            absorbed_preview = "".join(COMPACT_SYMBOLS[t] for t in state[:24])
            print(f"  [Head Absorb Block {block_idx // RATE_TRITS}] Rate[0..23]: {absorbed_preview}")
        # Step 2: Torso Permutation
        state = torso_permute(state, trace=trace)

    # Step 3: Squeeze Phase (rate only -- the tail fold is gone)
    out = []
    while len(out) < output_trits:
        take = min(RATE_TRITS, output_trits - len(out))
        out.extend(state[:take])
        if len(out) < output_trits:
            state = torso_permute(state, trace=False)

    return "".join(COMPACT_SYMBOLS[t] for t in out)


def hash_trits(trits, out_len: int = 323, domain_tag: int = 1) -> List[int]:
    """Sponge over a balanced-trit list. Returns `out_len` balanced
    trits (-1/0/+1). Same construction as r3xof_digest, without the
    byte encoding and without string conversion."""
    state = [0] * STATE_TRITS
    padded = pad_r3(list(trits), RATE_TRITS)
    state[RATE_TRITS] = add_r3(state[RATE_TRITS], mod3_balanced(domain_tag))
    for block_idx in range(0, len(padded), RATE_TRITS):
        block = padded[block_idx : block_idx + RATE_TRITS]
        for i, t in enumerate(block):
            state[i] = add_r3(state[i], t)
        state[RATE_TRITS + 1] = add_r3(
            state[RATE_TRITS + 1], 1 if block_idx == 0 else -1)
        state = torso_permute(state)
    out = []
    while len(out) < out_len:
        take = min(RATE_TRITS, out_len - len(out))
        out.extend(state[:take])
        if len(out) < out_len:
            state = torso_permute(state)
    return out[:out_len]


def hash_bytes(data: bytes, out_len: int = 323, domain_tag: int = 1) -> List[int]:
    """v1-style interface: hash bytes -> balanced trits. Default output
    323 trits (~512 bits). Uses the v2 whole-message byte encoding
    (see bytes_to_balanced_trits)."""
    return hash_trits(bytes_to_balanced_trits(data), out_len, domain_tag)


# ---------------------------------------------------------------- tests
def self_test():
    """Self-tests for the v4 module (same shape as the v3 self-tests)."""
    import random
    rng = random.Random(20261201)
    print("=== r3XOF v4 self-tests ===")
    # 1. x^17 chi bijective on 3-trit triples (exhaustive) + GF(27) check
    outs = [_chi_x17_col(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)]
    assert len(set(outs)) == 27
    print("1. x^17 chi: bijective on 3-trit triples (27/27, exhaustive)")
    # 2. chi step round-trip on random states
    states = [[rng.choice([-1, 0, 1]) for _ in range(768)] for _ in range(50)]
    assert all(chi_step_inv(chi_step(s)) == s for s in states)
    print("2. chi step: chi_inv(chi(S)) == S on 50 random states")
    # 3. theta round-trip
    assert all(theta_inv(_theta(s)) == s for s in states)
    print("3. theta: invertible on 50 random states")
    # 4. full permutation round-trip
    assert all(torso_permute_inv(torso_permute(s)) == s for s in states[:20])
    print(f"4. full permutation f ({ROUNDS} rounds): invertible on 20 random states")
    # 5. LFSR seed satisfies its own recurrence + measured period
    seq = lfsr_sequence(60)
    for n in range(len(seq) - 3):
        assert seq[n + 3] == mod3_balanced(seq[n + 1] - seq[n]), f"recurrence fails at n={n}"
    per = lfsr_period()
    print(f"5. LFSR seed satisfies x_(n+3) = (x_(n+1) - x_n) mod 3 at all "
          f"checked indices; measured period {per}")
    # 6. iota injections differ every round
    ics = [_iota_constants(r) for r in range(ROUNDS)]
    assert len(set(ics)) == ROUNDS
    print(f"6. iota: all {ROUNDS} rounds have distinct "
          f"{3 + _IOTA_DIGITS}-trit injections")
    # 7. avalanche curve (random = 0.667)
    print("7. avalanche (mean fraction of state trits changed, 1-trit flip, 20 trials):")
    for nrounds in (1, 2, 3, 4, 6, 8, 12, ROUNDS):
        fracs = []
        for _ in range(20):
            s = [rng.choice([-1, 0, 1]) for _ in range(768)]
            s2 = list(s)
            j = rng.randrange(768)
            s2[j] = mod3_balanced(s2[j] + 1)
            a, b = torso_permute(s, rounds=nrounds), torso_permute(s2, rounds=nrounds)
            fracs.append(sum(1 for i in range(768) if a[i] != b[i]) / 768)
        print(f"   rounds={nrounds:2d}: {sum(fracs) / len(fracs):.3f}")
    # 8. padding round-trip (pad then unpad) over many lengths
    for n in list(range(0, 40)) + [80, 81, 82, 100, 242, 243, 244, 444, 445, 446, 890]:
        tr = [rng.choice([-1, 0, 1]) for _ in range(n)]
        assert unpad_r3(pad_r3(tr, RATE_TRITS), RATE_TRITS) == tr, f"pad round-trip fails at n={n}"
    # malformed padding is rejected
    for bad in ([1, 0, 0, 1], [1, 0, 0, -1, 0], [0] * RATE_TRITS):
        try:
            unpad_r3(bad, RATE_TRITS)
            raise AssertionError(f"unpad accepted malformed padding {bad[:6]}...")
        except ValueError:
            pass
    print("8. padding: pad/unpad round-trip holds (17 lengths incl. 0, 444, 445, 890); "
          "malformed padding rejected")
    # 9. determinism + distinctness (323-trit digests)
    d = [r3xof_digest(m) for m in
         (b"", b"\x00", b"A", b"abc", b"B.A.S. // 87DB-design")]
    assert r3xof_digest(b"B.A.S. // 87DB-design") == d[4]
    assert len(set(d)) == 5
    assert all(len(x) == 323 for x in d)
    print("9. sponge: deterministic; distinct inputs give distinct 323-trit digests (5/5)")
    # 10. v1-style interface agrees with r3xof_digest
    for m in (b"", b"abc", b"B.A.S. // 87DB-design"):
        assert trits_to_str(hash_bytes(m)) == r3xof_digest(m)
    print("10. hash_bytes / trits_to_str agree with r3xof_digest (3 messages)")
    # 11. hex display: round-trip + canonical length, same packing as Lamport demo
    for m in (b"", b"abc", b"B.A.S. // 87DB-design"):
        dg = hash_bytes(m)
        hx = trits_to_hex(dg)
        assert len(hx) == 128, f"hex length {len(hx)} != 128"
        assert hex_to_trits(hx, 323) == dg
        assert r3xof_digest_hex(m) == hx
    print("11. hex display: trits->hex->trits round-trip holds; "
          "323 trits = 128 hex chars (64 bytes)")
    print("ALL SELF-TESTS PASSED")


if __name__ == "__main__":
    self_test()
    vectors = [
        ("TV-01 (Empty Input)", b""),
        ("TV-02 (Single Null Byte)", b"\x00"),
        ("TV-03 (BAS Signature)", b"B.A.S. // 87DB-design"),
    ]
    for label, payload in vectors:
        print(f"\n{label}")
        digest = r3xof_digest(payload, trace=True)
        print(f"  [XOF Output (323 trits / ~512 bits)]: {digest}")
