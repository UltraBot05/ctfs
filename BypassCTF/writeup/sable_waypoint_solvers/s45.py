from drv import *
import collections,subprocess
a,b=load(45);a=a['echo-ranges.json'];D=collections.defaultdict(collections.Counter)
for x,y,v in a['replicates']:D[min(x,y),max(x,y)][v]+=1
d={k:c.most_common(1)[0] for k,c in D.items()};print(min(v[1] for v in d.values()),len(d))
cl=[frozenset([l]) for l in a['leaves']];out=[]
for h in sorted({v[0] for v in d.values()}):
    P=[k for k,v in d.items() if v[0]==h];U=set(sum(P,()));t=[c for c in cl if c&U];assert len(t)==2 and len(P)==len(t[0])*len(t[1]),h
    m=t[0]|t[1];cl=[c for c in cl if c not in t]+[m];out.append(f'{h}:'+','.join(sorted(m)))
print(len(out))
r=subprocess.run(['node','lab.js'],input=json.dumps(b['labyrinth.json']),capture_output=True,text=True);A2=r.stdout.strip();print(A2,r.stderr[:300])
go(45,[';'.join(out),A2])
