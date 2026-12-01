# *///∆π°//ADBe-sign/∆π\\ *///Property of B.A.S./ Bean Applied Sciences//*
# DESIGN ID: 87DB-design | Module: r3XOF v4.13 (2026-12-01)
# Version name: v4.13 -- the user's naming: 3.14 backwards is 41.3,
# decimal moved is 4.13. Built on the v4 base, with two construction
# additions (keyed mode, Merkle-tree many-time signatures).
#
# BASE (unchanged from r3xof_v4.py, imported, never copied or edited):
#   768-trit sponge state, rate 445 / capacity 323 trits, digest 323
#   trits (~512 bits), x^17 chi over GF(27), 28 rounds. The v4 module
#   file is untouched; this module imports it and re-exports its
#   interface. The original bytes_to_balanced_trits encoder is kept
#   (the fast encoder in bytes_to_trits_fast_2026-12-01.py is a
#   separate pending decision and is NOT swapped in here).
#   Display: hex is canonical (trits_to_hex / r3xof_digest_hex),
#   T/0/1 (trits_to_str) is the debug view, as in v3/v4.
#
# ADDITION A -- Keyed mode (KMAC-style) with domain separation.
#   keyed_hash(key, message, custom="", out_len=323). See the
#   KEYED-MODE LAYOUT section below for the exact byte/trit layout.
#   Domain tag 0 at capacity[0] (unkeyed uses +1, Lamport key hashing
#   uses -1), plus a mode tag in the absorbed stream.
#
# ADDITION B -- Merkle-tree many-time signatures over Lamport.
#   The v3 Lamport demo is ported to the 323-trit v4 digest. A Merkle
#   tree over 2^h one-time keypairs turns the one-time scheme into a
#   many-time one (h signatures, one per leaf). The public key is the
#   tree root (323 trits, 64 bytes packed). One-time-per-leaf is
#   ENFORCED by the signer: a leaf is never signed twice.
#
#   DEVIATION FROM THE TASK SKETCH (stated plainly, not hidden): the
#   sketch said "verification recomputes the OTS public key from the
#   signature". For Lamport that is only partly possible: a signature
#   reveals ONE of the three private values per digest position, so
#   only the 323 revealed public-key entries can be recomputed from
#   it. The leaf is the hash of the FULL one-time public key (969
#   entries), which the verifier cannot rebuild from the signature
#   alone. The correct standard construction (Merkle's original
#   scheme) therefore carries the full OTS public key inside the
#   Merkle signature, and verification (a) checks each revealed
#   signature value against the matching entry of the carried public
#   key, (b) hashes the carried public key to the leaf, (c) walks
#   the authentication path to the root. The carried public key is
#   what makes the Merkle signature large (~62 KB packed on top of
#   the ~20.7 KB OTS signature). This is the price of Lamport; a
#   WOTS-style scheme would not need it, but the task specifies
#   Lamport.
#
# HONEST LIMITS (read before using): this is a DEMO construction.
# The verdict of the v3/v4 batteries is "no known flaw in the tests
# run" -- NEVER "secure" or "proven secure". Proof of security needs
# years of public cryptanalysis, which this does not have. Production
# security-bearing use stays standard binary (SHAKE256 / SPHINCS+
# etc.). The keyed mode and Merkle tree add construction, not proof.

import math
import secrets
import sys
import time
from pathlib import Path
from typing import List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

import r3xof_v4 as _v4

# ---------------------------------------------------------------- base (v4, re-exported)
# The core sponge is v4's, imported unchanged. Every name below is
# v4's object, not a copy -- the battery ported to this module must
# reproduce v4's numbers exactly, and it can only do so if the core
# is literally the same code.
STATE_TRITS = _v4.STATE_TRITS
RATE_TRITS = _v4.RATE_TRITS
CAPACITY_TRITS = _v4.CAPACITY_TRITS
SUBMATRIX_TRITS = _v4.SUBMATRIX_TRITS
ROUNDS = _v4.ROUNDS
DIGEST_TRITS = 323  # v4 digest length; the v3 Lamport port grows 283 -> 323

