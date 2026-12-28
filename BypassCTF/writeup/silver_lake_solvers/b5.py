from a0 import *
j=json.load(open('w5.json',encoding='utf-8'))['cases'][1]['observations'][0]['json']
J,Cr,Fe,Tr,TT,TF,ch=j['jobs'],j['crews'],j['fees'],j['initial_travel'],j['transfer_time'],j['transfer_fee'],j['travel_charge']
n=len(J);opts=[]
for c,cr in enumerate(Cr):
    o=[]
    for a in range(n):
        for b in range(n):
            if a==b or Fe[c][a] is None or Fe[c][b] is None:continue
            s1=max(J[a]['earliest'],cr['ready']+Tr[c][a]);f1=s1+J[a]['duration']
            s2=max(J[b]['earliest'],f1+TT[a][b]);f2=s2+J[b]['duration']
            if f1>J[a]['latest_finish'] or f2>J[b]['latest_finish']:continue
            rig=set()
            if J[a]['equipment']:rig|=set(range(s1,f1))
            if J[b]['equipment']:rig|=set(range(s2,f2))
            o.append((Fe[c][a]+Fe[c][b]+TF[a][b]+Tr[c][a]*ch,(a,b),rig))
    o.sort();opts.append(o)
mins=[o[0][0] for o in opts];best=[10**9,None]
def rec(c,used,rig,cost,sel):
    if cost+sum(mins[c:])>best[0]:return
    if c==len(Cr):
        if (cost,sel)<tuple(best):best[:]=[cost,sel[:]]
        return
    for w,(a,b),r in opts[c]:
        if used>>a&1 or used>>b&1 or rig&r:continue
        sel.append((a,b));rec(c+1,used|1<<a|1<<b,rig|r,cost+w,sel);sel.pop()
rec(0,0,set(),0,[])
a2='|'.join(f"{Cr[c]['id']}:{J[a]['id']}>{J[b]['id']}" for c,(a,b) in enumerate(best[1]))+f"|{best[0]}";print(a2)
for a1 in ('-150,-13,26,-38,0,5,-402|12,40,44,76,84,96','-150,-13,26,-38,1,5,-402|12,40,44,76,84,96'):
    if go(6,[a1,a2]):break
