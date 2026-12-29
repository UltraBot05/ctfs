exec(open('r.py').read())
import random
n,R,J=cur()
a,b=J; T=a['trials']; random.seed(1)
X=np.array([t+[1] for t,_ in T],float); y=np.array([v for _,v in T],float)
while True:
    s=random.sample(range(len(T)),10)
    try: w=np.rint(np.linalg.solve(X[s],y[s]))
    except np.linalg.LinAlgError: continue
    if (np.abs(X@w-y)<.5).sum()>=len(T)-9: break
w=[int(v) for v in w]; assert w[0]==1; c,bias=w[:9],w[9]; b=R[0]['observations'][1]['json']; S=b['samples']
for rot in range(len(S)):
    h=b['history_oldest_first'][:]; 
    for v in S[rot:]+S[:rot]:
        x=v-bias-sum(c[i]*h[-i] for i in range(1,9))
        if not 0<=x<128: break
        h.append(x)
    else:
        m=bytes(h[8:])
        if zlib.crc32(m)==b['message_crc32']: a1=m.decode()+'|'+','.join(map(str,w)); break
t=R[1]['observations'][0]['json']
miss=sorted(k for k,v in t['partial_lengths'].items() if v is None)
bits=[int(x) for x in t['transmitted_bits']]; N=len(bits); L=t['lanes']
idx=[i for l in range(L) for i in range(l,N,L)]
def bursts(w): return [(s,l) for l in t['burst_lengths'] for s in range(w[0],w[1]-l+1)]
codes=[]
for perm in itertools.permutations(t['erased_length_multiset']):
    ln=dict(t['partial_lengths']); ln.update(zip(miss,perm))
    if sum(2**-v for v in ln.values())>1: continue
    code=0;prev=0;D={}
    for l,ch in sorted((v,k) for k,v in ln.items()):
        code<<=l-prev;prev=l;D[(l,code)]=ch;code+=1
    codes.append((perm,D))
sols=[]
for b1 in bursts(t['burst_windows'][0]):
    for b2 in bursts(t['burst_windows'][1]):
        f=bits[:]
        for s,l in (b1,b2):
            for i in range(s,s+l): f[i]^=1
        o=[0]*N
        for p,i in enumerate(idx): o[i]=f[p]
        for perm,D in codes:
            out='';v=l=0;bad=False
            for bit in o:
                v=v<<1|bit;l+=1
                ch=D.get((l,v))
                if ch: out+=ch;v=l=0
                elif l>8: bad=True;break
            if not bad and l==0 and len(out)==t['plaintext_length'] and zlib.crc32(out.encode())==t['crc32']:
                sols.append(f"{out}|{b1[0]}:{b1[1]},{b2[0]}:{b2[1]}|"+','.join(f'{k}:{v}' for k,v in zip(miss,perm)))
print(len(sols)); save(a1,sols[0])
