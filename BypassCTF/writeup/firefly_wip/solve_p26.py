import struct, json, zlib
raw=open('rec13.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
si=recs[1]['observations'][0]['json']
AL=si['alphabet']; OL=si['original_length']; records=si['records']
def edleq2(a,b):  # edit distance <=2 ? banded
    la,lb=len(a),len(b)
    if abs(la-lb)>2: return False
    INF=9
    prev=list(range(lb+1))
    for i in range(1,la+1):
        cur=[i]+[INF]*lb
        lo=max(1,i-2); hi=min(lb,i+2)
        for j in range(1,lb+1):
            if j<lo or j>hi: cur[j]=INF; continue
            c=0 if a[i-1]==b[j-1] else 1
            cur[j]=min(prev[j]+1,cur[j-1]+1,prev[j-1]+c)
        if min(cur[lo:hi+1])>2: return False
        prev=cur
    return prev[lb]<=2
def ball(c):  # length OL candidates within edit dist 2 of c
    out=set(); L=len(c)
    if L==OL-1:  # insertions
        for pos in range(L+1):
            for ch in AL:
                s=c[:pos]+ch+c[pos:]; out.add(s)
    elif L==OL+1:  # deletions
        for pos in range(L):
            out.add(c[:pos]+c[pos+1:])
    elif L==OL:
        out.add(c)
    base=list(out);
    for s in base:  # one substitution
        for p in range(OL):
            for ch in AL:
                if ch!=s[p]: out.add(s[:p]+ch+s[p+1:])
    return out
res={}
for r in records:
    copies=r['copies']; CRC=r['crc32']
    # pick copy to seed; original in its ball. use first.
    sol=None
    for seed in copies:
        for cand in ball(seed):
            if len(cand)!=OL: continue
            if (zlib.crc32(cand.encode())&0xffffffff)!=CRC: continue
            if all(c in AL for c in cand) and all(edleq2(cand,cp) for cp in copies):
                sol=cand; break
        if sol: break
    assert sol,('no orig',r['index'])
    res[r['index']]=sol
msg=''.join(res[i] for i in sorted(res))
open('ans26.txt','w').write(msg); print('ANSWER',msg,'len',len(msg))
