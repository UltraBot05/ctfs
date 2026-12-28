from a0 import *
from itertools import permutations
d=json.load(open('w17.json',encoding='utf-8'))['cases'];cal=d[0]['observations'][0]['json'];pg=d[0]['observations'][1]['json']
Tr=cal['compound_traces'];ops=sorted({i[0] for t in Tr for i in t['instructions']}|{i[0] for i in pg['instructions']});print(ops)
rol=lambda x,k:((x<<(k%8))|(x>>(8-k%8)))&255
def step(r,name,a,b,inv=False):
    if name=='XOR':r[a]^=b
    elif name=='ADD':r[a]=(r[a]+(-b if inv else b))%256
    elif name=='ROL':r[a]=rol(r[a],(-b)%8 if inv else b)
    elif name=='SWAP':r[a],r[b]=r[b],r[a]
    elif name=='MIX':r[a]=(r[a]+(-r[b] if inv else r[b]))%256
    elif name=='MUL':m=b|1;r[a]=r[a]*(pow(m,-1,256) if inv else m)%256
    elif name=='XORMIX':r[a]^=r[b]
names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX'];good=[]
TT=[(list(bytes.fromhex(t['before'])),t['instructions'],list(bytes.fromhex(t['exported_after']))) for t in Tr]
for p in permutations(names):
    m=dict(zip(ops,p));cand=[set(range(20)) for _ in range(20)];ok=True
    for b,ins,ex in TT:
        r=b[:]
        for o,a,c in ins:step(r,m[o],a,c)
        for k in range(20):
            cand[k]&={i for i in range(20) if r[i]==ex[k]}
            if not cand[k]:ok=False;break
        if not ok:break
    if ok:good.append((m,cand))
print(len(good));m,cand=good[0];print([len(c) for c in cand])
perm=[next(iter(c)) for c in cand];assert len(set(perm))==20
ex=list(bytes.fromhex(pg['exported_terminal']));r=[0]*20
for k,i in enumerate(perm):r[i]=ex[k]
for o,a,c in reversed(pg['instructions']):step(r,m[o],a,c,True)
a1=bytes(r).hex()+'|'+','.join(map(str,perm))+'|'+','.join(f"{o}:{m[o]}" for o in ops)
s=d[1]['observations'][0]['json'];x=[int(v) for v in s['terminal']]
for i,j,c in reversed(s['operations']):assert i!=j;x[i]-=c*x[j]**2
a2=','.join(map(str,x));print(hashlib.sha256(a2.encode()).hexdigest()==s['answer_sha256'])
print(a1);go(18,[a1,a2])
