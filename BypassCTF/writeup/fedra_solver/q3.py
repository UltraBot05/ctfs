import json
j=json.load(open('p2/1_schedule.json'));J=j['jobs'];C=j['crews'];n=len(J)
opts=[]
for c,cr in enumerate(C):
    L=[]
    for a in range(n):
        for b in range(n):
            if a==b or j['fees'][c][a] is None or j['fees'][c][b] is None: continue
            s=max(J[a]['earliest'],cr['ready']+j['initial_travel'][c][a]);f=s+J[a]['duration']
            s2=max(J[b]['earliest'],f+j['transfer_time'][a][b]);f2=s2+J[b]['duration']
            if f>J[a]['latest_finish'] or f2>J[b]['latest_finish']: continue
            rig=0
            for k,x,y in ((a,s,f),(b,s2,f2)):
                if J[k]['equipment']: rig|=((1<<(y-x))-1)<<x
            cost=j['fees'][c][a]+j['fees'][c][b]+j['transfer_fee'][a][b]+j['initial_travel'][c][a]*j['travel_charge']
            L.append((cost,(a,b),(1<<a)|(1<<b),rig))
    opts.append(sorted(L))
mins=[o[0][0] for o in opts];suf=[sum(mins[c:]) for c in range(8)]
best=[10**9,None]
def go(c,used,rig,cost,pairs):
    if c==7:
        if (cost,pairs)<(best[0],best[1] or [(99,99)]): best[:]=[cost,pairs]
        return
    for k,p,m,r in opts[c]:
        if cost+k+suf[c+1]>best[0]: break
        if m&used or r&rig: continue
        go(c+1,used|m,rig|r,cost+k,pairs+[p])
go(0,0,0,0,[])
ans='|'.join(f"{C[c]['id']}:{J[a]['id']}>{J[b]['id']}" for c,(a,b) in enumerate(best[1]))+f"|{best[0]}"
print(ans);json.dump(ans,open('a3.json','w'))
