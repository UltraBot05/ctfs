from drv import *
import numpy as np,base64,io,zlib as Z
from PIL import Image
a,b=load(34);a=a['parity-card.json'];n=a['width']**2
kn={int(k):v for k,v in a['known'].items()};un=[i for i in range(n) if i not in kn];ix={c:i for i,c in enumerate(un)}
R=[]
for q in a['parities']:
    v=q['parity'];m=0
    for c in q['cells']:
        if c in kn:v^=kn[c]
        else:m^=1<<ix[c]
    R.append(m|v<<len(un))
piv={}
for r in R:
    for p,q in piv.items():
        if r>>p&1:r^=q
    if r&(1<<len(un))-1:
        p=(r&-r).bit_length()-1
        for k in piv:
            if piv[k]>>p&1:piv[k]^=r
        piv[p]=r
    else:assert not r
print('rank',len(piv),len(un));free=[i for i in range(len(un)) if i not in piv]
import itertools
for f in itertools.product((0,1),repeat=len(free)):
    fm=sum(v<<i for v,i in zip(f,free));full=dict(kn)
    for v,i in zip(f,free):full[un[i]]=v
    for p,q in piv.items():full[un[p]]=(q>>len(un)&1)^((q&fm).bit_count()&1)
    s=''.join(str(full[i]) for i in range(n))
    if Z.crc32(s.encode())==a['checksum']:A1=s;print('ok');break
C=b['mural-card.json'];N=C['size'];T={}
for k,o in b.items():
    if k.startswith('tiles/'):
        im=np.array(Image.open(io.BytesIO(base64.b64decode(o['base64'])))).astype(int)
        T[k[6:-4]]=[im[0,1:-1],im[1:-1,-1],im[-1,1:-1][::-1],im[1:-1,0][::-1]]
ids=sorted(T);M=len(ids);E=np.array([T[i] for i in ids]).reshape(M*4,-1);dark=(E<=6).all(1)
Q=E.reshape(M*4,22,3)[:,::-1].reshape(M*4,-1);D=np.array([abs(E[i]-Q).sum(1) for i in range(M*4)])<=C['threshold']
D[dark]=False;D[:,dark]=False
for i in range(M):D[4*i:4*i+4,4*i:4*i+4]=False
print('dark',dark.sum(),'deg',D.sum(1)[~dark].mean(),D.sum(1).max())
S=[];cnt=0
def cand(pos,pl):
    r,c=divmod(pos,N);o=[]
    used={t for t,_ in pl}
    # left neighbour
    if pos==0:opts=[(ids.index(C['anchor']),k) for k in range(4)]
    elif c:
        t,k=pl[pos-1];e=4*t+(1-k)%4;opts=[(f//4,(3-f%4)%4) for f in np.where(D[e])[0]]
    else:
        t,k=pl[pos-N];e=4*t+(2-k)%4;opts=[(f//4,(0-f%4)%4) for f in np.where(D[e])[0]]
    for t,k in opts:
        if t in used:continue
        sd=lambda s:4*t+(s-k)%4
        if any(dark[sd(s)]!=w for s,w in((0,r==0),(1,c==N-1),(2,r==N-1),(3,c==0))):continue
        if r and not D[4*pl[pos-N][0]+(2-pl[pos-N][1])%4,sd(0)]:continue
        o.append((int(t),int(k)))
    return o
def rec(pl):
    global cnt;cnt+=1
    if len(pl)==M:S.append(list(pl));return
    for q in cand(len(pl),pl):rec(pl+[q])
    if cnt%200000==0:print(cnt,len(pl),flush=True)
rec([]);print(len(S),cnt)
go(34,[A1,','.join(f'{ids[t]}:{k}' for t,k in S[0])])
