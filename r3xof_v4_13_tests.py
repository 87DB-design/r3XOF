#!/usr/bin/env python3
"""Integrity battery for r3XOF v4.13 (module r3xof_v4_13.py).

Same battery shape as the v1 challenge (r3xof_challenge_2026-11-19.md):
  0. Prerequisite: numpy batch cross-check vs the pure-Python module.
  1. Bijectivity of the round function (chi 27/27, theta, full
     permutation round-trips).
  2. Differential uniformity / DDT of chi (the only nonlinear step;
     theta/rho/pi/iota are linear or constant on differences) + LAT max.
  3. Trail search: single-trit beam, and low-weight beams split by
     seed class -- 2-trit (same-column pairs) and 3-trit (triples) --
     at width 200 and width 1000, against the 2^-256 design target.
     Best trail replayed with exact DDT costs, empirically verified
     at 2 and 4 rounds, message realisation attempted.
  4. Diffusion / avalanche (batch): 1-trit flip curve + per-position
     uniformity on digests.
  5. Cycle / period checks (batch): fixed points, 2-cycles, iteration
     without return, LFSR period.
  6. Birthday / statistics: distinctness on 5000 random digests,
     chi-square on trit frequencies, generic-bound accounting.

Every number is produced by running this script. Nothing is filled in
from memory or expectation. Beam search is a LOWER bound on attack
power: the true best trail could be better, so a trail cost is a
lower bound on the attacker's work, never a proof of resistance.
"""
import importlib.util
import json
import math
import random
import sys
import time

import numpy as np

sys.path.insert(0, "/home/hatch/workspace/ternary-hash")
import r3xof_v4_13 as F
import r3xof_v4_challenge_fast as CF

ROUNDS = F.ROUNDS
TARGET = 256.0  # design target: -log2 p must exceed 256 (capacity 323 trits = 512 bits)
REPORT_ROUNDS = (1, 2, 4, 6, 8, 12, 28)
RESULTS = {}


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------- 0. cross-check
def cross_check():
    log("=== 0. batch cross-check vs r3xof_v4_13.py (v4 core, re-exported) ===")
    ok = True
    for a in range(3):
        for b in range(3):
            for c in range(3):
                bal = F._chi_x17_col(a if a < 2 else -1, b if b < 2 else -1,
                                      c if c < 2 else -1)
                tab = tuple(int(v) for v in CF._CHI_TABLE[a + 3 * b + 9 * c])
                if tuple(v % 3 for v in bal) != tab:
                    ok = False
    log(f"  chi table == module x^17 chi on 27/27 inputs: {ok}")
    assert ok
    rng = random.Random(20261120)
    brng = np.random.default_rng(20261120)
    states = [[rng.choice([-1, 0, 1]) for _ in range(768)] for _ in range(12)]
    B0 = np.array([[v % 3 for v in s] for s in states], dtype=np.uint8)
    rounds_want = (1, 2, 5, 8, 14, 28)
    _, snaps = CF.batch_permute(B0, rounds=28, snapshot_rounds=rounds_want)
    allok = True
    for r in rounds_want:
        for i, s in enumerate(states):
            if CF.to_balanced(snaps[r][i]) != F.torso_permute(s, rounds=r):
                allok = False
    log(f"  batch permutation == module at rounds {rounds_want} on 12 states: {allok}")
    assert allok
    msgs = [b"", b"\x00", b"abc", b"B.A.S. // 87DB-design",
            bytes(brng.integers(0, 256, size=100, dtype=np.uint8)),
            bytes(brng.integers(0, 256, size=500, dtype=np.uint8)),
            bytes(brng.integers(0, 256, size=2000, dtype=np.uint8))]
    for out_trits in (323, 600):
        got = CF.batch_digest(msgs, output_trits=out_trits)
        ok = True
        for i, m in enumerate(msgs):
            ref = F.r3xof_digest(m, output_trits=out_trits)
            ref_mod3 = [2 if ch == "T" else int(ch) for ch in ref]
            if list(got[i]) != ref_mod3:
                ok = False
        log(f"  batch digest == module digest (output {out_trits} trits, "
            f"{len(msgs)} msgs incl. multi-block): {ok}")
        assert ok
    log("  CROSS-CHECK PASSED -- batch numbers below are trusted")
    RESULTS["cross_check"] = True


# ---------------------------------------------------------------- 1. bijectivity
def bijectivity():
    log("\n=== 1. bijectivity of the round function ===")
    outs = [F._chi_x17_col(a, b, c) for a in (-1, 0, 1)
            for b in (-1, 0, 1) for c in (-1, 0, 1)]
    log(f"  x^17 chi: {len(set(outs))}/27 distinct outputs (exhaustive)")
    assert len(set(outs)) == 27
    rng = random.Random(777)
    states = [[rng.choice([-1, 0, 1]) for _ in range(768)] for _ in range(100)]
    assert all(F.chi_step_inv(F.chi_step(s)) == s for s in states)
    log("  chi_step round-trip: 100/100 random states")
    assert all(F.theta_inv(F._theta(s)) == s for s in states)
    log("  theta round-trip: 100/100 random states")
    assert all(F.torso_permute_inv(F.torso_permute(s)) == s for s in states[:50])
    log(f"  full permutation f ({ROUNDS} rounds) round-trip: 50/50 random states")
    # distinctness: permutation maps distinct inputs to distinct outputs
    outs = [tuple(F.torso_permute(s)) for s in states[:50]]
    log(f"  f is injective on 50 random states: {len(set(outs)) == 50}")
    assert len(set(outs)) == 50
    RESULTS["bijectivity"] = {"chi": "27/27", "theta": "100/100",
                              "perm": "50/50", "injective": True}


