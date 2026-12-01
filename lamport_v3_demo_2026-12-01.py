# Lamport one-time signatures on r3XOF v3 — demo (2026-12-01)
# Ternary Lamport over the 283-trit digest. DEMO ONLY: one-time means
# one-time (see the two/three-signature leakage measurement below), no
# Merkle tree, no many-time use, and the underlying hash has no public
# cryptanalysis. Production security-bearing use stays standard binary.
#
# Scheme: for each of the 283 digest positions there are 3 private
# values (one per balanced-trit value -1, 0, +1), each a fresh random
# 283-trit string. The public key is the r3XOF v3 hash of each private
# value (domain tag -1, separating key hashing from message hashing,
# which uses the default tag +1). Signing hashes the message to a
# 283-trit digest and reveals, per position, the private value matching
# that position's trit. Verification re-hashes the message and checks
# every revealed value against the matching public-key entry.
#
# Sizes: private key = public key = 849 x 283 trits; signature =
# 283 x 283 trits. Packing below is base-3 big-integer packing
# (digit = trit + 1), ceil(n * log2(3) / 8) bytes.

import math
import secrets
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import r3xof_v3 as F

DIGEST_TRITS = 283
TRIT_VALUES = (-1, 0, 1)

# v3 test vector TV-01 (empty input) from r3xof_v3_report_2026-12-01.md,
# used here as a cross-check that the imported module is v3.
TV01 = ("110TT0000T1TT10T1TTT101011T10111T111T1000T001T0T001010T1T10T00"
        "TTT01T00TT0101T11T0T10T0T11T10T0100111110000T11110001001110T0T0101"
        "T11000T01TTT0TT1010T11T110111000T0T0TT1T1100T11T0TTTT0T0111111011"
        "T0TTT011TT0110TT1111011T0000T000100TTT0TT01TTTT110111110T11TTT01"
        "T1TTT00TTT1110T1TT00001000")

MSG1 = b"B.A.S. // Lamport demo message one"
MSG2 = b"B.A.S. // Lamport demo message two"
MSG3 = b"B.A.S. // Lamport demo message three (forgery target)"


def trit_index(v):
    """Balanced trit -> 0/1/2 index into the per-position triple."""
    return v + 1


def pack_trits(trits):
    """Base-3 big-integer packing: digit = trit + 1, fixed byte length
    ceil(n * log2(3) / 8). Length is recoverable because n is known."""
    n = len(trits)
    val = 0
    for t in reversed(trits):
        val = val * 3 + (t + 1)
    nbytes = (n * 3 + 12) // 8  # ceil(n*log2(3)/8), log2(3) < 1.6
    # exact byte length: smallest b with 256**b > 3**n - 1
    nbytes = max(1, (math.ceil(n * math.log2(3) / 8)))
    return val.to_bytes(nbytes, "big")


def unpack_trits(data, n):
    """Inverse of pack_trits."""
    val = int.from_bytes(data, "big")
    out = []
    for _ in range(n):
        out.append((val % 3) - 1)
        val //= 3
    assert val == 0, "packed value exceeds the trit budget"
    return out


def _rand_trits(n):
    return [secrets.randbelow(3) - 1 for _ in range(n)]


def keygen():
    """Returns (sk, pk): sk[i][j] is the private value for digest
    position i and trit value TRIT_VALUES[j]; pk[i][j] is its hash."""
    sk, pk = [], []
    t0 = time.perf_counter()
    for i in range(DIGEST_TRITS):
        triple_sk = [_rand_trits(DIGEST_TRITS) for _ in range(3)]
        triple_pk = [F.hash_trits(v, domain_tag=-1) for v in triple_sk]
        sk.append(triple_sk)
        pk.append(triple_pk)
        if (i + 1) % 50 == 0:
            print(f"  keygen: {i + 1}/{DIGEST_TRITS} positions "
                  f"({time.perf_counter() - t0:.1f}s)", flush=True)
    return sk, pk, time.perf_counter() - t0


def sign(message, sk):
    """Reveal, per digest position, the private value for that trit."""
    digest = F.hash_bytes(message)
    return [sk[i][trit_index(digest[i])] for i in range(DIGEST_TRITS)], digest


