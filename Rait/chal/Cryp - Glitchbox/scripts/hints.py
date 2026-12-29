import sys, itertools, json
exec(open('analyze.py').read().split("for r, e2 in enumerate(runs):")[0])
def partial(f, L):
    """apply first L layers of NTT"""
    f = list(f); k = 1; length = 128
    for _ in range(L):
        for start in range(0, 256, 2*length):
            z = M.ZETAS[k]; k += 1
            for j in range(start, start+length):
                t_ = z*f[j+length] % Q; f[j+length] = (f[j]-t_) % Q; f[j] = (f[j]+t_) % Q
        length //= 2
    return f
# row[L][pos] = coefficients of state-after-L-layers[pos] as linear form in input
rows = {L: [[0]*256 for _ in range(256)] for L in range(8)}
for i in range(256):
    u = [0]*256; u[i] = 1
    for L in range(8):
        st = partial(u, L)
        for p in range(256): rows[L][p][i] = st[p]
def zeta_of(L, j):
    length = 128 >> (L-1); return M.ZETAS[(1 << (L-1)) + j//(2*length)]
def twin(st, L):
    """st = diff state after layer L. return (j, b) if twin pattern"""
    nz = [i for i, v in enumerate(st) if v]
    length = 128 >> (L-1)
    if len(nz) == 2 and nz[1]-nz[0] == length and (st[nz[0]]+st[nz[1]]) % Q == 0 and (nz[0] // length) % 2 == 0:
        x = st[nz[0]]; return nz[0], (-x)*inv(zeta_of(L, nz[0])) % Q
    return None
def states(vec):
    return {L-1: st for L, st in peel(vec)}  # key = number of layers applied
hints = []  # (poly 's0'/'s1'/'e0'/'e1', layer L, row coeffs, value)
bad = []
for r, e2 in enumerate(runs):
    t2 = T(e2)
    dt = [[(a-b) % Q for a, b in zip(t2[i], t[i])] for i in range(2)]
    if not any(dt[0]) and not any(dt[1]): continue
    cands = []
    ds = solveS(dt)
    for name, vec in [('e0', dt[0] if not any(dt[1]) else None), ('e1', dt[1] if not any(dt[0]) else None), ('s0', ds[0] if not any(ds[1]) else None), ('s1', ds[1] if not any(ds[0]) else None)]:
        if vec is None: continue
        S = states(vec)
        for L in range(1, 8):
            tw = twin(S[L], L)
            if tw: cands.append((name, L, tw))
    if len(cands) == 1:
        name, L, (j, b) = cands[0]
        length = 128 >> (L-1)
        hints.append((r, name, L, j+length, b))
    else:
        bad.append(r)
print("hints", len(hints), "unresolved runs", bad)
json.dump({"hints": hints, "bad": bad}, open('hints.json', 'w'))
