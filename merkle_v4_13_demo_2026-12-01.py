#!/usr/bin/env python3
"""Merkle-tree many-time signatures on r3XOF v4.13 -- demo (2026-12-01).

Builds a Merkle tree over Lamport one-time keypairs (323-trit v4
digest), signs, verifies, and runs the tamper tests. Also measures
the one-time-per-leaf property the way the v3 Lamport demo did
(coverage after two signatures on one leaf -- using a standalone
OTS keypair, since the Merkle signer refuses to reuse a leaf).

TREE HEIGHT: measured first, then picked. One OTS keypair costs
~46 s on this VM (measured 2026-12-01), so h=4 (16 leaves, ~12
min) would break the ~10-minute keygen budget and h=3 (8 leaves,
~6 min) is picked. The script re-measures and applies the rule
(h=4 only if a single keypair takes <= 35 s), and reports the
choice honestly either way.

DEMO ONLY: one-time-per-leaf, no public cryptanalysis on the hash.
Production security-bearing use stays standard binary (SPHINCS+).
"""
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import r3xof_v4_13 as F

LOG_PATH = Path(__file__).resolve().parent / "merkle_v4_13_demo_2026-12-01_run.log"
_log_fh = open(LOG_PATH, "w")


def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    _log_fh.write(line + "\n")
    _log_fh.flush()


MSG1 = b"B.A.S. // Merkle demo message one"
MSG2 = b"B.A.S. // Merkle demo message two"
MSG3 = b"B.A.S. // Merkle demo message three (forgery target)"


def packed_bytes(n):
    return max(1, math.ceil(n * math.log2(3) / 8))


