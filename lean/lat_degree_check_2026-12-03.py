#!/usr/bin/env python3
"""Step-2 ground truth for the r3XOF Lean formalization (2026-12-03).

Verifies, from _CHI_X17_TABLE in r3xof_v4.py (ground truth, NOT from Lean):
  1. table == x^17 on all 27 entries (independent GF(27) implementation,
     same polynomial x^3+2x+1 / t^3 = t+2 as R3xofLean/GF27.lean);
  2. LAT: for all a,b != 0, with N_c = #{x : Tr(b*chi(x)) - Tr(a*x) = c},
     S(a,b) = N0^2+N1^2+N2^2 - N0*N1 - N1*N2 - N0*N2 <= 81 (i.e.
     |correlation| <= 1/3), and the pairs attaining 81;
  3. Algebraic degree: each output trit as a polynomial in the 3 input
     trits over GF(3) (canonical form, each variable degree <= 2, solved
     by exact GF(3) linear algebra); total degree per trit and the
     degree-5 monomial witnesses.
"""
import sys
sys.path.insert(0, "/home/hatch/workspace/ternary-hash")
from r3xof_v4 import _CHI_X17_TABLE as TABLE

# --- GF(27) = GF(3)[t]/(t^3+2t+1); element = (a,b,c) = a + b t + c t^2 ---
def add(x, y):
    return tuple((xi + yi) % 3 for xi, yi in zip(x, y))

def sub(x, y):
    return tuple((xi - yi) % 3 for xi, yi in zip(x, y))

def mul(x, y):
    a, b, c = x
    d, e, f = y
    p0 = a * d
    p1 = a * e + b * d
    p2 = a * f + b * e + c * d
    p3 = b * f + c * e
    p4 = c * f
    return ((p0 + 2 * p3) % 3, (p1 + p3 + 2 * p4) % 3, (p2 + p4) % 3)

def pw(x, n):
    r = (1, 0, 0)
    for _ in range(n):
        r = mul(r, x)
    return r

def idx(x):
    return x[0] + 3 * x[1] + 9 * x[2]

def trip(i):
    return (i % 3, (i // 3) % 3, (i // 9) % 3)

def tr(x):
    """Trace GF(27)->GF(3): x + x^3 + x^9. Returns a GF(3) value 0,1,2."""
    t = add(add(x, pw(x, 3)), pw(x, 9))
    assert t[1] == 0 and t[2] == 0, f"trace not in GF(3): {t}"
    return t[0]

# --- 1. table == x^17 ---
ok = all(TABLE[idx(trip(i))] == idx(pw(trip(i), 17)) for i in range(27))
print("1. table == x^17 on all 27:", ok)
assert ok

chi = [trip(TABLE[i]) for i in range(27)]  # chi as digit triples, by input index

# trace GF(3)-linearity spot check (exact, all pairs)
lin = all(tr(add(trip(i), trip(j))) == (tr(trip(i)) + tr(trip(j))) % 3
          for i in range(27) for j in range(27))
print("   trace is GF(3)-linear (all 729 pairs):", lin)
assert lin
# trace values are balanced: each of 0,1,2 hit exactly 9 times
from collections import Counter
print("   trace value counts over 27 elements:", dict(Counter(tr(trip(i)) for i in range(27))))

# --- 2. LAT count formulation ---
def lat_expr(a, b):
    N = [0, 0, 0]
    for i in range(27):
        x = trip(i)
        v = (tr(mul(trip(b), chi[i])) - tr(mul(trip(a), x))) % 3
        N[v] += 1
    n0, n1, n2 = N
    return n0 * n0 + n1 * n1 + n2 * n2 - n0 * n1 - n1 * n2 - n0 * n2, N

mx = -1
attain = []
dist = Counter()
for a in range(1, 27):
    for b in range(1, 27):
        s, N = lat_expr(a, b)
        dist[s] += 1
        if s > mx:
            mx = s
            attain = [(a, b, N)]
        elif s == mx:
            attain.append((a, b, N))
print(f"2. LAT: max S(a,b) over a,b != 0 = {mx} (bound is 81); "
      f"#attaining pairs = {len(attain)}")
print("   attaining (a,b,N) first 10:", attain[:10])
print("   distribution of S values:", dict(sorted(dist.items())))
print("   max |correlation| = sqrt(max)/27 =", (mx ** 0.5) / 27)
assert mx == 81, f"LAT max is {mx}, not 81 -- STOP, claim 'max 1/3' is wrong"
# also the a=0 or b=0 cases (excluded from the theorem, for the record)
s00, _ = lat_expr(0, 0)
print(f"   (record) S(0,0) = {s00}  [a=b=0: all mass on c=0, S=27^2=729]")

# --- 3. Algebraic degree: canonical polynomial of each output trit ---
def solve_gf3(A, b):
    """Solve A x = b over GF(3); A is n x n list of lists, b length n."""
    n = len(A)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = next(r for r in range(col, n) if M[r][col] % 3 != 0)
        M[col], M[piv] = M[piv], M[col]
        inv = {1: 1, 2: 2}[M[col][col] % 3]
        M[col] = [(v * inv) % 3 for v in M[col]]
        for r in range(n):
            if r != col and M[r][col] % 3 != 0:
                f = M[r][col] % 3
                M[r] = [(M[r][k] - f * M[col][k]) % 3 for k in range(n + 1)]
    return [M[i][n] % 3 for i in range(n)]

monoms = [(i, j, k) for i in range(3) for j in range(3) for k in range(3)]
# design matrix: rows = input points (a,b,c), cols = monomials x0^i x1^j x2^k
A = [[pow(a, i) * pow(b, j) * pow(c, k) % 3
      for (i, j, k) in monoms]
     for (a, b, c) in (trip(i) for i in range(27))]
print("3. Algebraic degree (canonical form, each variable degree <= 2):")
maxdeg = 0
for t in range(3):  # output trit
    fvals = [chi[i][t] for i in range(27)]
    coeff = solve_gf3(A, fvals)
    terms = [(coeff[m], monoms[m]) for m in range(27) if coeff[m] % 3 != 0]
    # verify the polynomial reproduces the function on all 27 inputs
    for (a, b, c) in (trip(i) for i in range(27)):
        v = sum(cf * pow(a, i) * pow(b, j) * pow(c, k)
                for cf, (i, j, k) in terms) % 3
        assert v == chi[idx((a, b, c))][t]
    deg = max(i + j + k for _, (i, j, k) in terms)
    maxdeg = max(maxdeg, deg)
    d5 = [(cf, e) for cf, e in terms if sum(e) == 5]
    print(f"   output trit {t}: {len(terms)} terms, total degree {deg}, "
          f"degree-5 terms: {d5}")
    print(f"     terms (coeff, (e0,e1,e2)): {terms}")
print(f"   MAX degree over output trits = {maxdeg}")
assert maxdeg == 5, f"degree is {maxdeg}, not 5 -- STOP, claim 'degree 5' is wrong"
print("ALL CHECKS PASSED: LAT max 1/3 (S<=81, tight), degree 5 (tight).")