# ---------------------------------------------------------------- 2. DDT + LAT
def ddt_lat():
    log("\n=== 2. DDT and LAT of x^17 chi ===")
    DDT = [[0] * 27 for _ in range(27)]
    for ai in range(27):
        a = ((ai % 3), ((ai // 3) % 3), ((ai // 9) % 3))
        for xi in range(27):
            x = ((xi % 3), ((xi // 3) % 3), ((xi // 9) % 3))
            x2 = tuple((x[j] + a[j]) % 3 for j in range(3))
            x2i = x2[0] + 3 * x2[1] + 9 * x2[2]
            y1 = F._chi_x17_col(*(v if v < 2 else -1 for v in x))
            y2 = F._chi_x17_col(*(v if v < 2 else -1 for v in
                                   (x2[0], x2[1], x2[2])))
            d = tuple((y2[j] % 3 - y1[j] % 3) % 3 for j in range(3))
            DDT[ai][d[0] + 3 * d[1] + 9 * d[2]] += 1
    dist = {}
    for ai, row in enumerate(DDT):
        for c in row:
            dist[c] = dist.get(c, 0) + 1
    nz_max = max(c for ai, row in enumerate(DDT) for c in row if ai != 0)
    log(f"  DDT cell-count distribution (count -> cells): {dict(sorted(dist.items()))}")
    log(f"  DDT max over NONZERO input differences: {nz_max}/27 = {nz_max / 27:.4f}")
    assert all(sum(row) == 27 for row in DDT)
    # LAT via additive characters, omega = exp(2*pi*i/3)
    w = complex(-0.5, math.sqrt(3) / 2)  # exp(2*pi*i/3)
    Y = [F._chi_x17_col(*(v if v < 2 else -1 for v in
                           ((i % 3), ((i // 3) % 3), ((i // 9) % 3))))
         for i in range(27)]
    Ym = [[v % 3 for v in y] for y in Y]
    maxcorr, argmax, hist = 0.0, None, {}
    for u in range(27):
        ud = ((u % 3), ((u // 3) % 3), ((u // 9) % 3))
        for v in range(27):
            vd = ((v % 3), ((v // 3) % 3), ((v // 9) % 3))
            s = 0j
            for x in range(27):
                xd = ((x % 3), ((x // 3) % 3), ((x // 9) % 3))
                e = (sum(ud[j] * Ym[x][j] for j in range(3))
                     - sum(vd[j] * xd[j] for j in range(3))) % 3
                s += w ** e
            c = abs(s) / 27
            key = round(c, 6)
            hist[key] = hist.get(key, 0) + 1
            if (u, v) != (0, 0) and c > maxcorr:
                maxcorr, argmax = c, (u, v)
    log(f"  LAT max |correlation| over nonzero mask pairs: {maxcorr:.6f} at {argmax}")
    log(f"  LAT |c| histogram: {dict(sorted(hist.items()))}")
    RESULTS["ddt"] = {"max": nz_max, "dist": {str(k): v for k, v in sorted(dist.items())}}
    RESULTS["lat"] = {"max": maxcorr, "argmax": argmax}
    return DDT


# ---------------------------------------------------------------- 3. trails
TRIPLES = []
for x in range(16):
    for base in range(0, 48, 3):
        TRIPLES.append((base * 16 + x, (base + 1) * 16 + x, (base + 2) * 16 + x))

INV_PERM = []
for r in range(ROUNDS):
    tri = r * (r + 1) // 2
    target = [(i * 257 + tri) % 768 for i in range(768)]
    inv = [0] * 768
    for i, t in enumerate(target):
        inv[t] = i
    INV_PERM.append(inv)


def theta_diff(d):
    C = [sum(d[y * 16 + x] for y in range(48)) % 3 for x in range(16)]
    D = [(C[(x - 1) % 16] - C[(x + 1) % 16]) % 3 for x in range(16)]
    out = list(d)
    for y in range(48):
        for x in range(16):
            out[y * 16 + x] = (d[y * 16 + x] + D[x]) % 3
    return out


def rho_pi_diff(d, r):
    inv = INV_PERM[r]
    return [d[inv[t]] for t in range(768)]


def col_sums(d):
    return [sum(d[y * 16 + x] for y in range(48)) % 3 for x in range(16)]


def build_rows_best(DDT):
    ROWS, BEST = [], []
    for ai in range(27):
        row = sorted(((oi, c) for oi, c in enumerate(DDT[ai]) if c > 0),
                     key=lambda t: -t[1])
        ROWS.append([(oi, -math.log2(c / 27)) for oi, c in row])
        BEST.append(ROWS[ai][0])
    return ROWS, BEST


def run_beam(ROWS, BEST, seeds, seed_names, label, beam_width=200,
             track_parents=False):
    """Beam search over differences. Theta/rho-pi/iota are linear or
    constant on differences, so only chi needs the DDT. Returns
    (costs per report round, best final diff, best seed name, parents)."""
    rng = random.Random(20261119)

    def chi_greedy(d):
        out = [0] * 768
        cost = 0.0
        for (i0, i1, i2) in TRIPLES:
            a = d[i0] + 3 * d[i1] + 9 * d[i2]
            o, c = BEST[a]
            cost += c
            out[i0], out[i1], out[i2] = o % 3, (o // 3) % 3, (o // 9) % 3
        return out, cost

    beam = {d: 0.0 for d in seeds}
    start_of_best = {d: n for d, n in zip(seeds, seed_names)}
    parent = {}
    costs = {}
    best_final = best_seed = None
    for r in range(ROUNDS):
        cand, cand_start, cand_parent = {}, {}, {}
        for d_t, cost in beam.items():
            d = rho_pi_diff(theta_diff(list(d_t)), r)
            out, cc = chi_greedy(d)
            nc = cost + cc
            key = tuple(out)
            if key not in cand or nc < cand[key]:
                cand[key] = nc
                cand_start[key] = start_of_best[d_t]
                cand_parent[key] = d_t
            if r >= 1:
                active = [t for t, (i0, i1, i2) in enumerate(TRIPLES)
                          if d[i0] or d[i1] or d[i2]]
                for _ in range(3):
                    if not active:
                        break
                    t = rng.choice(active)
                    i0, i1, i2 = TRIPLES[t]
                    a = d[i0] + 3 * d[i1] + 9 * d[i2]
                    if len(ROWS[a]) < 2:
                        continue
                    o2, c2 = rng.choice(ROWS[a][1:3])
                    v = list(out)
                    v[i0], v[i1], v[i2] = o2 % 3, (o2 // 3) % 3, (o2 // 9) % 3
                    nc2 = nc - BEST[a][1] + c2
                    key2 = tuple(v)
                    if key2 not in cand or nc2 < cand[key2]:
                        cand[key2] = nc2
                        cand_start[key2] = start_of_best[d_t]
                        cand_parent[key2] = d_t
        items = sorted(cand.items(), key=lambda kv: kv[1])[:beam_width]
        beam = dict(items)
        start_of_best = {k: cand_start[k] for k, _ in items}
        if track_parents:
            for k, _ in items:
                parent[(r + 1, k)] = cand_parent[k]
        if (r + 1) in REPORT_ROUNDS:
            costs[r + 1] = items[0][1]
        if r == ROUNDS - 1:
            best_final = items[0][0]
            best_seed = start_of_best[items[0][0]]
    log(f"  {label}: " + "  ".join(f"{r}r={costs[r]:.2f}" for r in REPORT_ROUNDS))
    return costs, best_final, best_seed, parent


def chi_cost(d_in, d_out, DDT):
    cost = 0.0
    for (i0, i1, i2) in TRIPLES:
        a = d_in[i0] + 3 * d_in[i1] + 9 * d_in[i2]
        b = d_out[i0] + 3 * d_out[i1] + 9 * d_out[i2]
        c = DDT[a][b]
        if c == 0:
            return float("inf")
        cost += -math.log2(c / 27)
    return cost


def trails(DDT):
    log("\n=== 3. differential trail search (target: best trail > 2^-256) ===")
    ROWS, BEST = build_rows_best(DDT)
    # seed classes
    singles, snames = [], []
    for pos in range(768):
        for val in (1, 2):
            d = [0] * 768
            d[pos] = val
            singles.append(tuple(d))
            snames.append(f"pos {pos} val {val}")
    rng = random.Random(20261119)
    pairs, pnames, triples, tnames, cols, cnames = [], [], [], [], [], []
    for (i0, i1, i2) in TRIPLES:
        for v in (1, 2):
            d = [0] * 768
            d[i0] = d[i1] = d[i2] = v
            triples.append(tuple(d))
            tnames.append(f"triple {(i0, i1, i2)} val {v}")
    for x in range(16):
        for _ in range(8):
            y1, y2 = rng.sample(range(48), 2)
            for (a, b) in ((1, 2), (2, 1)):
                d = [0] * 768
                d[y1 * 16 + x] = a
                d[y2 * 16 + x] = b
                pairs.append(tuple(d))
                pnames.append(f"pair col {x} rows {y1},{y2} vals {a},{b}")
    for x in range(16):
        for v in (1, 2):
            d = [0] * 768
            for y in range(48):
                d[y * 16 + x] = v
            cols.append(tuple(d))
            cnames.append(f"full column {x} val {v}")
    for name, sd in (("pairs", pairs), ("triples", triples), ("columns", cols)):
        bad = [n for n, d in zip(
            {"pairs": pnames, "triples": tnames, "columns": cnames}[name], sd)
            if any(col_sums(list(d)))]
        assert not bad, f"non-theta-invariant seeds in {name}: {bad}"
    log(f"  seeds: {len(singles)} single-trit, {len(pairs)} 2-trit pairs, "
        f"{len(triples)} 3-trit triples, {len(cols)} full columns "
        f"(all low-weight seeds theta-invariant, verified)")

    t0 = time.time()
    c_single, _, _, _ = run_beam(ROWS, BEST, singles, snames, "single-trit", 200)
    log(f"    (single-trit beam, width 200, {time.time() - t0:.0f}s)")
    RESULTS["trail_single"] = c_single
    t0 = time.time()
    c_pair, _, _, _ = run_beam(ROWS, BEST, pairs, pnames, "2-trit pairs", 200)
    log(f"    (2-trit beam, width 200, {time.time() - t0:.0f}s)")
    RESULTS["trail_2trit_w200"] = c_pair
    t0 = time.time()
    c_trip, _, _, _ = run_beam(ROWS, BEST, triples, tnames, "3-trit triples", 200)
    log(f"    (3-trit beam, width 200, {time.time() - t0:.0f}s)")
    RESULTS["trail_3trit_w200"] = c_trip
    t0 = time.time()
    c_col, _, _, _ = run_beam(ROWS, BEST, cols, cnames, "full columns", 200)
    log(f"    (column beam, width 200, {time.time() - t0:.0f}s)")
    RESULTS["trail_col_w200"] = c_col

    # wider beams on the two binding classes
    t0 = time.time()
    c_pair_w, bf_pair, bs_pair, parent_pair = run_beam(
        ROWS, BEST, pairs, pnames, "2-trit pairs (WIDE)", 1000, track_parents=True)
    log(f"    (2-trit beam, width 1000, {time.time() - t0:.0f}s)")
    RESULTS["trail_2trit_w1000"] = c_pair_w
    t0 = time.time()
    c_trip_w, bf_trip, bs_trip, parent_trip = run_beam(
        ROWS, BEST, triples, tnames, "3-trit triples (WIDE)", 1000, track_parents=True)
    log(f"    (3-trit beam, width 1000, {time.time() - t0:.0f}s)")
    RESULTS["trail_3trit_w1000"] = c_trip_w

    # best overall wide trail (2-trit vs 3-trit at width 1000)
    if c_pair_w[ROUNDS] <= c_trip_w[ROUNDS]:
        best_final, best_seed, parent = bf_pair, bs_pair, parent_pair
        best_cost = c_pair_w[ROUNDS]
        best_class = "2-trit pair"
    else:
        best_final, best_seed, parent = bf_trip, bs_trip, parent_trip
        best_cost = c_trip_w[ROUNDS]
        best_class = "3-trit triple"
    log(f"\n  BEST {ROUNDS}-round trail (width 1000): -log2 p = {best_cost:.2f} "
        f"({best_class}, seed: {best_seed})")
    log(f"  margin above the 2^-256 design target: {best_cost - TARGET:.1f} bits")
    RESULTS["trail_best"] = {"cost": best_cost, "class": best_class,
                             "seed": best_seed, "margin": best_cost - TARGET}

    # replay the best trail with exact DDT costs
    trail = [None] * (ROUNDS + 1)
    trail[ROUNDS] = best_final
    cur = best_final
    for r in range(ROUNDS, 0, -1):
        cur = parent[(r, cur)]
        trail[r - 1] = cur
    seed = trail[0]
    log(f"  seed active positions: {[(i, v) for i, v in enumerate(seed) if v]}")
    tot = 0.0
    for r in range(ROUNDS):
        d_in = rho_pi_diff(theta_diff(list(trail[r])), r)
        c = chi_cost(d_in, list(trail[r + 1]), DDT)
        tot += c
        if (r + 1) in REPORT_ROUNDS:
            log(f"  replayed cumulative -log2 p at {r + 1:2d} rounds: {tot:.2f}")
    log(f"  replayed total: {tot:.2f} (beam reported {best_cost:.2f})")
    RESULTS["trail_replay"] = tot
    final = list(trail[ROUNDS])
    act = [(i, v) for i, v in enumerate(final) if v]
    fnz = next((i for i, v in enumerate(final) if v != 0), 768)
    log(f"  final difference: {len(act)} active trits; first nonzero at {fnz}")
    log(f"  trail collides on the 323-trit digest (first nonzero >= 323): {fnz >= 323}")
    RESULTS["trail_final"] = {"active": len(act), "first_nonzero": fnz,
                              "collides_323": fnz >= 323}
    for n in (81, 100, 200, 323):
        generic = -math.log2(1.25 * 3 ** (n / 2))
        log(f"  generic birthday {n} trits: 2^{generic:.1f}; trail 2^{best_cost:.1f} "
            f"beats generic: {best_cost < generic}")
    return seed, trail, best_cost


def trail_verify(seed, trail, best_cost):
    log("\n  --- empirical verification of the best trail (state pairs) ---")
    brng = np.random.default_rng(777)
    seed_arr = np.array(seed, dtype=np.uint8)
    for rounds, n_total, chunk in ((2, 200000, 20000), (4, 100000, 20000)):
        target = np.array(trail[rounds], dtype=np.uint8)
        pred = 2.0 ** (-sum(
            chi_cost(rho_pi_diff(theta_diff(list(trail[r])), r),
                     list(trail[r + 1]),
                     _DDT_GLOBAL)
            for r in range(rounds)))
        hits = 0
        done = 0
        while done < n_total:
            n = min(chunk, n_total - done)
            S = brng.integers(0, 3, size=(n, 768), dtype=np.uint8)
            S2 = (S.astype(np.int16) + seed_arr).astype(np.uint8) % 3
            _, s1 = CF.batch_permute(S, rounds=rounds, snapshot_rounds=(rounds,))
            _, s2 = CF.batch_permute(S2, rounds=rounds, snapshot_rounds=(rounds,))
            diff = (s2[rounds].astype(np.int16) - s1[rounds]) % 3
            hits += int((diff == target).all(axis=1).sum())
            done += n
        log(f"  rounds={rounds}: predicted p = {pred:.3e} (expect ~{n_total * pred:.1f} "
            f"hits in {n_total}); observed {hits} hits (freq {hits / n_total:.3e}, "
            f"ratio observed/predicted {(hits / n_total) / pred:.2f})")
        RESULTS[f"trail_verify_{rounds}r"] = {
            "pred": pred, "hits": hits, "n": n_total,
            "ratio": (hits / n_total) / pred if pred else None}

    log("\n  --- message realisation of the seed difference ---")
    seed_pos = [(i, v) for i, v in enumerate(seed) if v]
    max_pos = max(i for i, _ in seed_pos)
    k_needed = max(16, math.ceil((2 + 1.585 * max_pos + 1) / 8) + 1)
    log(f"  seed max position {max_pos}; message length needed: {k_needed} bytes")
    if k_needed > 73:
        log("  NOT REALIZABLE in a single block: seed sits too high for one "
            "445-trit block's integer range (max 73 bytes).")
        RESULTS["trail_msg_realisation"] = "not_realizable_single_block"
    else:
        MSGLEN = k_needed
        val1 = 2 ** (8 * MSGLEN - 1)
        trits1 = []
        v = val1
        while v:
            r = v % 3
            v //= 3
            if r == 2:
                trits1.append(-1)
                v += 1
            else:
                trits1.append(r)
        trits1 += [0] * (6 * MSGLEN - len(trits1))
        delta = sum((x if x < 2 else -1) * (3 ** i) for i, x in seed_pos)
        val2 = val1 + delta
        log(f"  val1 = 2^(8*{MSGLEN}-1); delta = {delta}; "
            f"val2 in range: {0 <= val2 < 2 ** (8 * MSGLEN)}")
        if 0 <= val2 < 2 ** (8 * MSGLEN):
            msg1 = val1.to_bytes(MSGLEN, "big")
            msg2 = val2.to_bytes(MSGLEN, "big")
            b1 = F.pad_r3(F.bytes_to_balanced_trits(msg1), 445)
            b2 = F.pad_r3(F.bytes_to_balanced_trits(msg2), 445)
            diff = [(b - a) % 3 for a, b in zip(
                [x % 3 for x in b1], [x % 3 for x in b2])]
            ok = diff == [x % 3 for x in seed[:445]]
            log(f"  messages distinct: {msg1 != msg2}")
            log(f"  padded-block difference == seed on all 445 trits: {ok}")
            d1 = F.r3xof_digest(msg1)
            d2 = F.r3xof_digest(msg2)
            log(f"  the two digests differ (one try will not collide at "
                f"~2^-{best_cost:.0f}): {d1 != d2}")
            RESULTS["trail_msg_realisation"] = bool(ok)
        else:
            log("  val2 out of range -- message realization failed (reported, not hidden).")
            RESULTS["trail_msg_realisation"] = False


_DDT_GLOBAL = None

# ---------------------------------------------------------------- 4. diffusion
def diffusion():
    log("\n=== 4. diffusion / avalanche (batch) ===")
    brng = np.random.default_rng(20261120)
    for nrounds in (1, 2, 3, 4, 6, 8, 12, ROUNDS):
        n = 50
        S = brng.integers(0, 3, size=(n, 768), dtype=np.uint8)
        S2 = S.copy()
        idx = brng.integers(0, 768, size=n)
        for i, j in enumerate(idx):
            S2[i, j] = (int(S2[i, j]) + 1) % 3
        A = CF.batch_permute(S, rounds=nrounds)
        B = CF.batch_permute(S2, rounds=nrounds)
        frac = (A != B).mean()
        log(f"  rounds={nrounds:2d}: mean fraction of state trits changed "
            f"{frac:.4f} (random 0.6667, n={n})")
        RESULTS.setdefault("avalanche", {})[nrounds] = float(frac)
    # per-position avalanche uniformity on digests
    n_base, n_flip = 200, 50
    base_msgs = [bytes(brng.integers(0, 256, size=int(x), dtype=np.uint8))
                 for x in brng.integers(1, 60, size=n_base)]
    base_dig = CF.batch_digest(base_msgs, output_trits=323)
    rates = np.zeros(323)
    total = 0
    for _ in range(n_flip):
        msgs2 = []
        for m in base_msgs:
            b = bytearray(m)
            j = int(brng.integers(0, len(b)))
            b[j] ^= 1 << int(brng.integers(0, 8))
            msgs2.append(bytes(b))
        d2 = CF.batch_digest(msgs2, output_trits=323)
        rates += (d2 != base_dig).mean(axis=0)
        total += 1
    rates /= total
    log(f"  per-position avalanche on 323-trit digests "
        f"({n_base} base x {n_flip} flips): mean {rates.mean():.4f}, "
        f"min {rates.min():.4f} (pos {int(rates.argmin())}), "
        f"max {rates.max():.4f} (pos {int(rates.argmax())}), "
        f"std {rates.std():.4f}; positions outside [0.64, 0.69]: "
        f"{int(((rates < 0.64) | (rates > 0.69)).sum())}")
    RESULTS["avalanche_pos"] = {"mean": float(rates.mean()),
                                "min": float(rates.min()),
                                "max": float(rates.max()),
                                "std": float(rates.std()),
                                "outside": int(((rates < 0.64) | (rates > 0.69)).sum())}


# ---------------------------------------------------------------- 5. cycles
def cycles():
    log("\n=== 5. cycle / period checks (batch) ===")
    brng = np.random.default_rng(4242)
    n = 200
    S = brng.integers(0, 3, size=(n, 768), dtype=np.uint8)
    S1 = CF.batch_permute(S)
    fixed = int((S1 == S).all(axis=1).sum())
    log(f"  fixed points of f in {n} random states: {fixed}")
    S2 = CF.batch_permute(S1)
    two = int((S2 == S).all(axis=1).sum())
    log(f"  2-cycles (f(f(S)) == S) in {n} random states: {two}")
    # iterate: no return to start within K steps (5 states, batch)
    K = 500
    S5 = brng.integers(0, 3, size=(5, 768), dtype=np.uint8)
    cur = S5.copy()
    ret = None
    for k in range(1, K + 1):
        cur = CF.batch_permute(cur, rounds=1)
        hit = (cur == S5).all(axis=1)
        if hit.any():
            ret = (k, [int(i) for i in np.where(hit)[0]])
            break
    log(f"  iteration: {'returned at step ' + str(ret[0]) + ' for states ' + str(ret[1]) if ret else f'no return to start in {K} steps (5 states)'}")
    per = F.lfsr_period()
    log(f"  LFSR round-constant period: {per} (maximum for this recurrence)")
    # zero state is not a fixed point
    z = np.zeros((1, 768), dtype=np.uint8)
    zp = CF.batch_permute(z)
    counts = {int(v): int((zp[0] == v).sum()) for v in (0, 1, 2)}
    log(f"  zero state after f: trit counts {counts} (not the zero state: "
        f"{not (zp[0] == 0).all()})")
    RESULTS["cycles"] = {"fixed": fixed, "two_cycles": two,
                         "iter_return": ret, "iter_steps": K,
                         "lfsr_period": per, "zero_counts": counts}


# ---------------------------------------------------------------- 6. birthday
def birthday():
    log("\n=== 6. birthday / statistics (batch) ===")
    brng = np.random.default_rng(20261120)
    n = 5000
    msgs = [bytes(brng.integers(0, 256, size=int(x), dtype=np.uint8))
            for x in brng.integers(1, 120, size=n)]
    # Dedupe inputs FIRST: identical messages must give identical
    # digests, so distinctness is only meaningful over distinct
    # messages. (The first run of this section counted 4 duplicate
    # 1-byte messages as "collisions"; they were duplicate inputs.)
    msgs = list(dict.fromkeys(msgs))
    n = len(msgs)
    dig = CF.batch_digest(msgs, output_trits=323)
    keys = [tuple(int(v) for v in row) for row in dig]
    log(f"  {n} random digests (mixed lengths, incl. multi-block): "
        f"{len(set(keys))} distinct, {n - len(set(keys))} collisions")
    flat = dig.reshape(-1)
    counts = {int(v): int((flat == v).sum()) for v in (0, 1, 2)}
    exp = flat.size / 3
    chi2 = sum((c - exp) ** 2 / exp for c in counts.values())
    # chi-square with 2 dof: p-value via the survival function
    pval = math.exp(-chi2 / 2)
    log(f"  trit frequencies over {flat.size} trits: {counts} "
        f"(expected {exp:.0f} each); chi2 = {chi2:.2f} (dof 2, 5% crit 5.99); "
        f"p = {pval:.3f}")
    generic = -math.log2(1.25 * 3 ** (323 / 2))
    log(f"  generic birthday bound, 323-trit output: 2^{generic:.1f} "
        f"(capacity 323 trits -> 3^(323/2)); quantum collision (BHT, "
        f"estimate only): 2^{min(512.0, 512.0) / 3:.1f}")
    RESULTS["birthday"] = {"n": n, "distinct": len(set(keys)),
                           "counts": counts, "chi2": chi2, "p": pval,
                           "generic": generic}



# ---------------------------------------------------------------- 7. keyed mode
def keyed_tests():
    log("\n=== 7. keyed mode (KMAC-style) ===")
    m = b"B.A.S. // keyed test message"
    k1 = F.keyed_hash(b"key-one", m)
    assert k1 == F.keyed_hash(b"key-one", m)
    log("  deterministic: same inputs reproduce exactly: True")
    u = F.hash_bytes(m)
    assert k1 != u
    log("  keyed != unkeyed on the same message: True")
    assert F.keyed_hash(b"key-two", m) != k1
    log("  different keys give different outputs: True")
    assert F.keyed_hash(b"key-one", m, "alpha") != F.keyed_hash(b"key-one", m, "beta")
    log("  different customization strings give different outputs: True")
    ek = F.keyed_hash(b"", m)
    assert ek != u
    assert F.keyed_hash(b"", b"") != F.hash_bytes(b"")
    assert F.keyed_hash(b"key-one", m, "") == F.keyed_hash(b"key-one", m)
    log("  empty key / empty customization handled (and differ from unkeyed): True")
    assert F.keyed_hash(b"key-one", m, out_len=100) != k1[:100]
    assert len(F.keyed_hash(b"key-one", m, out_len=100)) == 100
    log("  out_len bound into the stream (100-trit output is not a prefix): True")
    # layout check: rebuild the absorbed stream by hand and compare.
    stream = []
    stream += F.bytes_to_balanced_trits(F.KEYED_MODE_TAG)
    stream += F.int_to_balanced_trits(7, 12)
    stream += F.bytes_to_balanced_trits(b"key-one")
    stream += F.int_to_balanced_trits(5, 12)
    stream += F.bytes_to_balanced_trits(b"alpha")
    stream += F.bytes_to_balanced_trits(m)
    stream += F.int_to_balanced_trits(323, 12)
    assert F.hash_trits(stream, out_len=323, domain_tag=F.KEYED_DOMAIN_TAG) == \
        F.keyed_hash(b"key-one", m, "alpha")
    log("  layout: hand-built absorbed stream reproduces keyed_hash: True")
    tv = {
        "keyed_empty": F.keyed_digest_hex(b"", b""),
        "keyed_key_msg": F.keyed_digest_hex(b"key", b"message", "test"),
        "unkeyed_msg": F.r3xof_digest_hex(b"message"),
    }
    for name, hx in tv.items():
        log(f"  TV {name}: {hx}")
    RESULTS["keyed"] = {"deterministic": True, "differs_unkeyed": True,
                        "key_sensitive": True, "custom_sensitive": True,
                        "empty_handled": True, "outlen_bound": True,
                        "layout_rebuild": True, "vectors": tv}


def _packed_bytes(n):
    """Packed size in bytes of n trits (base-3 big-integer packing)."""
    return max(1, math.ceil(n * math.log2(3) / 8))


# ---------------------------------------------------------------- 8. Merkle tree
def merkle_tests():
    log("\n=== 8. Merkle tree over Lamport (h=2, 4 leaves) ===")
    t0 = time.time()
    mk = F.MerkleKey(2)
    t_keygen = time.time() - t0
    log(f"  tree keygen (4 OTS keypairs): {t_keygen:.1f}s")
    log(f"  root (hex): {F.trits_to_hex(mk.root)}")
    ots_sk_t, ots_pk_t, ots_sig_t = F.ots_pack_size_trits()
    ms_sig_t, ms_pk_t, ms_path_t, ms_tot_t = F.merkle_sig_size_trits(2)
    log(f"  OTS keypair: sk {ots_sk_t} trits ({_packed_bytes(ots_sk_t)} B packed), "
        f"pk {ots_pk_t} trits ({_packed_bytes(ots_pk_t)} B)")
    log(f"  Merkle signature: ots {ms_sig_t} trits ({_packed_bytes(ms_sig_t)} B) + "
        f"carried pk {ms_pk_t} trits ({_packed_bytes(ms_pk_t)} B) + path "
        f"{ms_path_t} trits ({_packed_bytes(ms_path_t)} B) = {ms_tot_t} trits "
        f"({_packed_bytes(ms_tot_t)} B packed)")
    log(f"  Merkle public key (root): {F.DIGEST_TRITS} trits "
        f"({_packed_bytes(F.DIGEST_TRITS)} B packed)")
    msg = b"B.A.S. // Merkle test message one"
    t0 = time.time()
    sig = mk.sign(msg, 0)
    t_sign = time.time() - t0
    t0 = time.time()
    ok = F.merkle_verify(msg, sig, mk.root)
    t_verify = time.time() - t0
    log(f"  TEST 1 correct signature verifies: {ok} "
        f"(sign {t_sign:.2f}s, verify {t_verify:.1f}s)")
    assert ok
    ok2 = F.merkle_verify(b"B.A.S. // Merkle test message onf", sig, mk.root)
    log(f"  TEST 2 tampered message fails: {not ok2}")
    assert not ok2
    sig_bad = dict(sig)
    sig_bad["ots"] = list(sig["ots"])
    d = F.hash_bytes(msg)
    wrong_j = ((d[0] + 1) + 1) % 3
    sig_bad["ots"][0] = mk.ots_sks[0][0][wrong_j]
    ok3 = F.merkle_verify(msg, sig_bad, mk.root)
    log(f"  TEST 3 tampered OTS signature (1 value swapped) fails: {not ok3}")
    assert not ok3
    sig_bad2 = dict(sig)
    sig_bad2["path"] = [list(reversed(p)) for p in sig["path"]]
    ok4 = F.merkle_verify(msg, sig_bad2, mk.root)
    log(f"  TEST 4 tampered authentication path fails: {not ok4}")
    assert not ok4
    wrong_root = list(mk.root)
    wrong_root[0] = 1 if wrong_root[0] != 1 else 0
    ok5 = F.merkle_verify(msg, sig, wrong_root)
    log(f"  TEST 5 wrong root fails: {not ok5}")
    assert not ok5
    # leaf reuse is refused by the signer.
    try:
        mk.sign(b"second message, same leaf", 0)
        reuse_refused = False
    except ValueError:
        reuse_refused = True
    log(f"  TEST 6 leaf reuse refused: {reuse_refused}")
    assert reuse_refused
    # remaining leaves all sign and verify; then the key is exhausted.
    for leaf in (1, 2, 3):
        s = mk.sign(f"leaf {leaf} message".encode(), leaf)
        assert F.merkle_verify(f"leaf {leaf} message".encode(), s, mk.root)
    log(f"  TEST 7 leaves 1-3 sign and verify: True; remaining: {mk.remaining()}")
    assert mk.remaining() == 0
    try:
        mk.sign(b"one too many")
        exhausted = False
    except ValueError:
        exhausted = True
    log(f"  TEST 8 signing past exhaustion refused: {exhausted}")
    assert exhausted
    # ots_pk_from_signature recovers only the revealed third.
    rec = F.ots_pk_from_signature(msg, sig["ots"])
    revealed = sum(1 for i in range(F.DIGEST_TRITS)
                   if rec[i][d[i] + 1] == sig["pk"][i][d[i] + 1])
    hidden_none = all(rec[i][j] is None for i in range(F.DIGEST_TRITS)
                      for j in range(3) if j != d[i] + 1)
    log(f"  TEST 9 ots_pk_from_signature recovers {revealed}/{F.DIGEST_TRITS} "
        f"revealed entries, all unrevealed entries None: {hidden_none}")
    assert revealed == F.DIGEST_TRITS and hidden_none
    RESULTS["merkle"] = {"height": 2, "leaves": 4,
                         "keygen_s": t_keygen, "sign_s": t_sign,
                         "verify_s": t_verify,
                         "root_hex": F.trits_to_hex(mk.root),
                         "ots_sk_packed_B": _packed_bytes(ots_sk_t),
                         "ots_pk_packed_B": _packed_bytes(ots_pk_t),
                         "sig_packed_B": _packed_bytes(ms_tot_t),
                         "sig_vs_rsa2048": _packed_bytes(ms_tot_t) / 256.0,
                         "leaf_reuse_refused": reuse_refused,
                         "exhaustion_refused": exhausted,
                         "pk_recovery_revealed_only": True}

def main():
    global _DDT_GLOBAL
    t_start = time.time()
    cross_check()
    bijectivity()
    DDT = ddt_lat()
    _DDT_GLOBAL = DDT
    seed, trail, best_cost = trails(DDT)
    trail_verify(seed, trail, best_cost)
    diffusion()
    cycles()
    birthday()
    keyed_tests()
    merkle_tests()
    log(f"\n=== battery complete in {time.time() - t_start:.0f}s ===")
    with open("/home/hatch/workspace/ternary-hash/r3xof_v4_13_tests.json", "w") as fh:
        json.dump(RESULTS, fh, indent=1, default=str)
    log("results saved to r3xof_v4_13_tests.json")
    # verdict summary
    log("\n=== verdict summary ===")
    log(f"  best {ROUNDS}-round trail: 2^-{RESULTS['trail_best']['cost']:.1f} "
        f"vs target 2^-256 -> "
        f"{'PASS' if RESULTS['trail_best']['cost'] > TARGET else 'FAIL'} "
        f"(margin {RESULTS['trail_best']['margin']:+.1f} bits)")
    log(f"  DDT max: {RESULTS['ddt']['max']}/27; bijectivity: "
        f"{RESULTS['bijectivity']['perm']}; avalanche at {ROUNDS} rounds: "
        f"{RESULTS['avalanche'][ROUNDS]:.4f} (random 0.6667); fixed points: "
        f"{RESULTS['cycles']['fixed']}; 2-cycles: {RESULTS['cycles']['two_cycles']}")
    log(f"  keyed mode: all 7 checks PASS "
        f"(deterministic, differs from unkeyed, key/custom sensitive, "
        f"empty handled, out_len bound, layout rebuild)")
    log(f"  Merkle h=2: keygen {RESULTS['merkle']['keygen_s']:.1f}s, "
        f"signature {RESULTS['merkle']['sig_packed_B']} B packed "
        f"({RESULTS['merkle']['sig_vs_rsa2048']:.1f}x RSA-2048), "
        f"leaf reuse refused, exhaustion refused")


if __name__ == "__main__":
    main()