def coverage(digests):
    """Per-position distinct values revealed by a list of digests."""
    n1 = n2 = n3 = 0
    log2p = 0.0
    for i in range(F.DIGEST_TRITS):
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
    log("=== Merkle-tree many-time signatures on r3XOF v4.13 -- demo ===")
    # 0. Cross-check: v4.13 unkeyed == v4 unkeyed.
    import r3xof_v4 as V4
    assert F.hash_bytes(b"") == V4.hash_bytes(b"")
    assert F.hash_bytes(b"B.A.S. // 87DB-design") == V4.hash_bytes(b"B.A.S. // 87DB-design")
    log("0. module cross-check: v4.13 unkeyed digest == v4 digest (2 messages) PASS")

    # 1. Measure one OTS keypair, then pick the tree height.
    log("1. measuring one OTS keypair (969 private values, 969 hashes) ...")
    t0 = time.perf_counter()
    sk_probe, pk_probe = F.ots_keygen()
    t_one = time.perf_counter() - t0
    log(f"   one OTS keypair: {t_one:.1f}s")
    height = 4 if t_one <= 35.0 else 3
    log(f"   rule: h=4 iff one keypair <= 35 s (16 leaves would be "
        f"~{16 * t_one:.0f}s); measured {t_one:.1f}s -> h={height} "
        f"({2 ** height} leaves, ~{2 ** height * t_one:.0f}s keygen)")

    # 2. Build the tree.
    log(f"2. building Merkle tree h={height} ({2 ** height} leaves) ...")
    t0 = time.perf_counter()
    mk = F.MerkleKey(height)
    t_keygen = time.perf_counter() - t0
    log(f"   tree keygen wall time: {t_keygen:.1f}s")
    log(f"   root (hex): {F.trits_to_hex(mk.root)}")
    ots_sk_t, ots_pk_t, ots_sig_t = F.ots_pack_size_trits()
    ms_sig_t, ms_pk_t, ms_path_t, ms_tot_t = F.merkle_sig_size_trits(height)
    log(f"   private key ({2 ** height} OTS secret keys): "
        f"{2 ** height * ots_sk_t} trits, "
        f"{2 ** height * packed_bytes(ots_sk_t)} packed bytes")
    log(f"   public key (root): {F.DIGEST_TRITS} trits, "
        f"{packed_bytes(F.DIGEST_TRITS)} packed bytes")
    log(f"   signature: ots {ms_sig_t} trits ({packed_bytes(ms_sig_t)} B) + "
        f"carried pk {ms_pk_t} trits ({packed_bytes(ms_pk_t)} B) + path "
        f"{ms_path_t} trits ({packed_bytes(ms_path_t)} B) = {ms_tot_t} trits "
        f"({packed_bytes(ms_tot_t)} packed bytes, "
        f"{packed_bytes(ms_tot_t) / 256:.1f}x RSA-2048)")

    # 3. Sign message 1 and verify.
    t0 = time.perf_counter()
    sig1 = mk.sign(MSG1, 0)
    t_sign = time.perf_counter() - t0
    log(f"3. sign MSG1 (leaf 0): {t_sign:.2f}s")
    t0 = time.perf_counter()
    ok1 = F.merkle_verify(MSG1, sig1, mk.root)
    t_verify = time.perf_counter() - t0
    log(f"   TEST 1 correct signature verifies: {ok1} (verify {t_verify:.1f}s)")
    assert ok1

    # 4. Tampered message.
    ok2 = F.merkle_verify(b"B.A.S. // Merkle demo message onf", sig1, mk.root)
    log(f"   TEST 2 tampered message fails: {not ok2}")
    assert not ok2

    # 5. Tampered OTS signature: swap in a different private value.
    sig_bad = dict(sig1)
    sig_bad["ots"] = list(sig1["ots"])
    d1 = F.hash_bytes(MSG1)
    wrong_j = ((d1[0] + 1) + 1) % 3
    sig_bad["ots"][0] = mk.ots_sks[0][0][wrong_j]
    ok3 = F.merkle_verify(MSG1, sig_bad, mk.root)
    log(f"   TEST 3 tampered OTS signature (1 value swapped) fails: {not ok3}")
    assert not ok3

    # 6. Tampered authentication path.
    sig_bad2 = dict(sig1)
    sig_bad2["path"] = [list(reversed(p)) for p in sig1["path"]]
    ok4 = F.merkle_verify(MSG1, sig_bad2, mk.root)
    log(f"   TEST 4 tampered authentication path fails: {not ok4}")
    assert not ok4

    # 7. Wrong root.
    wrong_root = list(mk.root)
    wrong_root[0] = -1 if wrong_root[0] != -1 else 0
    if wrong_root == mk.root:
        wrong_root[0] = 1
    ok5 = F.merkle_verify(MSG1, sig1, wrong_root)
    log(f"   TEST 5 wrong root fails: {not ok5}")
    assert not ok5

    # 8. Leaf reuse is refused; a second leaf signs fine.
    try:
        mk.sign(b"second message, same leaf", 0)
        reuse_refused = False
    except ValueError:
        reuse_refused = True
    log(f"   TEST 6 leaf reuse refused: {reuse_refused}")
    assert reuse_refused
    sig2 = mk.sign(MSG2, 1)
    ok6 = F.merkle_verify(MSG2, sig2, mk.root)
    log(f"   TEST 7 leaf 1 signs and verifies: {ok6}; "
        f"remaining leaves: {mk.remaining()}")
    assert ok6

    # 9. One-time-per-leaf, measured on a standalone OTS keypair (the
    #    Merkle signer refuses reuse, so this uses the probe keypair
    #    from step 1 -- the same coverage math as the v3 Lamport demo).
    log("9. one-time-per-leaf, measured (standalone OTS keypair):")
    s_a, d_a = F.ots_sign(MSG1, sk_probe)
    assert F.ots_verify(MSG1, s_a, pk_probe)
    s_b, d_b = F.ots_sign(MSG2, sk_probe)
    n1, n2, n3, log2_tries = coverage([d_a, d_b])
    revealed = n1 + 2 * n2 + 3 * n3
    log(f"   coverage after 2 signatures on one leaf: {n1} positions reveal "
        f"1 value, {n2} reveal 2, {n3} reveal all 3 "
        f"({revealed}/969 private values exposed, {revealed / 969:.1%})")
    d_c = F.hash_bytes(MSG3)
    covered = sum(1 for i in range(F.DIGEST_TRITS) if d_c[i] in (d_a[i], d_b[i]))
    forged = []
    for i in range(F.DIGEST_TRITS):
        if d_c[i] == d_a[i]:
            forged.append(s_a[i])
        elif d_c[i] == d_b[i]:
            forged.append(s_b[i])
        else:
            forged.append([0] * F.DIGEST_TRITS)
    ok_forge = F.ots_verify(MSG3, forged, pk_probe)
    log(f"   forgery attempt on MSG3: {covered}/{F.DIGEST_TRITS} positions "
        f"covered, verify -> {ok_forge}")
    log(f"   expected random messages to try before finding a fully "
        f"covered 3rd message: 2^{log2_tries:.1f}")
    assert not ok_forge
    log("   One-time means one-time: a reused leaf leaks private values "
        "and the forgery bound drops from 2^265.5 (fresh leaf) toward "
        "2^168.8 after three signatures (v3 demo numbers, same math).")

    log("ALL DEMO TESTS PASSED")
    log(f"TIMINGS one_ots_keygen={t_one:.1f}s tree_keygen={t_keygen:.1f}s "
        f"sign={t_sign:.2f}s verify={t_verify:.1f}s")
    log(f"SIZES tree_sk={2 ** height * packed_bytes(ots_sk_t)}B root=64B "
        f"sig={packed_bytes(ms_tot_t)}B packed "
        f"({packed_bytes(ms_tot_t) / 256:.1f}x RSA-2048)")
    _log_fh.close()


if __name__ == "__main__":
    main()
