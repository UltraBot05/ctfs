import json, sys, itertools
from itertools import combinations

d = json.load(open(sys.argv[1], 'rb'))
cal = d['calibration']

def solve_mod(A, b, p):
    # solve A x = b over F_p, A list of rows; return one solution (assumes full rank / consistent)
    n = len(A[0])
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    rows = len(M)
    pivcols = []
    r = 0
    for c in range(n):
        piv = None
        for i in range(r, rows):
            if M[i][c] % p != 0:
                piv = i; break
        if piv is None:
            continue
        M[r], M[piv] = M[piv], M[r]
        inv = pow(M[r][c], -1, p)
        M[r] = [(x*inv) % p for x in M[r]]
        for i in range(rows):
            if i != r and M[i][c] % p != 0:
                f = M[i][c]
                M[i] = [(M[i][k]-f*M[r][k]) % p for k in range(n+1)]
        pivcols.append(c); r += 1
        if r == n: break
    # check consistency of remaining rows
    x = [0]*n
    for idx, c in enumerate(pivcols):
        x[c] = M[idx][n] % p
    return x

# ---- Cal 0: Linear register ----
c0 = cal[0]; p0 = c0['p']; iw = c0['input_width']; ow = c0['output_width']
probes = c0['probes']
matrix = []
for j in range(ow):
    A = []; b = []
    for inp, out in probes:
        if out[j] is not None:
            A.append(inp); b.append(out[j])
    row = solve_mod(A, b, p0)
    # verify
    for inp, out in probes:
        if out[j] is not None:
            assert sum(row[k]*inp[k] for k in range(iw)) % p0 == out[j] % p0
    matrix.append(row)
ans0 = matrix
print("CAL0:", ans0)

# ---- Cal 1: Damaged polynomial ----
c1 = cal[1]; p1 = c1['p']; deg = c1['degree_bound']; corrupt = c1['corrupt']
rows = c1['rows']
ncoef = deg+1
n = len(rows)
found = None
# choose which 'corrupt' indices are wrong -> remaining good; fit from good
for corr in combinations(range(n), corrupt):
    good = [i for i in range(n) if i not in corr]
    # fit degree deg poly from first ncoef good points, verify all good
    pts = [rows[i] for i in good[:ncoef]]
    A = [[ (x**k) % p1 for k in range(ncoef)] for x,y in pts]
    b = [y for x,y in pts]
    try:
        coef = solve_mod(A, b, p1)
    except Exception:
        continue
    ok = True
    for i in good:
        x,y = rows[i]
        val = sum(coef[k]*pow(x,k,p1) for k in range(ncoef)) % p1
        if val != y % p1:
            ok = False; break
    if ok:
        # also confirm corrupt ones are actually wrong (exactly 5)
        wrong = []
        for i in range(n):
            x,y = rows[i]
            val = sum(coef[k]*pow(x,k,p1) for k in range(ncoef)) % p1
            if val != y % p1: wrong.append(i)
        if sorted(wrong) == sorted(corr):
            found = (coef, sorted(corr)); break
coef, corr = found
ans1 = [coef, corr]
print("CAL1:", ans1)

# ---- Cal 2: CRT ----
c2 = cal[2]; mods = c2['moduli']; res = c2['residues']
from math import prod
Mtot = prod(mods)
x = 0
for m, a in zip(mods, res):
    Mi = Mtot//m
    x = (x + a*Mi*pow(Mi, -1, m)) % Mtot
ans2 = x % Mtot
# verify
for m,a in zip(mods,res): assert ans2 % m == a
print("CAL2:", ans2)

# ---- Cal 3: Subset moments ----
c3 = cal[3]; p3 = c3['p']; els = c3['elements']; mom = c3['moments_1_to_6']
ans3 = None
for comb in combinations(range(len(els)), 6):
    ok = True
    for k in range(1,7):
        s = sum(pow(els[i],k,p3) for i in comb) % p3
        if s != mom[k-1] % p3:
            ok=False; break
    if ok:
        ans3 = sorted(comb); break
print("CAL3:", ans3)

allans = [ans0, ans1, ans2, ans3]
json.dump(allans, open(sys.argv[2],'w'))
print("SAVED")
