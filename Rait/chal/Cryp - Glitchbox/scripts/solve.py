"""Glitchbox solve. Run: python solve.py <dir with mlkem.py+capture.txt> [m] [beta]
Needs fpylll (WSL venv). Uses hints.json/dom.json from hints.py + prop.py."""
import sys, json, hashlib, time
sys.argv += [] if len(sys.argv) > 2 else ['200']
exec(open('hints.py').read().split("hints = []")[0])
from fpylll import IntegerMatrix, LLL, BKZ
from fpylll.algorithms.bkz2 import BKZReduction
m_rows = int(sys.argv[2]); beta_max = int(sys.argv[3]) if len(sys.argv) > 3 else 30
H = json.load(open('hints.json'))['hints']; dom = json.load(open('dom.json'))
PN = ['s0', 's1']
import os, random
if os.environ.get("SIM"):  # self-test: fresh key, NSIM unknown coeffs, no extra hints
    _d = os.urandom(32); _ek, _ = M.pke_keygen(_d); t = T(_ek); A = M.gen_matrix(_ek[768:])
    _r, _sg = M.G(_d + bytes([2])); _s = [M.cbd(3, M.PRF(3, _sg, i)) for i in range(2)]
    _u = set(random.sample([(p, i) for p in (0, 1) for i in range(256)], int(os.environ["NSIM"])))
    dom = {PN[p]: [[x if x <= Q//2 else x-Q] if (p, i) not in _u else list(range(-3, 4)) for i, x in enumerate(_s[p])] for p in (0, 1)}
    H = []
    _e = [M.cbd(3, M.PRF(3, _sg, 2+i)) for i in range(2)]
    for _ in range(int(os.environ.get("KSIM", "0"))):   # synthetic deep hints from the true key
        nm = random.choice(['s0', 's1', 'e0']); L = random.randint(4, 7); pos = random.randrange(256)
        src = (_s if nm[0] == 's' else _e)[int(nm[1])]
        H.append((0, nm, L, pos, sum(a*b for a, b in zip(rows[L-1][pos], src)) % Q))
unk = [(p, i) for p in (0, 1) for i in range(256) if len(dom[PN[p]][i]) != 1]
n = len(unk); print("unknown s coeffs", n)
s_known = [[(dom[PN[p]][i][0] if len(dom[PN[p]][i]) == 1 else 0) for i in range(256)] for p in (0, 1)]
def e_of(s):  # e = INTT(t - A ntt(s)), affine in s
    sh = [M.ntt(x) for x in s]
    return [M.intt(M.sub(t[i], M.add(M.mul_ntt(A[i][0], sh[0]), M.mul_ntt(A[i][1], sh[1])))) for i in range(2)]
def lin(s):  # linear part only
    sh = [M.ntt(x) for x in s]
    return [M.intt(M.add(M.mul_ntt(A[i][0], sh[0]), M.mul_ntt(A[i][1], sh[1]))) for i in range(2)]
e0 = e_of(s_known)
c = e0[0] + e0[1]                       # e = c - B x
B = []                                  # B[col] = 512-vector
for p, i in unk:
    u = [[0]*256, [0]*256]; u[p][i] = 1
    l = lin(u); B.append(l[0] + l[1])
# exact constraints: G x = g mod q
G, g = [], []
for r, name, L, pos, b in H:
    row = rows[L-1][pos]
    if name[0] == 's':
        if L <= 3: continue
        p = int(name[1])
        val = (b - sum(row[i]*s_known[p][i] for i in range(256))) % Q
        G.append([row[i] if pp == p else 0 for pp, i in unk]); g.append(val)
    else:
        p = int(name[1])  # row . e_p = b ; e_p = c_p - B_p x
        cp = c[256*p:256*p+256]
        val = (sum(row[i]*cp[i] for i in range(256)) - b) % Q   # row.B_p x = row.c_p - b
        G.append([sum(row[i]*B[k][256*p+i] for i in range(256)) % Q for k in range(n)]); g.append(val)
print("exact constraints", len(G))
# pick error rows not already exact-known
sel = [i for i in range(512)][:m_rows]
# exact constraints G x = g (mod q): RREF, x_pivot = g' - sum G'[pivot,f] x_f
Gm = [row[:] + [gv] for row, gv in zip(G, g)]
piv = []; rr = 0
for col in range(n):
    pr = next((i for i in range(rr, len(Gm)) if Gm[i][col] % Q), None)
    if pr is None: continue
    Gm[rr], Gm[pr] = Gm[pr], Gm[rr]
    iv = inv(Gm[rr][col]); Gm[rr] = [v*iv % Q for v in Gm[rr]]
    for i in range(len(Gm)):
        if i != rr and Gm[i][col]:
            f = Gm[i][col]; Gm[i] = [(a - f*b) % Q for a, b in zip(Gm[i], Gm[rr])]
    piv.append(col); rr += 1
    if rr == len(Gm): break
free = [c_ for c_ in range(n) if c_ not in piv]
print("pivots", len(piv), "free", len(free), flush=True)
def xvec(fv, const):
    """x with free part fv, pivots from RREF (const: include g' term)"""
    x = [0]*n
    for f_, v in zip(free, fv): x[f_] = v
    for r_, p_ in enumerate(piv):
        x[p_] = ((Gm[r_][n] if const else 0) - sum(Gm[r_][f_]*x[f_] for f_ in free)) % Q
    return x
m = len(sel)
def Bx(x): return [sum(B[a][i]*x[a] for a in range(n)) % Q for i in sel]
rowsL = []
for fi in range(len(free)):
    u = [0]*len(free); u[fi] = 1
    x = xvec(u, False); rowsL.append(x + Bx(x) + [0])
for p_ in piv:
    x = [0]*n; x[p_] = Q; rowsL.append(x + [0]*m + [0])
for b_ in range(m):
    rowsL.append([0]*n + [Q if j == b_ else 0 for j in range(m)] + [0])
x0 = xvec([0]*len(free), True)
rowsL.append(x0 + [(v - c[i]) % Q for v, i in zip(Bx(x0), sel)] + [1])
d = len(rowsL)
Mx = IntegerMatrix.from_matrix(rowsL)
def check(v):
    if abs(v[-1]) != 1: return None
    x = [v[a]*v[-1] for a in range(n)]
    if max(map(abs, x)) > 3: return None
    s = [list(s_known[0]), list(s_known[1])]
    for (p, i), xv in zip(unk, x): s[p][i] = xv
    e = e_of(s)
    if all(min(v_, Q-v_) <= 3 for poly in e for v_ in poly): return s
import os
if os.path.exists('lll_%d.json' % m_rows) and not os.environ.get('SIM'):
    Mx = IntegerMatrix.from_matrix(json.load(open('lll_%d.json' % m_rows)))
else:
    t0 = time.time(); LLL.reduction(Mx); print("LLL", round(time.time()-t0), "s", flush=True)
    if not os.environ.get('SIM'): json.dump([list(Mx[i]) for i in range(d)], open('lll_%d.json' % m_rows, 'w'))
def shortest(): return min((sum(v*v for v in Mx[i])**0.5, i) for i in range(d) if any(Mx[i]))
print("shortest after LLL %.1f (target ~23)" % shortest()[0], flush=True)
for beta in list(range(10, 30, 4)) + list(range(30, beta_max+1, 2)):
    for r_ in range(d):
        s = check(list(Mx[r_]))
        if s: break
    else:
        s = None
    if s: break
    t0 = time.time(); par = BKZ.Param(block_size=beta, max_loops=2, strategies=os.path.expanduser("~/glitch-venv/strategies/default.json"), flags=BKZ.AUTO_ABORT|BKZ.MAX_LOOPS|BKZ.GH_BND)
    ft = os.environ.get("FT", "mpfr"); BKZ.reduction(Mx, par, float_type=ft, **({"precision": 120} if ft == "mpfr" else {}))  # double/dpe hit fplll's babai loop here
    print("BKZ", beta, round(time.time()-t0), "s, shortest %.1f" % shortest()[0], flush=True)
else:
    for r_ in range(d):
        s = check(list(Mx[r_]))
        if s: break
if not s: sys.exit("not found")
os.environ.get('SIM') or json.dump(s, open('s.json', 'w')); print("s recovered: row", r_, "beta", beta, "| s0[:16] =", s[0][:16])
