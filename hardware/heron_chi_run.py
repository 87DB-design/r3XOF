#!/usr/bin/env python3
"""Run the r3XOF v3 x^17 chi (CRT form) on real IBM Quantum hardware.

Self-contained Mac runner: the circuit builder (GF(27) CRT encoding,
doubling-mod-13, 20-qubit core) is copied VERBATIM from
heron_chi_2026-12-01.py, because that module hard-codes /home/hatch
paths and cannot be imported on the Mac. The Y table is inlined below
and cross-checked classically (part-2 check) before any shots are spent.

Usage (on the Mac, in the same folder as heron_run.py):
    python3 heron_chi_run.py --backend fake    # verify end to end, no account
    python3 heron_chi_run.py --backend aer     # ideal check, 27/27 expected
    python3 heron_chi_run.py --backend heron   # REAL ibm_fez run (needs the
                                               # saved IBM Quantum account)

One job, 27 circuits (one per chi input), --shots each (default 1024).
Output: heron_chi_results_<backend>_<YYYY-MM-DD_HHMM>.json in this folder.
Send that JSON back and it gets filed with the run record.

Scoring per input: expected = the 5-bit string for chi(input); valid =
decoded residue <= 13 (residue 14/15 are don't-care states of the
doubling circuit). The FakeFez model scored 0.8455 expected-outcome
rate at 128 shots; the real [E] run's per-CZ scaling projects ~0.29
at 142 CZ, so the real number is the one that settles it.
"""
import argparse
import json
import sys
import time
from datetime import datetime

# x^17 chi table, index = x0 + 3*x1 + 9*x2 (mod-3 digits), from
# chi_search_2026-12-01.json phase_B/gf27_powers[5] — the same table
# r3xof_v3.py uses. DDT max 3/27, LAT max 1/3, degree 5.
Y = [0, 1, 2, 21, 24, 19, 15, 11, 12, 20, 26, 8, 6, 25, 23,
     7, 22, 18, 10, 4, 13, 5, 9, 17, 3, 16, 14]


# ---------------------------------------------------------------- GF(27) + CRT
# (verbatim from heron_chi_2026-12-01.py)
def gf27_mul(x, y):
    a0, a1, a2 = x
    b0, b1, b2 = y
    p0 = a0 * b0
    p1 = a0 * b1 + a1 * b0
    p2 = a0 * b2 + a1 * b1 + a2 * b0
    p3 = a1 * b2 + a2 * b1
    p4 = a2 * b2
    return ((p0 + 2 * p3) % 3, (p1 + p3 + 2 * p4) % 3, (p2 + p4) % 3)


def gf27_pow(x, d):
    r = (1, 0, 0)
    base = x
    while d:
        if d & 1:
            r = gf27_mul(r, base)
        base = gf27_mul(base, base)
        d >>= 1
    return r


GEN = (0, 1, 0)
_DLOG = {}
_cur = (1, 0, 0)
for _k in range(26):
    _DLOG[_cur[0] + 3 * _cur[1] + 9 * _cur[2]] = _k
    _cur = gf27_mul(_cur, GEN)


def crt(p, r):
    for k in range(26):
        if k % 2 == p and k % 13 == r:
            return k
    return None


def encode_idx(idx):
    """Field-element index -> (parity, residue) code; zero -> (0, 13)."""
    if idx == 0:
        return (0, 13)
    k = _DLOG[idx]
    return (k % 2, k % 13)


def decode_code(code):
    p, r = code
    if r == 13:
        return 0
    k = crt(p, r)
    gk = gf27_pow(GEN, k)
    return gk[0] + 3 * gk[1] + 9 * gk[2]


def chi_crt(code):
    """Chi in CRT code: parity untouched, residue x4 mod 13 (13 fixed)."""
    p, r = code
    return (p, (4 * r) % 13 if r != 13 else 13)


