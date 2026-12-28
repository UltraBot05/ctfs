# python -I chain.py : undo the CVM3 program -> dispatch, then stage 1
import struct,sys,collections,zlib,json,hashlib,os
sys.stdout.reconfigure(encoding='utf-8')
S=os.path.dirname(os.path.abspath(__file__)).replace('\\','/')
d=open(S+'/out/inner.bin','rb').read(); p=4; C={}
while p+8<=len(d):
    n=struct.unpack('>I',d[p+4:p+8])[0]; C[d[p:p+4]]=d[p+8:p+8+n]; p+=8+n
def key(k): return collections.Counter(r[k]^r[k+3] for r in A).most_common(1)[0][0]
A=[C[b'ASMB'][i:i+6] for i in range(0,len(C[b'ASMB']),6)]
# physical order is a,b,opcode while logical order is opcode,a,b
KO,KA,KB=(collections.Counter(r[f]^r[g] for r in A).most_common(1)[0][0] for f,g in ((0,5),(1,3),(2,4)))
OPN=(2,0,6,5,4,3,1)  # opcode number -> position in the HEAD list (only numbering with 0 mismatches over 100 traces)
def ins(b): return [(OPN[b[i+2]^KO],b[i]^KA,b[i+1]^KB) for i in range(0,len(b),3)]
def ex(s,o,a,b,inv=0):
    if o==0:s[a]^=b
    elif o==1:s[a]=s[a]+(-b if inv else b)&255
    elif o==2:k=(-b if inv else b)%8;s[a]=(s[a]<<k|s[a]>>(8-k))&255
    elif o==3:s[a],s[b]=s[b],s[a]
    elif o==4:s[a]=s[a]+(-s[b] if inv else s[b])&255
    elif o==5:s[a]=s[a]*(pow(2*b+1,-1,256) if inv else 2*b+1)&255
    elif o==6:s[a]^=s[b]
    else: raise ValueError(o)
def dispatch():
    t=C[b'TRCE'];p=0;Y=[]
    while p<len(t):
        n=t[p];s=list(t[p+1:p+81])
        for q in ins(t[p+81:p+81+3*n]): ex(s,*q)
        Y.append((s,t[p+81+3*n:p+161+3*n])); p+=161+3*n
    perm=[max((collections.Counter(y[i]^e[o] for y,e in Y).most_common(1)[0][::-1],i) for i in range(80)) for o in range(80)]
    assert sorted(i for _,i in perm)==list(range(80)); print('min votes',min(q[0][0] for q in perm),'of',len(Y))
    s=[0]*80
    for o,((_,m),i) in enumerate(perm): s[i]=C[b'TERM'][o]^m
    P=ins(C[b'PROG']); print('self-ref',[(o,sum(1 for q in P if q[0]==o and q[1]==q[2])) for o in (3,4,6)])
    for q in reversed(P): ex(s,*q,inv=1)
    s=bytes(s); print(s); n=s[2]; assert s[:2]==b'CV' and zlib.crc32(s[3:3+n])==int.from_bytes(s[3+n:7+n],'big'); return s[3:3+n]
AR=C[b'ARCV'];p=0;cts=[]
while p<len(AR): n=int.from_bytes(AR[p:p+4],'big'); cts.append(AR[p+4:p+4+n]); p+=4+n
CFG=json.loads(C[b'ARCI']); assert len(cts)==CFG['count']
def dec(i,prev):
    ct=cts[i-1]; k=hashlib.shake_256(CFG['domain'].encode()+struct.pack('>I',i)+prev).digest(len(ct))
    return zlib.decompress(bytes(a^b for a,b in zip(ct,k)))
if __name__=='__main__':
    disp=dispatch(); b=dec(1,disp); open(S+'/out/s1.bin','wb').write(b); print(disp,[len(c) for c in cts],len(b)); print(b[:1500])
