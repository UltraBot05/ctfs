"""Decode double-hit runs: per poly single twins, or a twin + a single fault in the same poly."""
import json
exec(open('hints.py').read().split("hints = []")[0])
bad = json.load(open('hints.json'))['bad']
def single(vec):
    S = states(vec)
    for L in range(1, 8):
        tw = twin(S[L], L)
        if tw: return L, tw
def contrib(L, j, b):
    """output diff of fault (L,j) with input value b"""
    length = 128 >> (L-1); t_ = zeta_of(L, j)*b % Q
    st = [0]*256; st[j] = (-t_) % Q; st[j+length] = t_
    k = (1 << L); length //= 2
    while length >= 2:
        for start in range(0, 256, 2*length):
            z = M.ZETAS[k]; k += 1
            for jj in range(start, start+length):
                tt = z*st[jj+length] % Q; st[jj+length] = (st[jj]-tt) % Q; st[jj] = (st[jj]+tt) % Q
        length //= 2
    return st
new = []
for r in bad:
    t2 = T(runs[r])
    dt = [[(a-b) % Q for a, b in zip(t2[i], t[i])] for i in range(2)]
    ds = solveS(dt)
    found = []
    # case 1: one fault in each of s0, s1
    a, b_ = single(ds[0]) if any(ds[0]) else None, single(ds[1]) if any(ds[1]) else None
    if a and b_: found = [('s0',) + a, ('s1',) + b_]
    else:
        # case 2: two faults in same vec: find a twin at some layer, subtract, rest single
        for name, vec in [('s0', ds[0]), ('s1', ds[1]), ('e0', dt[0]), ('e1', dt[1])]:
            if not any(vec) or found: continue
            S = states(vec)
            for L in range(1, 8):
                length = 128 >> (L-1); st = S[L]
                for j in range(256):
                    if (j // length) % 2 or not st[j] or (st[j] + st[j+length]) % Q: continue
                    bb = (-st[j])*inv(zeta_of(L, j)) % Q
                    rest = [(x - y) % Q for x, y in zip(vec, contrib(L, j, bb))]
                    other = [n2 for n2, v2 in [('s0', ds[0]), ('s1', ds[1]), ('e0', dt[0]), ('e1', dt[1])] if n2 != name and any(v2)]
                    if any(rest):
                        sg = single(rest)
                        if sg and (name[0] == 's' and not any(ds[1 - int(name[1])]) or name[0] == 'e' and not any(dt[1 - int(name[1])])):
                            found = [(name, L, (j, bb)), (name,) + sg]; break
                if found: break
    if not found:  # case 3: one s_j fault + one e_i fault: row i' (other) only sees s_j
        for jj in range(2):
            for ii in range(2):
                io = 1 - ii; dsj = [0]*256; dei = [0]*256
                for sl in range(128):
                    g = M.GAMMAS[sl]
                    mul = lambda a, b: ((a[0]*b[0]+a[1]*b[1]*g) % Q, (a[0]*b[1]+a[1]*b[0]) % Q)
                    a0, a1 = A[io][jj][2*sl], A[io][jj][2*sl+1]
                    nrm = (a0*a0 - a1*a1*g) % Q; ai = (a0*inv(nrm) % Q, (-a1)*inv(nrm) % Q)
                    x = mul(ai, (dt[io][2*sl], dt[io][2*sl+1])); dsj[2*sl], dsj[2*sl+1] = x
                    y = mul((A[ii][jj][2*sl], A[ii][jj][2*sl+1]), x)
                    dei[2*sl], dei[2*sl+1] = (dt[ii][2*sl]-y[0]) % Q, (dt[ii][2*sl+1]-y[1]) % Q
                a1_ = single(dsj) if any(dsj) else None; b1_ = single(dei) if any(dei) else None
                if a1_ and b1_: found = [('s%d' % jj,) + a1_, ('e%d' % ii,) + b1_]
    print(r, found if found else "unresolved")
    for name, L, (j, bb) in found:
        new.append((r, name, L, j + (128 >> (L-1)), bb))
json.dump(new, open('hints2.json', 'w'))
print("new hints", len(new))
