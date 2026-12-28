from drv import *
a,b=load(30);a=a['observations.json'];b=b['foundry.json'];A1=None
for sw in (0,1):
    sp=lambda v:(v&15,v>>4) if sw else (v>>4,v&15)
    F,G,ok={},{},True
    for x,y in a['probes']:
        l,r=sp(x);m,s=sp(y);ok&=F.setdefault(r,l^m)==l^m and G.setdefault(m,r^s)==r^s
    print(sw,ok,len(F),len(G))
    if ok:
        o=[]
        for y in a['target']:
            m,s=sp(y);r=s^G[m];l=m^F[r];o.append(l|r<<4 if sw else l<<4|r)
        A1=bytes(o).decode()
W,H=b['width'],b['height'];free={(x,y) for x in range(W) for y in range(H)}-set(map(tuple,b['holes']));O={}
for k,c in b['pieces'].items():
    P=set();an=tuple(b['anchors'][k])
    for t in range(8):
        q=[((-x if t&1 else x),(-y if t&2 else y)) for x,y in c]
        if t&4:q=[(y,x) for x,y in q]
        for u in q:
            z=frozenset((x+an[0]-u[0],y+an[1]-u[1]) for x,y in q)
            if z<=free:P.add(z)
    O[k]=P
S=[]
def rec(f,O,s):
    if not O:
        if not f:S.append(s)
        return
    k=min(O,key=lambda k:len(O[k]))
    for z in O[k]:
        rec(f-z,{j:[w for w in v if not w&z] for j,v in O.items() if j!=k},{**s,k:z})
rec(free,O,{});print(len(S))
go(30,[A1,'|'.join(f'{k}:'+','.join(f'{x}.{y}' for x,y in sorted(S[0][k],key=lambda c:(c[1],c[0]))) for k in sorted(S[0]))])
