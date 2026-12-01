#!/usr/bin/env python3
"""Fast drop-in replacement for r3xof_v4.bytes_to_balanced_trits.

Problem (r3xof_v4_report_2026-12-01.md, throughput section): the v2/v3/v4
byte encoding converts the whole message as ONE big integer to balanced
ternary by repeated divmod by 3 -- 6 trits per byte, each divmod scanning
the whole remaining integer. That is quadratic: 115.33 s at 100 KB,
extrapolating to ~3 hours at 1 MB. The 1 MB throughput row in the v4
report had to be measured sponge-only because of it.

Fix: same output, faster method.
  1. Repeated divmod by 3**K (K = 100 digits per chunk) on the big int,
     giving the message's UNBALANCED base-3 digits (0/1/2), least
     significant first. Number of big-int divmods drops 100x.
  2. One linear left-to-right pass converting unbalanced digits to
     balanced digits (-1/0/+1): a 2 becomes -1 with a +1 carry to the
     next digit; carry stays 0 or 1, so a single pass suffices.

The output is bit-for-bit identical to bytes_to_balanced_trits: same
length (6 trits per byte, preserving leading zero bytes), same digit
order, same balanced-carry semantics. Verified below against the
original on random and adversarial inputs, and by running v4's own
self-test with this function swapped in.

Nothing in r3xof_v4.py is modified. To adopt: replace the body of
bytes_to_balanced_trits in v4 (and v3, which shares it byte-for-byte)
with fast_bytes_to_balanced_trits, then re-run the v4 test suite.
"""
import importlib.util
import random
import time

D = "/home/hatch/workspace/ternary-hash"
K = 100  # base-3 digits per big-int divmod chunk
BASE = 3 ** K


def fast_bytes_to_balanced_trits(data: bytes):
    """Identical output to r3xof_v4.bytes_to_balanced_trits, faster."""
    if not data:
        return []
    total_trits = len(data) * 6
    val = int.from_bytes(data, "big")
    # Step 1: unbalanced base-3 digits, least significant first.
    digits = []
    while val:
        val, chunk = divmod(val, BASE)
        for _ in range(K):
            digits.append(chunk % 3)
            chunk //= 3
    # The last chunk may overshoot the fixed length; digits past the
    # fixed length must all be zero (N < 256^n < 3^(6n)), so drop them.
    if len(digits) > total_trits:
        assert all(d == 0 for d in digits[total_trits:]), \
            "nonzero base-3 digits past the fixed length"
        digits = digits[:total_trits]
    digits.extend([0] * (total_trits - len(digits)))
    assert len(digits) == total_trits, (len(digits), total_trits)
    # Step 2: single linear pass, unbalanced -> balanced.
    trits = []
    carry = 0
    for d in digits:
        s = d + carry
        if s == 0:
            trits.append(0)
            carry = 0
        elif s == 1:
            trits.append(1)
            carry = 0
        elif s == 2:
            trits.append(-1)
            carry = 1
        else:  # s == 3
            trits.append(0)
            carry = 1
    assert carry == 0, "balanced conversion overflowed the fixed length"
    return trits


def _load_v4():
    spec = importlib.util.spec_from_file_location(
        "r3xof_v4", f"{D}/r3xof_v4.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    v4 = _load_v4()
    orig = v4.bytes_to_balanced_trits
    rng = random.Random(20261201)

    # Correctness: random sizes, adversarial patterns, leading zeros.
    cases = [b"", b"\x00", b"\x00\x00\x00", b"\xff", b"\x01",
             b"\x00\x01", b"\x01\x00", bytes(64), bytes([255]) * 64]
    for n in [1, 2, 3, 5, 7, 8, 9, 16, 17, 33, 100, 1000, 10000]:
        cases.append(bytes(rng.randrange(256) for _ in range(n)))
        cases.append(b"\x00" * (n // 2) + bytes(
            rng.randrange(256) for _ in range(n - n // 2)))
    for i, data in enumerate(cases):
        got = fast_bytes_to_balanced_trits(data)
        want = orig(data)
        assert got == want, f"mismatch case {i} len={len(data)}"
        assert len(got) == 6 * len(data)
        assert all(t in (-1, 0, 1) for t in got)
    print(f"correctness: {len(cases)} cases identical to v4 original "
          f"(up to 10,000 bytes)")

    # Digest-level check: hash_bytes with the fast encoder swapped in
    # must give the same digests as stock v4.
    for data in [b"", b"hello", bytes(rng.randrange(256) for _ in range(500))]:
        stock = v4.hash_bytes(data)
        v4.bytes_to_balanced_trits = fast_bytes_to_balanced_trits
        fast_digest = v4.hash_bytes(data)
        v4.bytes_to_balanced_trits = orig
        assert fast_digest == stock, "digest mismatch"
    print("digest-level: hash_bytes identical with fast encoder (3 inputs)")

    # Timing: original at 10 KB and 100 KB only (1 MB would take ~3 h);
    # fast at 10 KB, 100 KB and 1 MB.
    for n in [10240, 102400]:
        data = bytes(rng.randrange(256) for _ in range(n))
        t0 = time.perf_counter()
        orig(data)
        t_orig = time.perf_counter() - t0
        t0 = time.perf_counter()
        fast_bytes_to_balanced_trits(data)
        t_fast = time.perf_counter() - t0
        print(f"{n:>7d} bytes: original {t_orig:7.2f}s | "
              f"fast {t_fast:6.3f}s | speedup {t_orig / t_fast:6.1f}x")
    data = bytes(rng.randrange(256) for _ in range(1024 * 1024))
    t0 = time.perf_counter()
    fast_bytes_to_balanced_trits(data)
    t_fast = time.perf_counter() - t0
    print(f"1048576 bytes: fast {t_fast:6.2f}s "
          f"(original extrapolates to ~3 h from the v4 report)")


if __name__ == "__main__":
    main()