mod3_balanced = _v4.mod3_balanced
add_r3 = _v4.add_r3
mul_r3 = _v4.mul_r3
trits_to_str = _v4.trits_to_str
str_to_trits = _v4.str_to_trits
trits_to_bytes = _v4.trits_to_bytes
bytes_to_trits_packed = _v4.bytes_to_trits_packed
trits_to_hex = _v4.trits_to_hex
hex_to_trits = _v4.hex_to_trits
r3xof_digest = _v4.r3xof_digest
r3xof_digest_hex = _v4.r3xof_digest_hex
bytes_to_balanced_trits = _v4.bytes_to_balanced_trits
hash_trits = _v4.hash_trits
hash_bytes = _v4.hash_bytes
pad_r3 = _v4.pad_r3
unpad_r3 = _v4.unpad_r3
torso_permute = _v4.torso_permute
torso_permute_inv = _v4.torso_permute_inv
chi_step = _v4.chi_step
chi_step_inv = _v4.chi_step_inv
lfsr_sequence = _v4.lfsr_sequence
lfsr_period = _v4.lfsr_period
pack_49trit_to_128bit_envelope = _v4.pack_49trit_to_128bit_envelope
# Names the ported battery uses (underscore-prefixed in v4):
_chi_x17_col = _v4._chi_x17_col
_CHI_X17_TABLE = _v4._CHI_X17_TABLE
_theta = _v4._theta
theta_inv = _v4.theta_inv

TRIT_VALUES = (-1, 0, 1)


# ------------------------------------------------------- balanced-int helpers
def int_to_balanced_trits(n: int, width: int) -> List[int]:
    """Non-negative integer n as `width` balanced trits, least
    significant first. Range: 0 .. (3**width - 1) / 2. Raises
    ValueError outside that range. Used for the keyed-mode length
    prefixes (width 12 -> max 265,720)."""
    if n < 0:
        raise ValueError("length must be non-negative")
    if n > (3 ** width - 1) // 2:
        raise ValueError(f"value {n} does not fit in {width} balanced trits")
    out = []
    v = n
    for _ in range(width):
        r = v % 3
        v //= 3
        if r == 2:
            out.append(-1)
            v += 1
        else:
            out.append(r)
    if v != 0:
        raise ValueError(f"value {n} does not fit in {width} balanced trits")
    return out


def balanced_trits_to_int(trits) -> int:
    """Inverse of int_to_balanced_trits (least significant first)."""
    return sum(t * (3 ** i) for i, t in enumerate(trits))


# ------------------------------------------------------- ADDITION A: keyed mode
# KEYED-MODE LAYOUT (exact; the absorbed trit stream, in order):
#   [0] mode tag: bytes_to_balanced_trits(b"r3XOF-v4.13-KMAC")
#       -- 16 bytes -> 96 trits. Binds the construction name and
#       version into the hash.
#   [1] key length: int_to_balanced_trits(len(key) in bytes, 12)
#       -- 12 trits, max key 265,720 bytes. Empty key -> 12 zero
#       trits, no key trits follow.
#   [2] key: bytes_to_balanced_trits(key) -- 6 trits per byte.
#   [3] custom length: int_to_balanced_trits(len(custom_utf8), 12).
#   [4] custom: bytes_to_balanced_trits(custom.encode("utf-8")).
#   [5] message: bytes_to_balanced_trits(message).
#   [6] output length: int_to_balanced_trits(out_len, 12) -- binds
#       the output length (KMAC-style): the 100-trit output is NOT
#       a prefix of the 323-trit output for the same inputs.
#   Then hash_trits applies the standard pad10*1 and squeezes
#   out_len trits, with domain_tag = 0 at capacity[0].
# Domain tags: +1 = unkeyed message hashing (v4 default), 0 = this
# keyed mode, -1 = Lamport private-value hashing (Addition B).
# The length prefixes make the key/custom/message boundaries
# unambiguous: no two distinct (key, custom, message) triples can
# produce the same absorbed stream.
KEYED_MODE_TAG = b"r3XOF-v4.13-KMAC"
KEYED_DOMAIN_TAG = 0
_LEN_WIDTH = 12
_MAX_LEN = (3 ** _LEN_WIDTH - 1) // 2  # 265,720


