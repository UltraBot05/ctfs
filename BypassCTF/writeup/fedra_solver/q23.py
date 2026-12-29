import json,hashlib,glob,os,sys
import numpy as np
j=json.load(open('p12/1_observations.json'));X=dict(j['lane_calibration']);p=257
S={}
for s,l,v in j['packets']: S.setdefault(s,{})[l]=v
def solve(pts):
    n=6;M=[[pow(x,k,p) for k in range(n)]+[v] for x,v in pts[:n]]
    for c in range(n):
        r=next(r for r in range(c,n) if M[r][c]);M[c],M[r]=M[r],M[c];iv=pow(M[c][c],-1,p);M[c]=[a*iv%p for a in M[c]]
        for r in range(n):
            if r!=c and M[r][c]: f=M[r][c];M[r]=[(a-f*b)%p for a,b in zip(M[r],M[c])]
    co=[M[i][n] for i in range(n)]
    assert all(sum(c*pow(x,k,p) for k,c in enumerate(co))%p==v for x,v in pts)
    return co
out=bytes(c for s in sorted(S) for c in solve([(X[l],v) for l,v in sorted(S[s].items())])).rstrip(b'\0')
a=out.decode();print(a,hashlib.sha256(a.encode()).hexdigest()==j['answer_sha256']);json.dump(a,open('a23.json','w'))
card=json.load(open('p12/2_mural-card.json'));T={}
for f in glob.glob('p12/2_*.ppm'):
    d=open(f,'rb').read();hdr=d.split(b'\n',3);assert hdr[1]==b'24 24'
    T[os.path.basename(f)[2:-4]]=np.frombuffer(hdr[3],np.uint8).reshape(24,24,3).astype(int)
def edges(t): return [t[0,1:-1],t[1:-1,-1],t[-1,-1:0:-1][1:] if False else t[-1,1:-1][::-1],t[1:-1,0][::-1]]
ids=sorted(T);O=[(i,k,edges(np.rot90(T[i],-k))) for i in ids for k in range(4)]
th=card['threshold'];E=np.array([o[2] for o in O]);dark=(E<=6).all(axis=(2,3))
def compat(a,b):
    D=np.abs(E[:,a][:,None]-E[:,b][None,:,::-1]).sum(axis=(2,3))
    C=(D<=th)&~dark[:,a][:,None]&~dark[:,b][None,:]
    return [sum(1<<int(y) for y in np.nonzero(C[x])[0]) for x in range(len(O))]
R=compat(1,3);Dn=compat(2,0);n=7;N=len(O)
def inv(M): return [sum(1<<x for x in range(N) if M[x]>>y&1) for y in range(N)]
L=inv(R);U=inv(Dn)
tile={i:0 for i in range(len(ids))}
for x in range(N): tile[x//4]|=1<<x
dom=[]
for r in range(n):
    for c in range(n):
        want=(r==0,c==n-1,r==n-1,c==0)
        m=sum(1<<x for x in range(N) if all(bool(dark[x,s])==want[s] for s in range(4)))
        if r==0 and c==0: m&=tile[ids.index(card['anchor'])]
        dom.append(m)
def bits(m):
    while m: b=m&-m;yield b.bit_length()-1;m^=b
def prop(dom,q):
    while q:
        i=q.pop();r,c=divmod(i,n);d=dom[i]
        if not d: return False
        for cond,k,M in ((c<n-1,i+1,R),(c>0,i-1,L),(r<n-1,i+n,Dn),(r>0,i-n,U)):
            if cond:
                m=0
                for x in bits(d): m|=M[x]
                if dom[k]&m!=dom[k]:
                    dom[k]&=m;q.append(k)
                    if not dom[k]: return False
        if bin(d).count('1')==1 or all(x//4==d.bit_length()//4-0 and False for x in ()):
            pass
        t={x//4 for x in bits(d)}
        if len(t)==1:
            t=t.pop()
            for k in range(n*n):
                if k!=i and dom[k]&tile[t]:
                    dom[k]&=~tile[t];q.append(k)
                    if not dom[k]: return False
    return True
sols=[]
def go(dom):
    if len(sols)>1: return
    open_=[(bin(d).count('1'),i) for i,d in enumerate(dom) if d&(d-1)]
    if not open_: sols.append([d.bit_length()-1 for d in dom]);return
    _,i=min(open_)
    for x in bits(dom[i]):
        nd=dom[:];nd[i]=1<<x
        if prop(nd,[i]): go(nd)
assert prop(dom,list(range(n*n)))
go(dom);print('solutions',len(sols))
a=','.join(f'{O[x][0]}:{O[x][1]}' for x in sols[0]);json.dump(a,open('a24.json','w'))