def verify(message, signature, pk):
    """True only if every revealed value hashes to the matching
    public-key entry. Malformed input fails, never raises."""
    if not isinstance(signature, list) or len(signature) != DIGEST_TRITS:
        return False
    digest = F.hash_bytes(message)
    for i in range(DIGEST_TRITS):
        sig = signature[i]
        if (not isinstance(sig, list) or len(sig) != DIGEST_TRITS
                or any(v not in TRIT_VALUES for v in sig)):
            return False
        if F.hash_trits(sig, domain_tag=-1) != pk[i][trit_index(digest[i])]:
            return False
    return True


def count_matches(message, signature, pk):
    """Positions where the revealed value hashes to the right entry
    (used to show exactly where a forgery fails)."""
    digest = F.hash_bytes(message)
    ok = 0
    for i in range(DIGEST_TRITS):
        if F.hash_trits(signature[i], domain_tag=-1) == pk[i][trit_index(digest[i])]:
            ok += 1
    return ok


def coverage(digests):
    """Per-position distinct values revealed by a list of digests.
    Returns (n_1, n_2, n_3, expected_tries_log2): counts of positions
    with 1 / 2 / 3 distinct values revealed, and log2 of the expected
    number of random messages to try before finding one whose digest
    is fully covered at every position."""
    n1 = n2 = n3 = 0
    log2p = 0.0
    for i in range(DIGEST_TRITS):
        k = len({d[i] for d in digests})
        if k == 1:
            n1 += 1
        elif k == 2:
            n2 += 1
        else:
            n3 += 1
        log2p += math.log2(k / 3.0)
    return n1, n2, n3, -log2p


