"""Check hint extraction on a simulated t:=0 fault where the true values are known."""
import os, random
exec(open('hints.py').read().split("hints = []")[0])
def ntt_fault(f, FL, Fj):
    f = list(f); k = 1; length = 128; L = 1
    while length >= 2:
        for start in range(0, 256, 2*length):
            zeta = M.ZETAS[k]; k += 1
            for j in range(start, start+length):
                t_ = 0 if (L == FL and j == Fj) else zeta*f[j+length] % Q
                f[j+length] = (f[j]-t_) % Q; f[j] = (f[j]+t_) % Q
        length //= 2; L += 1
    return f
d_ = os.urandom(32)
rho_, sigma = M.G(d_ + bytes([2]))
A = M.gen_matrix(rho_)                   # rebind global A used by solveS
s = [M.cbd(3, M.PRF(3, sigma, i)) for i in range(2)]
ok = bad = 0
for trial in range(60):
    p = random.randrange(2); L = random.randint(1, 7); length = 128 >> (L-1)
    j = random.choice([j for j in range(256) if (j // length) % 2 == 0])
    sh = [M.ntt(x) for x in s]; sg = list(sh); sg[p] = ntt_fault(s[p], L, j)
    dt = [M.sub(M.add(M.mul_ntt(A[i][0], sg[0]), M.mul_ntt(A[i][1], sg[1])),
                M.add(M.mul_ntt(A[i][0], sh[0]), M.mul_ntt(A[i][1], sh[1]))) for i in range(2)]
    ds = solveS(dt); St = states(ds[p]); tw = twin(St[L], L)
    true_b = partial(s[p], L-1)[j+length]
    if tw and tw[0] == j and tw[1] == true_b: ok += 1
    else: bad += 1; print("MISMATCH", p, L, j, tw, true_b) if bad < 5 else None
print("ok", ok, "bad", bad)
