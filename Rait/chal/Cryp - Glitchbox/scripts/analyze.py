import sys, importlib.util
D = sys.argv[1]
spec = importlib.util.spec_from_file_location("mlkem", D + "/mlkem.py"); M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
Q = M.Q
lines = open(D + "/capture.txt").read().splitlines()
kv = {}; runs = []
for l in lines:
    if l.startswith('run'):
        runs.append(bytes.fromhex(l.split('=')[1].strip()))
    elif '=' in l and not l.startswith('#'):
        k, v = l.split('='); kv[k.strip()] = bytes.fromhex(v.strip())
ek = kv['published_ek']
def T(e): return [M.byte_decode(e[384*i:384*(i+1)], 12) for i in range(2)]
t = T(ek); rho = ek[768:]
A = M.gen_matrix(rho)
inv = lambda x: pow(x, Q-2, Q)
inv2 = inv(2)

def peel(D):
    """undo forward layers from the last one; yield (layer_index, state) where state = diff before that layer"""
    f = list(D); k = 127; length = 2; layer = 7
    out = [(8, list(f))]
    while length <= 128:
        for start in range(256 - 2*length, -1, -2*length):
            z = M.ZETAS[k]; k -= 1
            for j in range(start, start+length):
                x, y = f[j], f[j+length]
                f[j] = (x+y)*inv2 % Q
                f[j+length] = (x-y)*inv2*inv(z) % Q
        out.append((layer, list(f))); layer -= 1; length *= 2
    return out  # out[i] = (L, state before layer L i.e. after layer L-1); (8,...) is output
# sanity: peel of ntt(x) all the way = x
import random
x = [random.randrange(Q) for _ in range(256)]
assert peel(M.ntt(x))[-1][1] == x

def solveS(dt):
    """dt[i] = sum_j A[i][j] o ds[j] per slot; 2x2 over Zq[X]/(X^2-g)"""
    ds = [[0]*256, [0]*256]
    for s in range(128):
        g = M.GAMMAS[s]
        mul = lambda a, b: ((a[0]*b[0]+a[1]*b[1]*g) % Q, (a[0]*b[1]+a[1]*b[0]) % Q)
        a = [[(A[i][j][2*s], A[i][j][2*s+1]) for j in range(2)] for i in range(2)]
        det = tuple((p-q) % Q for p, q in zip(mul(a[0][0], a[1][1]), mul(a[0][1], a[1][0])))
        n = (det[0]*det[0] - det[1]*det[1]*g) % Q
        dinv = (det[0]*inv(n) % Q, (-det[1])*inv(n) % Q)
        b = [(dt[i][2*s], dt[i][2*s+1]) for i in range(2)]
        x0 = mul(dinv, tuple((p-q) % Q for p, q in zip(mul(a[1][1], b[0]), mul(a[0][1], b[1]))))
        x1 = mul(dinv, tuple((p-q) % Q for p, q in zip(mul(a[0][0], b[1]), mul(a[1][0], b[0]))))
        ds[0][2*s], ds[0][2*s+1] = x0; ds[1][2*s], ds[1][2*s+1] = x1
    return ds

def sc(v): return v - Q if v > Q//2 else v
def describe(vec):
    best = None
    for L, st in peel(vec):
        nz = [i for i, v in enumerate(st) if v]
        if len(nz) <= 2 and best is None: best = (L-1, [(i, sc(st[i])) for i in nz])
    return best

for r, e2 in enumerate(runs):
    if e2[768:] != rho: print(r, 'rho differs'); continue
    t2 = T(e2)
    dt = [[(a-b) % Q for a, b in zip(t2[i], t[i])] for i in range(2)]
    nzc = [any(dt[i]) for i in range(2)]
    if not any(nzc): print(r, 'none'); continue
    res = []
    for i in range(2):
        if any(dt[i]): res.append(('e%d' % i, describe(dt[i])))
    ds = solveS(dt)
    for j in range(2):
        if any(ds[j]): res.append(('s%d' % j, describe(ds[j])))
    print(r, res)