def main():
    print("=== Lamport one-time signatures on r3XOF v3 — demo ===")
    # 0. Cross-check the imported module against the v3 test vector.
    got = F.r3xof_digest(b"")
    assert got == TV01, "module digest does not match v3 TV-01"
    assert len(TV01) == DIGEST_TRITS
    print("0. module cross-check: r3xof_digest(b'') == v3 TV-01 "
          f"({DIGEST_TRITS} trits) PASS")

    # Packing round-trip (sanity, on a random 283-trit string).
    probe = _rand_trits(DIGEST_TRITS)
    assert unpack_trits(pack_trits(probe), DIGEST_TRITS) == probe
    print("0. packing: base-3 pack/unpack round-trip on 283 trits PASS")

    print("1. keygen (849 private values, 849 hashes) ...")
    sk, pk, t_keygen = keygen()
    print(f"   keygen wall time: {t_keygen:.1f}s")

    # Sizes.
    sk_trits = 3 * DIGEST_TRITS * DIGEST_TRITS
    pk_trits = sk_trits
    sig_trits = DIGEST_TRITS * DIGEST_TRITS
    sk_bytes = len(pack_trits([t for triple in sk for v in triple for t in v]))
    pk_bytes = len(pack_trits([t for triple in pk for v in triple for t in v]))
    print(f"   private key: {sk_trits} trits, {sk_bytes} packed bytes "
          f"({sk_trits} bytes as compact chars)")
    print(f"   public  key: {pk_trits} trits, {pk_bytes} packed bytes "
          f"({pk_trits} bytes as compact chars)")
    print(f"   signature:   {sig_trits} trits (packed size measured at sign time)")

    # 2. Sign message 1 and verify.
    t0 = time.perf_counter()
    sig1, d1 = sign(MSG1, sk)
    t_sign = time.perf_counter() - t0
    sig1_bytes = len(pack_trits([t for v in sig1 for t in v]))
    print(f"2. sign MSG1: {t_sign:.2f}s; signature {sig_trits} trits, "
          f"{sig1_bytes} packed bytes ({sig_trits} bytes as compact chars)")
    print(f"   MSG1 digest: {F.trits_to_str(d1)}")
    t0 = time.perf_counter()
    ok1 = verify(MSG1, sig1, pk)
    t_verify = time.perf_counter() - t0
    print(f"   TEST 1 correct signature verifies: {ok1} "
          f"(verify wall time {t_verify:.1f}s)")
    assert ok1, "correct signature must verify"

    # 3. Tampered message.
    ok2 = verify(b"B.A.S. // Lamport demo message onf", sig1, pk)
    print(f"   TEST 2 tampered message fails: {not ok2}")
    assert not ok2

    # 4. Tampered signature: swap in a different private value at
    #    position 0 (the value for a different trit at that position).
    sig_bad = list(sig1)
    wrong_j = (trit_index(d1[0]) + 1) % 3
    sig_bad[0] = sk[0][wrong_j]
    ok3 = verify(MSG1, sig_bad, pk)
    print(f"   TEST 3 tampered signature (1 value swapped) fails: {not ok3}")
    assert not ok3

    # 5. Wrong public key (fresh keypair, one hash of its first entry
    #    is enough to fail fast, but run the full verify for honesty).
    sk2, pk2, _ = keygen()
    ok4 = verify(MSG1, sig1, pk2)
    print(f"   TEST 4 wrong public key fails: {not ok4}")
    assert not ok4

    # 6. One-time property: sign a SECOND message with the same key.
    sig2, d2 = sign(MSG2, sk)
    ok5 = verify(MSG2, sig2, pk)
    print(f"   TEST 5 second message verifies under the same key: {ok5}")
    assert ok5
    n1, n2, n3, log2_tries = coverage([d1, d2])
    revealed = n1 + 2 * n2 + 3 * n3
    print(f"   coverage after 2 signatures: {n1} positions reveal 1 value, "
          f"{n2} reveal 2 values, {n3} reveal all 3 "
          f"({revealed}/849 private values exposed, "
          f"{revealed / 849:.1%})")
    print("   NOTE: two signatures can cover at most 2 of 3 values at any "
          "position, so 'all three covered' is 0 positions after 2 "
          "signatures. The forgery boundary is per-position coverage:")

    # 6b. Forgery attempt on a third message, using only revealed values.
    d3 = F.hash_bytes(MSG3)
    covered = sum(1 for i in range(DIGEST_TRITS)
                  if d3[i] in (d1[i], d2[i]))
    forged = []
    for i in range(DIGEST_TRITS):
        if d3[i] == d1[i]:
            forged.append(sig1[i])
        elif d3[i] == d2[i]:
            forged.append(sig2[i])
        else:
            forged.append([0] * DIGEST_TRITS)  # uncovered: dummy value
    ok_forge = verify(MSG3, forged, pk)
    n_match = count_matches(MSG3, forged, pk)
    print(f"   forgery attempt on MSG3: {covered}/{DIGEST_TRITS} positions "
          f"covered by the two signatures, {DIGEST_TRITS - covered} not; "
          f"verify -> {ok_forge} ({n_match}/{DIGEST_TRITS} positions match)")
    print(f"   expected random messages to try before finding one whose "
          f"digest is fully covered: 2^{log2_tries:.1f}")
    assert not ok_forge

    # 6c. Extension: a THIRD signature, and the cost of a fourth.
    sig3, d3b = sign(MSG3, sk)
    assert d3b == d3
    n1c, n2c, n3c, log2_tries3 = coverage([d1, d2, d3])
    revealed3 = n1c + 2 * n2c + 3 * n3c
    print(f"   after a 3rd signature: {n1c} positions reveal 1 value, "
          f"{n2c} reveal 2, {n3c} reveal all 3 "
          f"({revealed3}/849 private values exposed, "
          f"{revealed3 / 849:.1%})")
    print(f"   expected random messages to try before finding a fully "
          f"covered 4th message: 2^{log2_tries3:.1f}")
    print("   The key degrades with every reuse: one-time means one-time.")

    print("ALL DEMO TESTS PASSED")
    print(f"TIMINGS keygen={t_keygen:.1f}s sign={t_sign:.2f}s "
          f"verify={t_verify:.1f}s")
    print(f"SIZES sk={sk_bytes}B pk={pk_bytes}B sig={sig1_bytes}B packed; "
          f"sig vs RSA-2048 (256 B): {sig1_bytes / 256:.1f}x")


if __name__ == "__main__":
    main()