def keyed_hash(key: bytes, message: bytes, custom: str = "",
               out_len: int = 323) -> List[int]:
    """Keyed hash (KMAC-style) over the v4 sponge. Returns `out_len`
    balanced trits (default 323, ~512 bits). Empty key and empty
    customization are allowed and documented (length 0, no trits).
    Raises ValueError on a key/custom/output longer than 265,720
    (bytes / bytes / trits). Deterministic: same inputs give the
    same output, every time."""
    if not isinstance(key, (bytes, bytearray)):
        raise TypeError("key must be bytes")
    if not isinstance(message, (bytes, bytearray)):
        raise TypeError("message must be bytes")
    custom_bytes = custom.encode("utf-8") if isinstance(custom, str) else bytes(custom)
    if len(key) > _MAX_LEN:
        raise ValueError(f"key too long: {len(key)} bytes > {_MAX_LEN}")
    if len(custom_bytes) > _MAX_LEN:
        raise ValueError(f"customization too long: {len(custom_bytes)} bytes > {_MAX_LEN}")
    if out_len < 1 or out_len > _MAX_LEN:
        raise ValueError(f"out_len must be in [1, {_MAX_LEN}]")
    stream = []
    stream += bytes_to_balanced_trits(KEYED_MODE_TAG)
    stream += int_to_balanced_trits(len(key), _LEN_WIDTH)
    stream += bytes_to_balanced_trits(bytes(key))
    stream += int_to_balanced_trits(len(custom_bytes), _LEN_WIDTH)
    stream += bytes_to_balanced_trits(custom_bytes)
    stream += bytes_to_balanced_trits(bytes(message))
    stream += int_to_balanced_trits(out_len, _LEN_WIDTH)
    return hash_trits(stream, out_len=out_len, domain_tag=KEYED_DOMAIN_TAG)


def keyed_digest_hex(key: bytes, message: bytes, custom: str = "",
                     out_len: int = 323) -> str:
    """keyed_hash as a lowercase hex string (canonical display)."""
    return trits_to_hex(keyed_hash(key, message, custom, out_len))


# ------------------------------------------------------- ADDITION B: Lamport OTS
# Port of lamport_v3_demo_2026-12-01.py to the 323-trit v4 digest.
# Per digest position there are 3 private values (one per trit value
# -1, 0, +1), each a fresh random 323-trit string via secrets. The
# public key is the v4 hash of each private value with domain tag -1
# (separating key hashing from message hashing, which uses +1, and
# from keyed mode, which uses 0). Signing reveals, per position, the
# private value matching that position's digest trit.
def _rand_trits(n):
    return [secrets.randbelow(3) - 1 for _ in range(n)]


def ots_keygen():
    """Returns (sk, pk): sk[i][j] is the private value for digest
    position i and trit value TRIT_VALUES[j]; pk[i][j] is its hash
    (domain tag -1). 969 private values, 969 hashes."""
    sk = [[_rand_trits(DIGEST_TRITS) for _ in range(3)]
          for _ in range(DIGEST_TRITS)]
    pk = [[hash_trits(v, domain_tag=-1) for v in triple] for triple in sk]
    return sk, pk


def ots_sign(message: bytes, sk):
    """Returns (signature, digest): signature[i] is the private value
    for digest position i's trit."""
    digest = hash_bytes(message)
    return [sk[i][digest[i] + 1] for i in range(DIGEST_TRITS)], digest


