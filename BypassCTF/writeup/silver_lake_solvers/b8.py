from a0 import *
from itertools import combinations
d=json.load(open('w8.json',encoding='utf-8'))['cases'];s=d[0]['observations'][0]['json']
M={(a,o):(i,n) for a,i,o,n in s['probes']};st=0;r=''
for o in s['target']:i,st=M[st,o];r+=str(i)
print(hashlib.sha256(r.encode()).hexdigest()==s['answer_sha256'])
p=d[1]['observations'][0]['json'];best=None
for c in combinations(range(1,22),10):
    L={0,*c}
    if any(len(L&set(q['vertices']))!=q['left_count'] for q in p['quotas']):continue
    z=(sum(w for a,b,w in p['edges'] if (a in L)!=(b in L)),sorted(L))
    if best is None or z<best:best=z
a2=f"{best[0]}|{','.join(map(str,best[1]))}";print(a2)
go(9,[r,a2])
