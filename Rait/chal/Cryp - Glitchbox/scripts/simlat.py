"""Verify the e = c - B x model on a simulated key using solve.py's own construction."""
import os, json
exec(open('hints.py').read().split("hints = []")[0])
d_ = os.urandom(32)
ek_, dk_ = M.pke_keygen(d_)
t = T(ek_); A = M.gen_matrix(ek_[768:])
rho_, sigma = M.G(d_ + bytes([2]))
s_true = [M.cbd(3, M.PRF(3, sigma, i)) for i in range(2)]
e_true = [M.cbd(3, M.PRF(3, sigma, 2+i)) for i in range(2)]
sc_ = lambda v: v - Q if v > Q//2 else v
dom = json.load(open('dom.json'))
unk = [(p, i) for p in (0, 1) for i in range(256) if len(dom[['s0','s1'][p]][i]) != 1]
s_known = [[(0 if (p, i) in set(unk) else sc_(s_true[p][i])) for i in range(256)] for p in (0, 1)]
def e_of(s):
    sh = [M.ntt([x % Q for x in v]) for v in s]
    return [M.intt(M.sub(t[i], M.add(M.mul_ntt(A[i][0], sh[0]), M.mul_ntt(A[i][1], sh[1])))) for i in range(2)]
print("intt(ntt(x))==x:", M.intt(M.ntt(s_true[0])) == s_true[0])
e_full = e_of([[sc_(v) for v in s_true[0]], [sc_(v) for v in s_true[1]]])
print("e from true s matches e_true:", e_full == e_true)
