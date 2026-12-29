import json,collections,itertools,zlib
j=json.load(open('p13/1_clock-register.json'));C=collections.defaultdict(list)
for c in j['calibration']: C[c['device']].append((c['reference'],c['raw']))
par={}
for d,v in C.items():
    cands=[]
    for g in j['gain_options']:
        for P in range(j['step_period_bounds'][0],j['step_period_bounds'][1]+1):
            b,n=collections.Counter(r-g*t-t//P for t,r in v).most_common(1)[0]
            cands.append((n,g,b,P))
    cands.sort(reverse=True);assert cands[0][0]==len(v)-j['bad_per_device'] and cands[1][0]<cands[0][0],(d,cands[:2],len(v));par[d]=cands[0][1:]
ev=[]
for e in j['events']:
    g,b,P=par[e['device']];x=e['raw']-b
    est=x*P//(g*P+1)
    ts=[t for t in range(est-5,est+6) if g*t+t//P==x];assert len(ts)==1,(e,ts);ev.append((ts[0],e['id']))
assert len({t for t,_ in ev})==len(ev)
a=','.join(i for _,i in sorted(ev))+'|'+';'.join(f"{d}:{g},{b},{P}" for d,(g,b,P) in sorted(par.items()))
json.dump(a,open('a25.json','w'));print(a[-120:])
R=collections.defaultdict(list)
for s,k,pv,st,crc in json.load(open('p13/2_observations.json'))['rows']: R[s,k,pv,crc].append(st)
out={}
for (s,k,pv,crc),reps in R.items():
    cols=[[v for v,_ in collections.Counter(col).most_common()] for col in zip(*reps)]
    sols=set()
    for st in itertools.product(*cols):
        prev=pv;p=[]
        for x in st: prev=x^prev^k;p.append(prev)
        if zlib.crc32(bytes(p))==crc: sols.add(bytes(p))
    assert len(sols)==1 and s not in out,(s,sols);out[s]=sols.pop()
a=b''.join(out[s] for s in sorted(out)).decode();print(a);json.dump(a,open('a26.json','w'))