# ---------------------------------------------------------------- doubling
# (verbatim from heron_chi_2026-12-01.py)
def doubling(qc, reg, spare, anc):
    """One doubling mod 13 on a 4-bit register.
    reg: [b0,b1,b2,b3] qubit indices (bit0..bit3); spare: qubit holding |0>;
    anc: [t1,t2,c,w1,w2,w3,w4] fresh ancilla qubits (all |0>).
    Maps r -> 2r mod 13 for r in 0..12, 13 -> 13.
    Returns (new_reg, new_spare): new_reg = [spare,b0,b1,b2], new_spare = b3."""
    b0, b1, b2, b3 = reg
    t1, t2, c, w1, w2, w3, w4 = anc
    # condition c = b3 | (b2 & b1 & b0)   [r >= 7]
    qc.ccx(b1, b0, t1)
    qc.ccx(b2, t1, t2)
    qc.ccx(b3, t2, c)
    qc.cx(b3, c)
    qc.cx(t2, c)
    # s bits (s0..s4) = (spare, b0, b1, b2, b3); subtract 13 if c (K=13: bits 0,2,3)
    s = [spare, b0, b1, b2, b3]
    # bit 0 (K0=1): borrow1 = ~s0 & c ; d0 = s0 ^ c
    qc.x(s[0])
    qc.ccx(s[0], c, w1)
    qc.x(s[0])
    qc.cx(c, s[0])
    # bit 1 (K1=0): borrow2 = ~s1 & w1 ; d1 = s1 ^ w1
    qc.x(s[1])
    qc.ccx(s[1], w1, w2)
    qc.x(s[1])
    qc.cx(w1, s[1])
    # bit 2 (K2=1): borrow3 = maj(~s2, c, w2) ; d2 = s2 ^ c ^ w2
    qc.x(s[2])
    qc.ccx(s[2], c, w3)
    qc.ccx(s[2], w2, w3)
    qc.ccx(c, w2, w3)
    qc.x(s[2])
    qc.cx(c, s[2])
    qc.cx(w2, s[2])
    # bit 3 (K3=1): borrow4 = maj(~s3, c, w3) ; d3 = s3 ^ c ^ w3
    qc.x(s[3])
    qc.ccx(s[3], c, w4)
    qc.ccx(s[3], w3, w4)
    qc.ccx(c, w3, w4)
    qc.x(s[3])
    qc.cx(c, s[3])
    qc.cx(w3, s[3])
    # bit 4 (K4=0): d4 = s4 ^ w4
    qc.cx(w4, s[4])
    return ([spare, b0, b1, b2], b3)


def build_chi_crt_core():
    """20 qubits: 0=parity, 1..5=residue pool R0..R4, 6..12=doubling-1
    ancillas, 13..19=doubling-2 ancillas. Returns (circuit, final_reg)
    where final_reg lists the qubits holding residue bits (1,2,4,8)."""
    from qiskit import QuantumCircuit
    qc = QuantumCircuit(20, name="chi_x17_crt")
    reg1, _s1 = doubling(qc, [1, 2, 3, 4], 5, [6, 7, 8, 9, 10, 11, 12])
    reg2, _s2 = doubling(qc, reg1, _s1, [13, 14, 15, 16, 17, 18, 19])
    return qc, reg2  # reg2 = [4, 5, 1, 2] as bits (1,2,4,8); parity = qubit 0


def decode_crt_bitstring(bs):
    """5-bit classical string (cbit4..cbit0, left to right) -> element index.
    cbit0 = parity; cbit1..cbit4 = residue bits (1,2,4,8)."""
    b = bs.zfill(5)
    parity = int(b[4])
    residue = int(b[3]) + 2 * int(b[2]) + 4 * int(b[1]) + 8 * int(b[0])
    return decode_code((parity, residue)), (parity, residue)


def expected_bitstring(out_idx):
    """The 5-bit measured string the chi output should produce."""
    p, r = encode_idx(out_idx)
    return f"{r:04b}{p}"


