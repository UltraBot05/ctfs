from common import *
M64=(1<<64)-1
tk=open(R+'04-the-ticket-machine/tickets.txt').read().split()
# symbolic: a 64-bit word = list of 64 masks (bit i), each mask over 128 vars
def sym_shl(w,k): return [0]*k+w[:64-k]
def sym_shr(w,k): return w[k:]+[0]*k
def xor(a,b): return [x^y for x,y in zip(a,b)]
def step(s0,s1):
    a=s0; b=s1
    a=xor(a,sym_shl(a,23)); a=xor(a,sym_shr(a,17)); a=xor(a,b); a=xor(a,sym_shr(b,26))
    return b,a
s0=[1<<i for i in range(64)]; s1=[1<<(64+i) for i in range(64)]
# state at gen index -1 (before first step of cache fill) = vars; cache[i]=state0 after i+1 steps
states=[]
for i in range(64):
    s0,s1=step(s0,s1); states.append(s0)
rows=[]
for t,val in enumerate(tk):  # ticket t+1 -> cache index 63-t
    v=int(val,16); w=states[63-t]
    for j in range(16): rows.append((w[48+j], (v>>j)&1))
# gaussian elim
piv={}
for m,b in rows:
    for p,(pm,pb) in piv.items():
        if m>>p&1: m^=pm; b^=pb
    if m:
        p=m.bit_length()-1
        for q,(qm,qb) in list(piv.items()):
            if qm>>p&1: piv[q]=(qm^m,qb^b)
        piv[p]=(m,b)
    elif b: raise SystemExit('inconsistent')
print('rank',len(piv))
x=0
for p,(m,b) in piv.items():
    if b: x|=1<<p
def ev(w): return sum(((bin(m&x).count('1')&1)<<i) for i,m in enumerate(w))
out=[ev(states[63-t])>>48 for t in range(32)]
got=' '.join('%04x'%v for v in out); print(got)
assert got.split()[:24]==tk
print(drawer('04-the-ticket-machine',''.join('%04x'%v for v in out[24:]).encode()))