def ots_verify(message: bytes, signature, pk) -> bool:
    """True only if every revealed value hashes (domain tag -1) to
    the matching public-key entry. Malformed input fails, never
    raises."""
    if not isinstance(signature, list) or len(signature) != DIGEST_TRITS:
        return False
    digest = hash_bytes(message)
    for i in range(DIGEST_TRITS):
        sig = signature[i]
        if (not isinstance(sig, list) or len(sig) != DIGEST_TRITS
                or any(v not in TRIT_VALUES for v in sig)):
            return False
        if hash_trits(sig, domain_tag=-1) != pk[i][digest[i] + 1]:
            return False
    return True


def ots_pk_from_signature(message: bytes, signature):
    """Recomputes, from a signature, the public-key entries the
    signature reveals: entry i is hash(sig[i]) placed at the digest
    position's trit index, None in the other two slots. This is ALL
    a Lamport signature can recompute -- one of three values per
    position. The full public key (needed for the Merkle leaf) can
    NOT be rebuilt from the signature; see the module header."""
    if not isinstance(signature, list) or len(signature) != DIGEST_TRITS:
        return None
    digest = hash_bytes(message)
    out = []
    for i in range(DIGEST_TRITS):
        sig = signature[i]
        if (not isinstance(sig, list) or len(sig) != DIGEST_TRITS
                or any(v not in TRIT_VALUES for v in sig)):
            return None
        entry = [None, None, None]
        entry[digest[i] + 1] = hash_trits(sig, domain_tag=-1)
        out.append(entry)
    return out


def ots_pack_size_trits():
    """Trit counts: (private key, public key, signature)."""
    n = 3 * DIGEST_TRITS * DIGEST_TRITS
    return n, n, DIGEST_TRITS * DIGEST_TRITS


# ------------------------------------------------------- ADDITION B: Merkle tree
# Leaf = hash of the full OTS public key (969 entries x 323 trits,
# flattened, with a +1 type trit in front). Node = hash of its two
# children (323 trits each, with a -1 type trit in front). All tree
# hashes use domain tag 0 (the keyed-mode tag is not reused: tree
# hashing is its own domain, separated from keyed hashing by the
# type trit and from unkeyed hashing by the tag).
# The Merkle signature carries the full OTS public key (see the header
# deviation note) -- without it the verifier cannot compute the leaf.
MERKLE_DOMAIN_TAG = 0
_LEAF_TYPE = 1
_NODE_TYPE = -1


def _leaf_hash(pk) -> List[int]:
    flat = [t for triple in pk for v in triple for t in v]
    return hash_trits([_LEAF_TYPE] + flat, domain_tag=MERKLE_DOMAIN_TAG)


def _node_hash(left, right) -> List[int]:
    return hash_trits([_NODE_TYPE] + list(left) + list(right),
                      domain_tag=MERKLE_DOMAIN_TAG)


