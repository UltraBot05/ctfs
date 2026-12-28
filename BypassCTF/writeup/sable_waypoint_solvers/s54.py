from drv import *
import zlib as Z
c,b0=load(54);b=c["observations.json"]
R={y:(p,m^17) for y,p,m in b['rows']};al=b['alphabet'];A2=None
for par in (1,0):
    f=[]
    for y in sorted(R):
        p,m=R[y];q=[z^m for z in p];f+=q[::-1] if y%2==par else q
    s=''.join(al[f[i]%32] for i in b['indices']);print(s)
    if hashlib.sha256(s.encode()).hexdigest()==b['answer_sha256']:A2=s
b=b0["inscriptions.json"]
def ed(x,y):
    p=list(range(len(y)+1))
    for i,c in enumerate(x,1):
        q=[i]
        for j,d in enumerate(y,1):q.append(min(p[j]+1,q[-1]+1,p[j-1]+(c!=d)))
        p=q
    return p[-1]
al=b['alphabet'];n=b['original_length'];out=[]
for r in sorted(b['records'],key=lambda r:r['index']):
    C=set()
    for c in sorted(r['copies'],key=len,reverse=True):
        base={c[:i]+c[i+1:] for i in range(len(c))} if len(c)>n else {c[:i]+z+c[i:] for i in range(len(c)+1) for z in al}
        for q in base:
            for i in range(n):
                for z in al:
                    w=q[:i]+z+q[i+1:]
                    if Z.crc32(w.encode())==r['crc32'] and all(ed(w,x)<=2 for x in r['copies']):C.add(w)
        if C:break
    print(r['index'],C);out+=[*C][:1]
print("exact lens",len(out));go(54,[A2,"".join(out)])
