import sqlite3,collections,zlib,hashlib,itertools,binascii,json
c=sqlite3.connect('file:v1.sqlite?mode=ro',uri=True)
def bmul(a,b):
    r=0
    for _ in range(8):
        if b&1:r^=a
        b>>=1;hi=a&0x80;a=(a<<1)&0xff
        if hi:a^=0x1b
    return r
exp=[0]*512;log=[0]*256;a=1
for i in range(255):
    exp[i]=a;log[a]=i;a=bmul(a,3)
for i in range(255,512):exp[i]=exp[i-255]
def gm(x,y):return 0 if x==0 or y==0 else exp[log[x]+log[y]]
def gi(x):return exp[255-log[x]]
def gpow(x,j):
    r=1
    for _ in range(j):r=gm(r,x)
    return r
vol={k:v for k,v in c.execute('select key,value from volume')}
rec=json.loads(vol['record']);CB=rec['compressed_bytes'];INNER=rec['inner_sha256']
probe=collections.defaultdict(list)
for st,p,v in c.execute('select station,power,value from field_probe'):probe[st].append((p,v))
station_x={}
for st,rows in probe.items():
    best=None;bn=-1
    for cand in range(1,256):
        n=sum(1 for p,v in rows if gpow(cand,p)==v)
        if n>bn:bn=n;best=cand
    station_x[st]=best
print('station_x',[station_x[s] for s in range(12)])
print('field false', sum(len(probe[s]) for s in probe)-sum(sum(1 for p,v in probe[s] if gpow(station_x[s],p)==v) for s in probe))
a_=52780;b_=49756;M=65521;ainv=pow(a_,M-2,M)
perm=[1,2,3,0,7,5,6,4];mask=[208,167,12,40,155,51,157,84]
sh={t:d for t,d in c.execute('select tag,digest from stripe_hash')}
def decode(tag,s,body):
    e=bytearray(128)
    for w in range(16):
        base=w*8
        for i in range(8):
            e[base+perm[i]]=body[base+i]^mask[i]^((tag*17+s*11+base+i)&255)
    return e
bytag=collections.defaultdict(lambda:collections.defaultdict(set))
for tag,st,cp,body,ck in c.execute('select tag,station,copy,body,checksum from sectors'):
    if (binascii.crc32(body)&0xffffffff)==(ck&0xffffffff):
        bytag[tag][st].add(bytes(decode(tag,st,body)))
def invvand(xs):
    n=len(xs);V=[[gpow(xs[r],ci) for ci in range(n)] for r in range(n)];I=[[1 if i==j else 0 for j in range(n)] for i in range(n)]
    for col in range(n):
        piv=next(r for r in range(col,n) if V[r][col]);V[col],V[piv]=V[piv],V[col];I[col],I[piv]=I[piv],I[col]
        iv=gi(V[col][col]);V[col]=[gm(iv,z) for z in V[col]];I[col]=[gm(iv,z) for z in I[col]]
        for r in range(n):
            if r!=col and V[r][col]:
                f=V[r][col];V[r]=[V[r][k]^gm(f,V[col][k]) for k in range(n)];I[r]=[I[r][k]^gm(f,I[col][k]) for k in range(n)]
    return I
def rebuild(tag):
    opts=bytag[tag];sts=sorted(opts)
    for sub in itertools.combinations(sts,8):
        choices=[list(opts[s]) for s in sub]
        for combo in itertools.product(*choices):
            Vinv=invvand([station_x[s] for s in sub])
            lanes=[bytearray(128) for _ in range(8)]
            for k in range(128):
                y=[combo[r][k] for r in range(8)]
                for j in range(8):
                    acc=0;row=Vinv[j]
                    for r in range(8):
                        if row[r] and y[r]:acc^=gm(row[r],y[r])
                    lanes[j][k]=acc
            blob=b''.join(bytes(l) for l in lanes)
            if hashlib.sha256(blob).digest()==sh[tag]:return blob
    return None
stripes={};miss=[]
for tag in bytag:
    r=rebuild(tag)
    if r is None:miss.append(tag)
    else:stripes[tag]=r
print('rebuilt',len(stripes),'/',len(bytag),'miss',miss[:5])
order=sorted(stripes,key=lambda t:((t-b_)*ainv)%M)
blob=b''.join(stripes[t] for t in order)[:CB]
out=zlib.decompress(blob)
print('inflated',len(out),'sha ok',hashlib.sha256(out).hexdigest()==INNER, out[:16])
open('v2.sqlite','wb').write(out)