class MerkleKey:
    """A Merkle tree over 2**height Lamport one-time keypairs.

    Public key: the root (323 trits). Private key: all OTS secret
    keys. One-time-per-leaf is ENFORCED: sign() refuses a leaf that
    has already signed, and refuses once all leaves are used. A
    reused leaf exposes private values exactly as in the Lamport
    demo (two signatures on one leaf expose up to 2 of 3 values per
    position); the implementation never lets that happen.
    """

    def __init__(self, height: int):
        if height < 1:
            raise ValueError("height must be >= 1")
        self.height = height
        self.n_leaves = 2 ** height
        self.ots_sks = []
        self.ots_pks = []
        self.leaves = []
        for _ in range(self.n_leaves):
            sk, pk = ots_keygen()
            self.ots_sks.append(sk)
            self.ots_pks.append(pk)
            self.leaves.append(_leaf_hash(pk))
        # levels[0] = leaves, levels[-1] = [root]
        self.levels = [list(self.leaves)]
        while len(self.levels[-1]) > 1:
            prev = self.levels[-1]
            self.levels.append([_node_hash(prev[i], prev[i + 1])
                                for i in range(0, len(prev), 2)])
        self.root = self.levels[-1][0]
        self.used = set()

    def auth_path(self, leaf_index: int):
        """Sibling hashes from the leaf level up to (not including)
        the root, in bottom-up order."""
        path = []
        idx = leaf_index
        for level in self.levels[:-1]:
            path.append(level[idx ^ 1])
            idx //= 2
        return path

    def sign(self, message: bytes, leaf_index: int = None):
        """Signs with the next unused leaf (or the given one). Returns
        {"leaf": int, "ots": <OTS signature>, "pk": <full OTS public
        key>, "path": <authentication path>}. Raises ValueError if
        the leaf was already used or all leaves are used."""
        if leaf_index is None:
            free = [i for i in range(self.n_leaves) if i not in self.used]
            if not free:
                raise ValueError("all leaves used: key exhausted")
            leaf_index = free[0]
        if not (0 <= leaf_index < self.n_leaves):
            raise ValueError(f"leaf_index {leaf_index} out of range")
        if leaf_index in self.used:
            raise ValueError(f"leaf {leaf_index} already used: one-time-per-leaf")
        self.used.add(leaf_index)
        ots_sig, _ = ots_sign(message, self.ots_sks[leaf_index])
        return {"leaf": leaf_index,
                "ots": ots_sig,
                "pk": self.ots_pks[leaf_index],
                "path": self.auth_path(leaf_index)}

    def remaining(self):
        return self.n_leaves - len(self.used)


def merkle_verify(message: bytes, signature, root) -> bool:
    """Verifies a Merkle signature against the root. Steps: (a) each
    revealed OTS value must hash (domain tag -1) to the matching
    entry of the carried OTS public key; (b) the leaf is the hash of
    the carried public key; (c) the authentication path hashes up to
    the root. Malformed input fails, never raises."""
    try:
        if not isinstance(signature, dict):
            return False
        leaf = signature.get("leaf")
        ots_sig = signature.get("ots")
        pk = signature.get("pk")
        path = signature.get("path")
        if not isinstance(leaf, int) or leaf < 0:
            return False
        if not isinstance(ots_sig, list) or len(ots_sig) != DIGEST_TRITS:
            return False
        if not isinstance(pk, list) or len(pk) != DIGEST_TRITS:
            return False
        if not isinstance(path, list) or not path:
            return False
        if not isinstance(root, list) or len(root) != DIGEST_TRITS:
            return False
        # (a) OTS check against the carried public key.
        if not ots_verify(message, ots_sig, pk):
            return False
        # (b) leaf from the carried public key.
        cur = _leaf_hash(pk)
        # (c) walk the path up to the root.
        idx = leaf
        for sibling in path:
            if (not isinstance(sibling, list) or len(sibling) != DIGEST_TRITS
                    or any(v not in TRIT_VALUES for v in sibling)):
                return False
            if idx % 2 == 0:
                cur = _node_hash(cur, sibling)
            else:
                cur = _node_hash(sibling, cur)
            idx //= 2
        return cur == root
    except Exception:
        return False


def merkle_sig_size_trits(height: int):
    """Trit counts of a Merkle signature at tree height h:
    (ots signature, carried ots public key, auth path, total)."""
    ots_sig = DIGEST_TRITS * DIGEST_TRITS
    ots_pk = 3 * DIGEST_TRITS * DIGEST_TRITS
    path = height * DIGEST_TRITS
    return ots_sig, ots_pk, path, ots_sig + ots_pk + path


