from drv import *
import itertools,base64,numpy as np,zlib as Z
a,b=load(28);a=a['preferences.json'];c=b['receiver.json'];n=9
L,R=a['left_preferences'],a['right_preferences'];S=[]
def rec(m):
    i=len(m)
    if i==n:S.append((sum(a['costs'][k][r] for k,r in enumerate(m)),m));return
    for r in range(n):
        if r in m:continue
        if all(not(L[i].index(q)<L[i].index(r) and R[q].index(i)<R[q].index(k)) and not(L[k].index(r)<L[k].index(q) and R[r].index(k)<R[r].index(i)) for k,q in enumerate(m)):rec(m+(r,))
rec(());print(len(S));co,m=min(S);A1=f'{co}|'+','.join(map(str,m))
w=lambda k:np.frombuffer(base64.b64decode(b[k]['base64']),'<i2').astype(float)
x,p=w('capture.i16'),w('pilot.i16');s=np.sign(p);runs=[len(list(g)) for _,g in itertools.groupby(s)];print(runs[:45])
base=min(runs[:-1]);ex=[i+1 for i,r in enumerate(runs) if r==base+1];print(base,ex[:5])
P=ex[0];nb=16+c['payload_bytes']*2*7;nc=nb*31;le=base+(np.arange(1,nc+1)%P==0);E=np.r_[0,np.cumsum(le)];cs=np.r_[0,np.cumsum(x)];print(E[-1],len(x))
sy=np.array([1 if z=='1' else -1 for z in c['sync']]);T=[]
for ci,code in enumerate(c['chip_candidates']):
    for st in range(c['start_interval'][0],c['start_interval'][1]+1):
        if st+E[-1]>len(x):break
        e=cs[st+E[:16*31+1]];q=(np.diff(e).reshape(16,31)@np.array(code));T.append((abs(q@sy),ci,st,np.sign(q@sy)))
T.sort(reverse=True);print(T[:10]);A2=None
for v,ci,st,po in T[:60]:
    q=np.diff(cs[st+E]).reshape(-1,31)@np.array(c['chip_candidates'][ci])*po;bits=(q>0).astype(int)
    cw=bits[16:].reshape(7,-1).T;ni=[]
    for w7 in cw:
        w7=w7.copy();syn=0
        for i in range(7):
            if w7[i]:syn^=i+1
        if syn:w7[syn-1]^=1
        ni.append(w7[2]*8+w7[4]*4+w7[5]*2+w7[6])
    by=bytes(int(ni[i]*16+ni[i+1]) for i in range(0,len(ni),2))
    if Z.crc32(by[:32])==int.from_bytes(by[32:],'big'):print(ci,st,po,by);A2=by[:32].decode();break
go(28,[A1,A2])
