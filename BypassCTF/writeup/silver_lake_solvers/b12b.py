exec(open('b12.py').read().split("for gm in")[0])
from itertools import product
def chk2(c,p,gm,bm):
    x,y=p[c['a']],p[c['b']];k=c['kind'];v=c['value']
    if k=='distance':return abs(x-y)==v
    if k=='before':return (x<y) if bm else int(x<y)==v
    if k=='parity':return abs(x-y)%2==v
    return abs(x-y)==v if gm=='eq' else abs(x-y)>=v
for gm,bm in product(('eq','ge'),(0,1)):
    sols=[]
    def rec(i,p,used):
        if any(c['a'] in p and c['b'] in p and not chk2(c,p,gm,bm) for c in C):return
        if i==len(N):sols.append(dict(p));return
        for sl in range(10):
            if sl not in used:p[N[i]]=sl;rec(i+1,p,used|{sl});del p[N[i]]
    rec(0,{},set());print(gm,bm,len(sols))
    for so in sols[:3]:
        a2=','.join(sorted(N,key=so.get));print(a2)
        if go(13,[a1,a2]):raise SystemExit