# ---------------------------------------------------------------- sampler
def get_sampler(backend_name):
    """Return (sampler, transpile_target, label). Mirrors heron_run.py."""
    from qiskit_aer import AerSimulator
    if backend_name == "heron":
        from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2
        try:
            service = QiskitRuntimeService()
        except Exception as exc:
            print("ERROR: no saved IBM Quantum account found.")
            print("On the Mac, save it once with:")
            print('  QiskitRuntimeService.save_account('
                  'channel="ibm_quantum", token="<IBM API token>")')
            print(f"Underlying error: {exc}")
            sys.exit(1)
        backend = service.backend("ibm_fez")
        return SamplerV2(mode=backend), backend, "ibm_fez"
    if backend_name == "fake":
        from qiskit_ibm_runtime import SamplerV2
        from qiskit_ibm_runtime.fake_provider import FakeFez
        from qiskit_aer.noise import NoiseModel
        aer = AerSimulator()
        aer.set_options(noise_model=NoiseModel.from_backend(FakeFez()))
        return SamplerV2(mode=aer), FakeFez(), "fake_fez"
    if backend_name == "aer":
        from qiskit_ibm_runtime import SamplerV2
        aer = AerSimulator()
        return SamplerV2(mode=aer), aer, "aer_ideal"
    raise ValueError(f"unknown backend: {backend_name}")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--backend", choices=["heron", "fake", "aer"],
                    default="fake",
                    help="heron = real ibm_fez (Mac, needs account)")
    ap.add_argument("--shots", type=int, default=1024)
    args = ap.parse_args()

    print("r3XOF v3 x^17 CHI -- HERON RUN (one chi column, 27 inputs)")

    # 0. Classical cross-check: the CRT encoding must reproduce Y exactly.
    ok = sum(1 for i in range(27)
             if decode_code(chi_crt(encode_idx(i))) == Y[i])
    print(f"  classical check: CRT-code chi reproduces Y: {ok}/27")
    assert ok == 27, "copied builder does not reproduce the x^17 table"

    # 1. Build the 27 test circuits: prep + core + measure.
    from qiskit import QuantumCircuit, transpile
    core, final_reg = build_chi_crt_core()
    assert final_reg == [4, 5, 1, 2]
    print(f"  core: {core.num_qubits} qubits, {dict(core.count_ops())}")
    circuits = []
    for i in range(27):
        p, r = encode_idx(i)
        qc = QuantumCircuit(20, 5, name=f"chi_in{i}")
        if p:
            qc.x(0)
        for j in range(4):
            if (r >> j) & 1:
                qc.x(1 + j)
        qc.compose(core, inplace=True)
        qc.measure([0, 4, 5, 1, 2], list(range(5)))
        circuits.append(qc)

    # 2. Transpile + submit one job.
    sampler, target, label = get_sampler(args.backend)
    print(f"backend: {label}, shots per input: {args.shots}")
    t0 = time.time()
    t_circuits = transpile(circuits, target, optimization_level=3)
    depth = max(c.depth() for c in t_circuits)
    cz = max(c.count_ops().get("cz", 0) for c in t_circuits)
    print(f"  transpiled (level 3, with layout): depth {depth}, CZ {cz} "
          f"(max over circuits, {time.time() - t0:.1f}s)")
    job = sampler.run(t_circuits, shots=args.shots)
    print(f"  job id: {job.job_id()}")
    result = job.result()

    # 3. Score every input.
    rows = []
    for i in range(27):
        counts = result[i].data.c.get_counts()
        total = sum(counts.values())
        exp_bs = expected_bitstring(Y[i])
        good = counts.get(exp_bs, 0)
        valid = sum(n for bs, n in counts.items()
                    if decode_crt_bitstring(bs)[1][1] <= 13)
        top = sorted(counts.items(), key=lambda kv: -kv[1])[:3]
        top_dec = [(bs, decode_crt_bitstring(bs)[0], n) for bs, n in top]
        rows.append({
            "input": i,
            "expected_index": Y[i],
            "expected_bitstring": exp_bs,
            "counts": counts,
            "shots": total,
            "expected_rate": good / total if total else 0.0,
            "valid_rate": valid / total if total else 0.0,
            "top_decoded": top_dec,
        })
        print(f"  in {i:2d} -> want {Y[i]:2d} ({exp_bs}): "
              f"{good}/{total} = {good / total:.3f}  "
              f"valid {valid / total:.3f}  top {top_dec}")

    mean_rate = sum(r["expected_rate"] for r in rows) / 27
    worst = min(rows, key=lambda r: r["expected_rate"])
    best = max(rows, key=lambda r: r["expected_rate"])
    top_correct = sum(1 for r in rows
                      if r["top_decoded"][0][1] == r["expected_index"])
    print(f"\n  SUMMARY: mean expected rate {mean_rate:.3f}, "
          f"worst {worst['expected_rate']:.3f} (input {worst['input']}), "
          f"best {best['expected_rate']:.3f} (input {best['input']}), "
          f"inputs with expected outcome on top: {top_correct}/27")

    stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    out = (f"heron_chi_results_{label}_{stamp}.json")
    with open(out, "w") as f:
        json.dump({
            "chi": "x^17 over GF(27) (r3XOF v3), CRT form",
            "backend": label,
            "job_id": job.job_id(),
            "shots_per_input": args.shots,
            "transpiled_depth": depth,
            "transpiled_cz": cz,
            "mean_expected_rate": mean_rate,
            "worst_input": worst["input"],
            "worst_rate": worst["expected_rate"],
            "best_input": best["input"],
            "best_rate": best["expected_rate"],
            "inputs_top_correct": top_correct,
            "rows": rows,
        }, f, indent=1, default=str)
    print(f"  wrote {out}")


if __name__ == "__main__":
    main()
