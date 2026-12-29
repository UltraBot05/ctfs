import json,hashlib,collections
am=json.load(open('p1/2_amber.json'))['fragments'];ob=json.load(open('p1/2_obsidian.json'))['fragments'];h=json.load(open('p1/2_headers.json'))
off={}
for med in ('amber','obsidian'):
    c=collections.Counter(x['trusted']-x['raw'] for x in h['clock_calibration'] if x['medium']==med)
    off[med]=c.most_common(3)
print(off)
oa,oo=off['amber'][0][0],off['obsidian'][0][0]
A=collections.defaultdict(list);O=collections.defaultdict(list)
for x in am:A[x['raw_time']+oa].append(x['fragment'])
for x in ob:O[x['raw_time']+oo].append(x['fragment'])
good=collections.defaultdict(list)
for hd in h['headers']:
    t=hd['time']
    for a in {f for d in range(-2,3) for f in A[t+d]}:
        for b in {f for d in range(-2,3) for f in O[t+d]}:
            pl=a+b
            if hashlib.sha256(f"{hd['id']}|{hd['sequence']}|{t}|{pl}|{hd['parent']}".encode()).hexdigest()==hd['digest']:
                good[hd['digest']]=(hd,pl)
d=h['terminal'];ch=[]
while d!=h['genesis']:
    hd,pl=good[d];ch.append((hd,pl));d=hd['parent']
ch.reverse()
assert [c[0]['sequence'] for c in ch]==list(range(42))
ans=','.join(c[0]['id'] for c in ch)+'|'+hashlib.sha256(''.join(c[1] for c in ch).encode()).hexdigest()
print(ans[:80], hashlib.sha256(ans.encode()).hexdigest()==h.get('answer_sha256'), [k for k in h])
json.dump(ans,open('a2.json','w'))
