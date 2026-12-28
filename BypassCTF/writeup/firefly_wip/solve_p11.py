import struct, json, hashlib
from collections import Counter
raw=open('rec6.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
fa=recs[0]['observations'][0]['json']
probes=fa['probes']; target=fa['target']; TSHA=fa['answer_sha256']
P=251
def inv(a): return pow(a,P-2,P)
best=None
for a in range(0,P):
    for period in range(5,11):
        # k[j] from i>=1
        buckets=[[] for _ in range(period)]
        for m,c in probes:
            for i in range(1,len(c)):
                buckets[i%period].append((c[i]-a*c[i-1]-m[i])%P)
        if any(len(bk)==0 for bk in buckets): continue
        k=[Counter(bk).most_common(1)[0][0] for bk in buckets]
        viol=sum(1 for j in range(period) for v in buckets[j] if v!=k[j])
        # IV from i=0
        if a==0: continue
        ia=inv(a); ivs=[]
        for m,c in probes:
            ivs.append(((c[0]-m[0]-k[0%period])*ia)%P)
        IV=Counter(ivs).most_common(1)[0][0]
        viol+=sum(1 for v in ivs if v!=IV)
        if best is None or viol<best[0]:
            best=(viol,a,period,k,IV)
        if best[0]==0: pass
viol,a,period,k,IV=best
print('best viol',viol,'a',a,'period',period,'IV',IV,'k',k)
# decrypt target
m=[]; prev=IV
for i,c in enumerate(target):
    mi=(c-a*prev-k[i%period])%P; m.append(mi); prev=c
bs=bytes(m)
print('sha',hashlib.sha256(bs).hexdigest(),'match',hashlib.sha256(bs).hexdigest()==TSHA)
print('MESSAGE',repr(bs))
try:
    s=bs.decode('ascii'); open('ans11.txt','w').write(s); print('ANSWER',s)
except Exception as e: print('nonascii',e)
