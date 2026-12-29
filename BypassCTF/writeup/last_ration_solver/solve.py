"""The Last Ration: matches the shared tickets, runs the lattice attack, checks the HMAC seal and prints the flag.
Needs fpylll (Linux or WSL). Usage: python3 solve.py quarantine_receipts.json"""
import json,sys,hashlib,hmac,itertools,time,random
from fpylll import IntegerMatrix,LLL
D=json.load(open(sys.argv[1]))
ds=D["dispatchers"];P=2147483647
A=ds[0]["tickets"]
def match(B):
    Bs=set(B);rnd=random.Random(1)
    while True:
        a1,a2,a3=rnd.sample(A,3)
        rest=[x for x in A if x not in (a1,a2,a3)]
        lam=[(x-a1)*(a2-a3)*pow((x-a3)*(a2-a1)%P,-1,P)%P for x in rest]
        for b1,b2,b3 in itertools.permutations(B,3):
            u,v=b2-b3,b2-b1;hit=0
            for i,l in enumerate(lam):
                den=(u-l*v)%P
                if den and (b1*u-l*b3*v)*pow(den,-1,P)%P in Bs: hit+=1
                if i>=15 and hit<5: break
            else:
                if hit>=55:
                    m={b1:a1,b2:a2,b3:a3}
                    for x,l in zip(rest,lam):
                        y=(b1*u-l*b3*v)*pow((u-l*v)%P,-1,P)%P
                        if y in Bs:m[y]=x
                    return m
idx=[{t:i for i,t in enumerate(A)}]
n=len(A);maps=[{t:t for t in A}]
for d in (1,2):
    m=match(ds[d]["tickets"]);print("dispatcher",d,"matches",len(m),flush=True);maps.append(m)
    loc={}
    for t in ds[d]["tickets"]:
        if t in m: loc[t]=idx[0][m[t]]
        else: loc[t]=n;n+=1
    idx.append(loc)
shared=sorted(set(maps[1].values())&set(maps[2].values()))
print("words",n,"shared",len(shared),flush=True)
assert n==88 and len(shared)==64
N=2*n
eqs=[]
for d,x in enumerate(ds):
    q=x["field"];es=[]
    for cut,salt,co,rd in x["receipts"]:
        v=[0]*N;c=salt-(rd<<cut)-(1<<(cut-1))
        for t,a in zip(x["tickets"],co):
            i=idx[d][t]
            fp,fr,k=[(1,256,0),(256,1,0),(1,-256,65280)][d]
            v[2*i]=a*fp%q;v[2*i+1]=a*fr%q;c+=a*k
        T=(c+128*sum(v))%q
        es.append((q,cut,v,T))
    eqs.append(es)
eqs=[e for t in zip(*eqs) for e in t]
W,K=1<<12,1<<19
M=[[0]*(N+1) for _ in range(N+1)]
for i in range(N):M[i][i]=W
M[N][N]=K
used=[];t0=time.time()
def check(row):
    s=row[N]//K
    if abs(s)!=1:return None
    b=[s*row[i]//W+128 for i in range(N)]
    if not all(0<=z<256 for z in b):return None
    for q,cut,v,T in eqs:
        e=(sum(a*(z-128) for a,z in zip(v,b))+T)%q
        e=min(e,q-e)
        if e>1<<(cut-1):return None
    return b
for k,(q,cut,v,T) in enumerate(eqs):
    sc=1<<(20-cut)
    for row in M:
        val=(sum(v[i]*(row[i]//W) for i in range(N) if row[i])+T*(row[N]//K))%q
        if val>q//2:val-=q
        # previous error columns are untouched
        row.append(val*sc)
    M.append([0]*(len(M[0])-1)+[q*sc])
    B=IntegerMatrix.from_matrix(M)
    LLL.reduction(B)
    M=[[B[i,j] for j in range(B.ncols)] for i in range(B.nrows)]
    M=[r for r in M if any(r)]
    print("eq",k+1,"dim",len(M),"t",int(time.time()-t0),flush=True)
    if k>=30:
        for row in M:
            b=check(row)
            if b:break
        else:continue
        break
else:sys.exit("no solution")
words={i:bytes(b[2*i:2*i+2]) for i in range(n)}
key=hashlib.sha256(b"SALT-LAKE/QUARANTINE\0"+b"".join(words[idx[0][a]] for a in sorted(A[i] for i in range(72) if A[i] in shared))).digest()
tr=D["transmission"];ct=bytes.fromhex(tr["dispatch"]);nonce=bytes.fromhex(tr["nonce"])
print("seal ok",hmac.digest(key,b"receipt\0"+ct+nonce,"sha256").hex()==tr["seal"])
print("key",key.hex())
print("FLAG",bytes(a^b for a,b in zip(ct,hashlib.shake_256(b"dispatch\0"+key+nonce).digest(len(ct)))))
