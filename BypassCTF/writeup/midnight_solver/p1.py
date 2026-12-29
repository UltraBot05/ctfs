exec(open('r.py').read())
n,R,J=cur(); c=J[0]
par={}
for d in sorted({r['device'] for r in c['calibration']}):
    S=[(r['reference'],r['raw']) for r in c['calibration'] if r['device']==d]
    best=[]
    for g in c['gain_options']:
        for per in range(c['step_period_bounds'][0],c['step_period_bounds'][1]+1):
            cnt=collections.Counter(raw-g*t-t//per for t,raw in S)
            b,v=cnt.most_common(1)[0]; best.append((v,g,b,per))
    best.sort(reverse=True); print(d,len(S),best[:2]); par[d]=best[0][1:]
ev=[]
for e in c['events']:
    g,b,per=par[e['device']]
    # raw-b = g*t + t//per is strictly increasing
    lo,hi=-10**7,10**7
    while lo<hi:
        m=(lo+hi)//2
        if g*m+m//per+b<e['raw']: lo=m+1
        else: hi=m
    assert g*lo+lo//per+b==e['raw']; ev.append((lo,e['id']))
a1=','.join(i for _,i in sorted(ev))+'|'+';'.join(f'{d}:{g},{b},{p}' for d,(g,b,p) in par.items())
s=J[1]; p=s['p']
inv={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
pts=[(inv[(a,b)],y) for a,b,y in s['shares']]
P=bw(pts,12,9,p); a2=','.join(map(str,P))
print(hashlib.sha256(a2.encode()).hexdigest()==s['answer_sha256'])
save(a1,a2)
