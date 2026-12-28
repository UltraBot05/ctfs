from drv import *
import collections,itertools,math
a,b=load(32);a=a['observations.json'];P=a['probes'];mp=[]
for o in range(32):
    mp.append(max((sum(((x>>i^y>>o)&1)==m for x,y in P),i,m) for i in range(32) for m in (0,1)))
print(sorted({i for _,i,_ in mp})==list(range(32)),min(mp))
out=b''.join(sum(((y>>o&1)^m)<<i for o,(_,i,m) in enumerate(mp)).to_bytes(4,'little') for y in a['target']);print(out)
C={c['channel']:c['captured'] for c in b['captures.json']['records']};R=[]
for c in b['channel-calibration.json']['channels']:
    p=c['modulus'];k=collections.Counter()
    for (x,y),(u,v) in itertools.combinations(c['test_vectors'],2):
        if (x-u)%p:g=(y-v)*pow(x-u,-1,p)%p;k[g,(y-g*x)%p]+=1
    (g,h),n=k.most_common(1)[0];assert n>=45;R.append((c['channel'],p,(C[c['channel']]-h)*pow(g,-1,p)%p))
N=math.prod(p for _,p,_ in R);B=b['captures.json'];S=[]
x=sum(r*(N//p)*pow(N//p,-1,p) for _,p,r in R)%N
for bad in itertools.combinations(range(len(R)),B['faults']):
    M=N
    for i in bad:M//=R[i][1]
    v=x%M
    if v<1<<B['bit_limit'] and hashlib.sha256(v.to_bytes(19,'big')).hexdigest()==B['sha256']:S.append((v,[R[i][0] for i in range(len(R)) if v%R[i][1]!=R[i][2]]))
print(S);go(32,[out.rstrip(b'\0').decode(),f'{S[0][0]}|'+','.join(sorted(S[0][1]))])