# ---------------------------------------------------------------- self-test
def self_test(quick=False):
    """Self-tests for v4.13: the v4 base is verified by the ported
    battery (r3xof_v4_13_tests.py); this checks the two additions."""
    import random
    rng = random.Random(20261201)
    print("=== r3XOF v4.13 self-tests ===")
    # A0. base identity: v4.13 unkeyed == v4 unkeyed, byte for byte.
    for m in (b"", b"abc", b"B.A.S. // 87DB-design"):
        assert hash_bytes(m) == _v4.hash_bytes(m)
        assert r3xof_digest(m) == _v4.r3xof_digest(m)
    print("A0. base: v4.13 unkeyed digest == v4 digest (3 messages) PASS")
    # A1. keyed differs from unkeyed; deterministic.
    k = keyed_hash(b"key", b"message")
    assert k != hash_bytes(b"message")
    assert keyed_hash(b"key", b"message") == k
    assert keyed_digest_hex(b"key", b"message") == trits_to_hex(k)
    print("A1. keyed: differs from unkeyed; deterministic; hex round-trips PASS")
    # A2. different keys / customs differ; empty key/custom handled.
    assert keyed_hash(b"key1", b"message") != keyed_hash(b"key2", b"message")
    assert keyed_hash(b"key", b"message", "a") != keyed_hash(b"key", b"message", "b")
    assert keyed_hash(b"", b"message") != hash_bytes(b"message")
    assert keyed_hash(b"key", b"message", "") == keyed_hash(b"key", b"message")
    assert keyed_hash(b"", b"", "") != hash_bytes(b"")
    print("A2. keyed: key/custom sensitivity; empty key/custom handled PASS")
    # A3. out_len is bound into the stream (not a prefix).
    assert keyed_hash(b"key", b"message", out_len=100) != \
        keyed_hash(b"key", b"message", out_len=323)[:100]
    assert len(keyed_hash(b"key", b"message", out_len=100)) == 100
    print("A3. keyed: out_len bound (100-trit output is not a prefix) PASS")
    # A4. length-prefix round-trip + overflow rejected.
    for n in (0, 1, 2, 255, 256, 265720):
        assert balanced_trits_to_int(int_to_balanced_trits(n, 12)) == n
    for bad in (265721, 10 ** 9):
        try:
            int_to_balanced_trits(bad, 12)
            raise AssertionError("overflow not rejected")
        except ValueError:
            pass
    try:
        keyed_hash(b"x" * 265721, b"m")
        raise AssertionError("oversize key not rejected")
    except ValueError:
        pass
    print("A4. length prefixes round-trip (incl. 265,720); overflow rejected PASS")
    if quick:
        print("ALL SELF-TESTS PASSED (quick: OTS/Merkle skipped)")
        return
    # B0. one OTS keypair: sign/verify round-trip + tamper fails.
    t0 = time.perf_counter()
    sk, pk = ots_keygen()
    t_ots = time.perf_counter() - t0
    sig, _ = ots_sign(b"v4.13 self-test message", sk)
    assert ots_verify(b"v4.13 self-test message", sig, pk)
    assert not ots_verify(b"v4.13 self-test messagf", sig, pk)
    print(f"B0. OTS: sign/verify round-trip PASS; tampered message fails PASS "
          f"(one OTS keygen {t_ots:.1f}s)")
    # B1. tiny Merkle tree (h=1): sign/verify + leaf-reuse refused.
    t0 = time.perf_counter()
    mk = MerkleKey(1)
    t_mk = time.perf_counter() - t0
    s1 = mk.sign(b"leaf zero message", 0)
    assert merkle_verify(b"leaf zero message", s1, mk.root)
    assert not merkle_verify(b"leaf zero messagf", s1, mk.root)
    bad = dict(s1)
    bad["path"] = [list(reversed(p)) for p in s1["path"]]
    assert not merkle_verify(b"leaf zero message", bad, mk.root)
    try:
        mk.sign(b"second message, same leaf", 0)
        raise AssertionError("leaf reuse not refused")
    except ValueError:
        pass
    s2 = mk.sign(b"leaf one message", 1)
    assert merkle_verify(b"leaf one message", s2, mk.root)
    assert mk.remaining() == 0
    print(f"B1. Merkle h=1: sign/verify PASS; tampered message/path fail PASS; "
          f"leaf reuse refused PASS (tree keygen {t_mk:.1f}s)")
    print("ALL SELF-TESTS PASSED")


if __name__ == "__main__":
    self_test()
