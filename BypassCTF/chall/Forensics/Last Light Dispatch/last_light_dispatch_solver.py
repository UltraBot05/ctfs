#!/usr/bin/env python3
# Last Light Dispatch: self-contained solver; run with PCAP path.
import types

def load_old():
    import numpy as np, itertools, io, base64, hashlib
    from PIL import Image
    from collections import Counter
    def mural(j):
        card=j['evidence'][0]['json']; N=card['size']; threshold=card['threshold']
        ids=[]; ed=[]
        for v in j['evidence'][1:]:
            ids.append(v['name'].split('/')[-1].split('.')[0]); im=np.array(Image.open(io.BytesIO(base64.b64decode(v['base64']))),dtype=np.int16)
            for k in range(4):
                a=np.rot90(im,-k)
                ed.append(np.array([a[0,1:-1],a[1:-1,-1],a[-1,1:-1][::-1],a[1:-1,0][::-1]]))
        ed=np.array(ed); dark=(ed<=6).all(axis=(2,3))
        adj=[[set(np.where((np.abs(ed[:,(s+2)%4,::-1]-ed[t,s]).sum(axis=(1,2))<=threshold)&(~dark[:,(s+2)%4]))[0]) for s in range(4)] for t in range(len(ed))]
        domains=[]
        for y in range(N):
            for x in range(N):
                mask=[y==0,x==N-1,y==N-1,x==0]
                domains.append(set(i for i in range(len(ed)) if list(dark[i])==mask and (x or y or ids[i//4]==card['anchor'])))
        nbr=[]
        for y in range(N):
            for x in range(N):nbr.append([(s,yy*N+xx) for s,(yy,xx) in enumerate([(y-1,x),(y,x+1),(y+1,x),(y,x-1)]) if 0<=yy<N and 0<=xx<N])
        def dfs(dom):
            while True:
                changed=False
                seen={}
                for i,a in enumerate(dom):
                    if not a:return
                    if len({t//4 for t in a})==1:
                        tile=next(iter(a))//4
                        if tile in seen:return
                        seen[tile]=i
                for i,a in enumerate(dom):
                    b={t for t in a if (t//4 not in seen or seen[t//4]==i) and all(adj[t][s]&dom[k] for s,k in nbr[i])}
                    if b!=a:dom[i]=b;changed=True
                    if not b:return
                if not changed:break
            if all(len(a)==1 for a in dom):return [next(iter(a)) for a in dom]
            i=min((i for i in range(len(dom)) if len(dom[i])>1),key=lambda i:len(dom[i]))
            for t in dom[i]:
                d2=dom.copy();d2[i]={t}
                result=dfs(d2)
                if result:return result
        sol=dfs(domains);return ','.join(f'{ids[t//4]}:{t%4}' for t in sol)

    def track(j):
        q=j['evidence'][0]['json']
        print({k:v for k,v in q.items() if k!='frames'})
        fs=q['frames']
        # derive velocities and acceleration from first two nonzero ticks
        x0,y0=q['anchored_position']
        points=[set(map(tuple,f['points'])) for f in fs]
        t,u=fs[1]['tick'],fs[2]['tick']
        A=t*(t-1)//2;B=u*(u-1)//2;det=t*B-u*A
        for x,y in points[1]:
            for xx,yy in points[2]:
                vals=[]
                for p,r,o in [(x,xx,x0),(y,yy,y0)]:
                    v=(p-o)*B-(r-o)*A;a=t*(r-o)-u*(p-o)
                    if v%det or a%det:break
                    vals.append((v//det,a//det))
                if len(vals)!=2:continue
                (vx,ax),(vy,ay)=vals
                coords=[(x0+vx*f['tick']+ax*f['tick']*(f['tick']-1)//2,y0+vy*f['tick']+ay*f['tick']*(f['tick']-1)//2) for f in fs]
                if all(p in s for p,s in zip(coords,points)):
                    return ','.join(map(str,[x0,y0,vx,vy,ax,ay]))+'|'+';'.join(f'{x},{y}' for x,y in coords)

    def clouds(j):
     q=j['evidence'][0]['json']; g=np.array(q['global']); answers=[]
     for scan in q['scans']:
        pts=np.array(scan['points'])
        for axes in itertools.permutations(range(3)):
         for signs in itertools.product([1,-1],repeat=3):
          p=pts[:,axes]*signs
          cnt=Counter(map(tuple,(g[:,None,:]-p[None,:,:]).reshape(-1,3)))
          trans,num=cnt.most_common(1)[0]
          if num==21:
           answers.append((scan['id'],axes+signs+trans))
     return ';'.join(k+':'+','.join(map(str,v)) for k,v in sorted(answers))

    def plate(j):
     q=j['evidence'][0]['json']; labels=[r[0] for r in q['base']]; g=np.array([r[1:] for r in q['base']]); p=np.array(q['plate'])
     for axes in itertools.permutations(range(2)):
      for signs in itertools.product([1,-1],repeat=2):
       for scale in range(2,6):
        b=g[:,axes]*signs*scale
        trans,num=Counter(map(tuple,(p[:,None,:]-b[None,:,:]).reshape(-1,2))).most_common(1)[0]
        if num==22:
         ps=set(map(tuple,p));return ','.join(sorted(k for k,r in zip(labels,b+trans) if tuple(r) in ps))

    def clocks(j):
     q=j['evidence'][0]['json']; M=10007
     cal={}
     for k,x,y in q['calibration']:cal.setdefault(k,[]).append((x,y))
     fit={}
     for k,r in cal.items():
      n,a,b=max((n,a,b) for a in range(2,8) for b,n in Counter((y-a*x)%M for x,y in r).items())
      fit[k]=(a,b)
     print(fit)
     events={}
     for k,e,y in q['logs']:
      a,b=fit[k];t=(y-b)*pow(a,-1,M)%M
      events.setdefault(e,[]).append(t)
     print(events)
     return ','.join(e for t,e in sorted((Counter(r).most_common(1)[0][0],e) for e,r in events.items() if Counter(r).most_common(1)[0][1]>=2 and 1000<=Counter(r).most_common(1)[0][0]<=4000))

    def route(j):
     q=j['evidence'][0]['json']; print({k:v for k,v in q.items() if k not in ('nodes','edges')})
     edges={}
     for e in q['edges']:edges.setdefault(e[1],[]).append(e)
     best=None
     def dfs(node,time,en,risk,cost,last,mask,voucher,path,cp):
      nonlocal best
      if en>q['energy'] or risk>q['risk'] or time>q['deadline'] or (best and cost>best[0]):return
      if cp<2 and node>q['checkpoints'][cp]:return
      if cp<2 and node==q['checkpoints'][cp]:cp+=1
      if node==q['nodes'][-1]:
       if cp==2 and mask==15 and voucher:
        r=(cost,time,path,voucher)
        if best is None or r<best:best=r
       return
      for id,_,dst,toll,dur,e,r,col,per,phase,span in edges.get(node,[]):
       mod=(time-phase)%per;arr=time+(per-mod if mod>=span else 0)+dur
       fee=q['change_fee'] if last is not None and last!=col else 0
       args=(dst,arr,en+e,risk+r)
       dfs(*args,cost+toll+fee,col,mask|1<<col,voucher,path+[dst],cp)
       if cp and not voucher and col==q['permit_color']:
        dfs(*args,cost+max(0,toll-q['permit_discount'])+fee,col,mask|1<<col,id,path+[dst],cp)
     dfs(q['nodes'][0],0,0,0,0,None,0,None,[q['nodes'][0]],0)
     print(best);cost,t,path,v=best;return '>'.join(path)+f'|{v}|{cost}|{t}'

    def gates(j):
     q=j['evidence'][0]['json']; fits={}
     for g in q['gates']:
      n,p,a,s=min((sum(((t-a)%p<s)!=v for t,v in g['observations']),p,a,s) for p in range(q['period_range'][0],q['period_range'][1]+1) for a in range(p) for s in range(1,p))
      fits[g['gate']]=(p,a,s)
     net=j['evidence'][1]['json'];net['edges']=[e[:-1]+list(fits[e[-1]]) for e in net['edges']]
     return ';'.join(k+':'+','.join(map(str,v)) for k,v in sorted(fits.items()))+'|'+route({'evidence':[{'json':net}]})

    def registers(j):
     l,r=[e['json'] for e in j['evidence']]
     print({k:v for k,v in l.items() if k!='records'},{k:v for k,v in r.items() if k!='records'})
     L=np.array([e['signature'] for e in l['records']]);R=np.array([e['signature'] for e in r['records']])
     # use cross-record offset frequency by individual channel
     fits=[]
     for b in range(5):
      n,a,s,o=max((n,a,s,o) for a in range(5) for s in [-1,1] for o,n in Counter((R[:,b,None]-s*L[None,:,a]).ravel()).items())
      fits.append((a,s,o))
     P=np.array([L[:,a]*s+o for a,s,o in fits]).T
     ans=[]
     for i,p in enumerate(P):
      indices=np.where((R==p).sum(axis=1)>=4)[0];assert len(indices)==1
      ans.append(l['records'][i]['id']+':'+r['records'][indices[0]]['id'])
     return ','.join(sorted(ans))

    def place(j):
     q=j['evidence'][0]['json']; P=q['placement']; D=q['distance']; W=q['interaction']; n=len(P); best=(10**99,None)
     order=sorted(range(n),key=lambda i:sum(v is not None for v in P[i]))
     assigned={}
     def dfs(k,used,cost):
      nonlocal best
      if cost>=best[0]:return
      if k==n:best=(cost,[assigned[i] for i in range(n)]);return
      i=order[k]
      for s,v in enumerate(P[i]):
       if v is not None and not used>>s&1:
        c=v+sum(W[i][b]*D[s][t] for b,t in assigned.items())
        assigned[i]=s;dfs(k+1,used|1<<s,cost+c);del assigned[i]
     dfs(0,0,0);return ','.join(map(str,best[1]))+'|'+str(best[0])

    def cargo(j):
     q=j['evidence'][0]['json'];w=q['weights'];cap=q['capacity'];n=len(w)
     bad=[sum(1<<b for a,b in q['incompatibilities'] if a==i)+sum(1<<a for a,b in q['incompatibilities'] if b==i) for i in range(n)]
     options=[[] for _ in w]
     for m in range(1,1<<n):
      p=tuple(i for i in range(n) if m>>i&1)
      if sum(w[i] for i in p)<=cap and all(not(bad[i]&m) for i in p):options[p[0]].append((m,p))
     from functools import lru_cache
     @lru_cache(None)
     def dp(m):
      if not m:return (0,())
      i=(m&-m).bit_length()-1
      return min((k+1,(p,)+r) for b,p in options[i] if b&m==b for k,r in [dp(m^b)])
     k,p=dp((1<<n)-1)
     return str(k)+'|'+';'.join(','.join(map(str,r)) for r in p)

    def partition(j):
     q=j['evidence'][0]['json'];print({k:v for k,v in q.items() if k!='edges'})
     quotas=[(sum(1<<v for v in r['vertices']),r['left_count']) for r in q['quotas']]
     best=(10**99,None)
     for p in itertools.combinations(range(1,q['vertices']),q['left_size']-1):
      m=1+sum(1<<v for v in p)
      if any((m&b).bit_count()!=k for b,k in quotas):continue
      val=sum(w for a,b,w in q['edges'] if (m>>a^m>>b)&1)
      best=min(best,(val,(0,)+p))
     return str(best[0])+'|'+','.join(map(str,best[1]))

    def polygon(j):
     q=j['evidence'][0]['json'];n=q['vertices'];D=q['diagonal_cost'];from functools import lru_cache
     @lru_cache(None)
     def dp(i,k):
      if k-i<=1:return (0,())
      pairs=() if (i==0 and k==n-1) else ((i,k),)
      return min((a+b+(D[i][k] if pairs else 0),tuple(sorted(p+r+pairs))) for m in range(i+1,k) for a,p in [dp(i,m)] for b,r in [dp(m,k)])
     cost,p=dp(0,n-1);return str(cost)+'|'+','.join(f'{a}-{b}' for a,b in p)

    def align(j):
     q=j['evidence'][0]['json'];a=q['first'];b=q['second'];from functools import lru_cache
     @lru_cache(None)
     def dp(i,k):
      if i==len(a) and k==len(b):return (0,'')
      opts=[]
      if i<len(a):v,s=dp(i+1,k);opts.append((v+q['deletion'][a[i]],'D'+s))
      if k<len(b):v,s=dp(i,k+1);opts.append((v+q['insertion'][b[k]],'I'+s))
      if i<len(a) and k<len(b):v,s=dp(i+1,k+1);opts.append((v+q['substitution'][a[i]][b[k]],'M'+s))
      return min(opts)
     v,s=dp(0,0);return str(v)+'|'+s

    def budgets(j):
     q=j['evidence'][0]['json']; items=sorted(q['items'],key=lambda e:e['id']);from functools import lru_cache
     @lru_cache(None)
     def dp(i,a,b,c):
      if i==len(items):return 0,()
      e=items[i];x,y,z=e['costs'];best=dp(i+1,a,b,c)
      if a>=x and b>=y and c>=z:
       v,p=dp(i+1,a-x,b-y,c-z);best=min(best,(v-e['value'],(e['id'],)+p))
      return best
     v,p=dp(0,*q['budgets']);return str(-v)+'|'+','.join(p)

    def foundry(j):
     q=j['evidence'][0]['json']; W=q['width'];H=q['height']; board=set(itertools.product(range(W),range(H)))-set(map(tuple,q['holes'])); anc={k:tuple(v) for k,v in q['anchors'].items()};options={}
     for k,shape in q['pieces'].items():
      opts=set()
      for axes in [(0,1),(1,0)]:
       for signs in itertools.product([1,-1],repeat=2):
        cells=[(p[axes[0]]*signs[0],p[axes[1]]*signs[1]) for p in shape]
        for a,b in cells:
         dx,dy=anc[k][0]-a,anc[k][1]-b
         p=frozenset((x+dx,y+dy) for x,y in cells)
         if p<=board and all(v not in p for t,v in anc.items() if t!=k):opts.add(p)
      options[k]=opts
     def dfs(opts,remaining):
      if not opts:return {} if not remaining else None
      k=min(opts,key=lambda k:len(opts[k]))
      for p in opts[k]:
       sol=dfs({t:{r for r in s if not r&p} for t,s in opts.items() if t!=k},remaining-p)
       if sol is not None:return {k:p,**sol}
     ans=dfs(options,board)
     return '|'.join(k+':'+','.join(f'{x}.{y}' for x,y in sorted(p,key=lambda t:t[::-1])) for k,p in sorted(ans.items()))

    def beacon(j):
     q=j['evidence'][0]['json']; bad=[]; fits={}
     for frame in range(4):
      r=[v for v in q['calibration'] if v[1]==frame]
      A=np.array([[x,y,1] for _,_,x,y,_,_ in r]);B=np.array([v[4:] for v in r])
      for inds in itertools.combinations(range(len(r)),3):
       try:F=np.linalg.solve(A[list(inds)],B[list(inds)])
       except np.linalg.LinAlgError:continue
       if not np.allclose(F,np.round(F),atol=1e-7):continue
       F=np.round(F).astype(int);valid=(A@F==B).all(axis=1)
       if valid.sum()==13:
        fits[frame]=F;bad.extend(v[0] for v,b in zip(r,valid) if not b);break
     print(fits)
     ranges=[]
     for k,f,x,y,ds in q['ranges']:
      a,b=np.array([x,y,1])@fits[f];ranges.append((k,int(a),int(b),ds))
     # subtract three range equations to get integer point
     for r1,r2,r3 in itertools.combinations(ranges,3):
      _,x,y,d=r1; A=[]; B=[]
      for _,u,v,e in (r2,r3):
       A.append([2*(u-x),2*(v-y)]);B.append(d-e+u*u+v*v-x*x-y*y)
      a,b=A[0];c,e=A[1];det=a*e-b*c
      if not det:continue
      X=B[0]*e-b*B[1];Y=a*B[1]-B[0]*c
      if X%det or Y%det:continue
      X//=det;Y//=det
      errors=[k for k,x,y,d in ranges if (X-x)**2+(Y-y)**2!=d]
      if len(ranges)-len(errors)==24:return f'{X},{Y}|'+','.join(sorted(bad))+'|'+','.join(sorted(errors))

    def rays(j):
     q=j['evidence'][0]['json'];rows=[(k,np.array(p),np.array(v)) for k,p,v in q['rays']]
     for (_,p,v),(_,q,w) in itertools.combinations(rows,2):
      A=np.stack([v,-w],axis=1)
      ts,_,rank,_=np.linalg.lstsq(A,q-p,rcond=None)
      if rank<2 or min(ts)<0 or not np.allclose(A@ts,q-p):continue
      P=p+ts[0]*v
      if not np.allclose(P,np.round(P)):continue
      P=np.round(P).astype(int)
      bad=[k for k,b,d in rows if np.any(np.cross(P-b,d)) or (P-b)@d<0]
      if len(rows)-len(bad)==18:return ','.join(map(str,P))+'|'+','.join(sorted(bad))

    def walk(j):
     q=j['evidence'][0]['json'];g=q['base'];H=len(g);W=len(g[0])
     for dirs in itertools.permutations([(1,0),(-1,0),(0,1),(0,-1)]):
      for y in range(H):
       for x in range(W):
        a,b=x,y;err=g[b][a]!=q['observations'][0]
        for m,val in zip(q['moves'],q['observations'][1:]):
         dx,dy=dirs[m];a+=dx;b+=dy
         if not(0<=a<W and 0<=b<H):break
         err+=g[b][a]!=val
         if err>7:break
        else:
         if err==7:
          ans=f'{x},{y}|{a},{b}'
          if hashlib.sha256(ans.encode()).hexdigest()==q['answer_sha256']:return ans

    def aliases(j):
     q=j['evidence'][0]['json'];opts=[]
     for k,s in q['aliases']:
      opts.append([a for a,t in q['locations'] if sum(x!=y for x,y in zip(s,t))==11])
     print(opts)
     for p in itertools.product(*opts):
      if len(set(p))==len(p):
       ans=','.join(p)
       if hashlib.sha256(ans.encode()).hexdigest()==q['answer_sha256']:return ans
    return types.SimpleNamespace(mural=mural, track=track, clouds=clouds, plate=plate, clocks=clocks, route=route, gates=gates, registers=registers, place=place, cargo=cargo, partition=partition, polygon=polygon, align=align, budgets=budgets, foundry=foundry, beacon=beacon, rays=rays, walk=walk, aliases=aliases)

old = load_old()

import base64,struct,zlib,hashlib
import itertools,collections,functools, numpy as np, math, operator, functools
C=collections.Counter
def latent(q):
 S=q['states']; T=q['transition_cost']; E=q['emission_cost']
 d={S.index(q['start']) if isinstance(q['start'],str) else q['start']:(0,'')}
 for o in q['observations']:
  d={j:min((v+T[i][j]+E[j][o],p+S[j]) for i,(v,p) in d.items()) for j in range(len(S))}
 v,p=d[S.index(q['terminal']) if isinstance(q['terminal'],str) else q['terminal']];return f'{v}|{p}'
def parity(q):
 probes=q['probes']; fits=[]
 for j in range(7):
  n,i,m=max((n,i,m) for i in range(7) for m,n in C(a[i]^b[j] for a,b in probes).items());fits.append((i,m))
 print('fits',fits)
 s=[]
 for row in q['target']:
  p=[None]*7
  for j,(i,m) in enumerate(fits):p[i]=None if row[j] is None else row[j]^m
  p[p.index(None)]=functools.reduce(operator.xor,(v for v in p if v is not None),0)
  s+=p[:6]
 return bytes(s).decode()
SOLVERS={'Latent Channel':latent,'Masked Parity Volume':parity}
def seating(q):
 names=q['names'];cs=q['constraints']; adj={n:[] for n in names}
 for r in cs:
  adj[r['a']].append(r);adj[r['b']].append(r)
 order=sorted(names,key=lambda n:-len(adj[n]));p={}
 def dfs(i,used):
  if i==len(order):return ','.join(sorted(p,key=p.get))
  n=order[i]
  for s in range(len(order)):
   if s in used:continue
   p[n]=s;ok=True
   for r in adj[n]:
    a,b=r['a'],r['b']
    if a not in p or b not in p:continue
    x,y=p[a],p[b];d=abs(x-y);v=r['value'];k=r['kind']
    if not {'before':x<y,'distance':d==v,'parity':d%2==v,'gap':d>=v}[k]:ok=False;break
   if ok:
    t=dfs(i+1,used|{s})
    if t:return t
   del p[n]
 return dfs(0,set())
def spectrum(q):
 print(q.keys())
 costs=q['costs'];n=len(costs); adj=[set() for _ in costs]
 for a,b in q['edges']:adj[a].add(b);adj[b].add(a)
 p=[-1]*n;best=(10**99,())
 def dfs(todo,cost):
  nonlocal best
  if not todo:best=min(best,(cost,tuple(p)));return
  ds={i:[c for c in range(4) if all(p[j]!=c for j in adj[i])] for i in todo}
  if any(not v for v in ds.values()):return
  if cost+sum(min(costs[i][c] for c in ds[i]) for i in todo)>best[0]:return
  i=min(todo,key=lambda i:(len(ds[i]),-len(adj[i])))
  for c in sorted(ds[i],key=lambda c:costs[i][c]):
   p[i]=c;dfs(todo-{i},cost+costs[i][c]);p[i]=-1
 dfs(set(range(n)),0);return str(best[0])+'|'+''.join(map(str,best[1]))
SOLVERS.update({'Fragmented Seating':seating,'Interference Spectrum':spectrum})
def meridian(obs):
 q,r=[e['json'] for e in obs];fits={};bad=[]
 for f in sorted({e['frame'] for e in q['ties']}):
  ties=[e for e in q['ties'] if e['frame']==f]; L=np.array([e['local'] for e in ties]);G=np.array([e['global'] for e in ties])
  for ax in itertools.permutations(range(2)):
   for signs in itertools.product([1,-1],repeat=2):
    for s in q['scales']:
     P=L[:,ax]*signs*s
     t,n=C(map(tuple,G-P)).most_common(1)[0]
     if n==q['valid_per_frame']:
      fits[f]=(ax,np.array(signs)*s,np.array(t));bad.extend(e['id'] for e,v in zip(ties,(P+t==G).all(axis=1)) if not v)
 rows=[]
 for e in r['stations']:
  ax,s,t=fits[e['frame']];x,y=np.array(e['local'])[list(ax)]*s+t;rows.append((e['id'],int(x),int(y),e['square_range']))
 return beaconrows(rows,r['valid_ranges'],bad)
def beaconrows(rows,num,bad):
 for r1,r2,r3 in itertools.combinations(rows,3):
  _,x,y,d=r1; A=[];B=[]
  for _,u,v,e in (r2,r3):A.append([2*(u-x),2*(v-y)]);B.append(d-e+u*u+v*v-x*x-y*y)
  a,b=A[0];c,e=A[1];det=a*e-b*c
  if not det:continue
  X=B[0]*e-b*B[1];Y=a*B[1]-B[0]*c
  if X%det or Y%det:continue
  X//=det;Y//=det
  er=[k for k,x,y,d in rows if (X-x)**2+(Y-y)**2!=d]
  if len(rows)-len(er)==num:return f'{X},{Y}|'+','.join(sorted(bad))+'|'+','.join(sorted(er))
def telegraph(q):
 import zlib
 s=q['transmitted_bits'];N=len(s);n=q['lanes'];w=q['burst_windows'];lens=q['burst_lengths']
 # mapping transmitted index to original index
 idx=[i for j in range(n) for i in range(j,N,n)]
 initial=[0]*N
 for i,c in zip(idx,s):initial[i]=int(c)
 missing=sorted(k for k,v in q['partial_lengths'].items() if v is None)
 bursts=[[(i,l) for i in range(a,b) for l in lens if i+l<=b] for a,b in w]
 for ls in set(itertools.permutations(q['erased_length_multiset'])):
  lengths=q['partial_lengths']|dict(zip(missing,ls)); table={};code=0;old=0
  for k,l in sorted(lengths.items(),key=lambda e:(e[1],e[0])):
   code<<=l-old;table[l,code]=k;code+=1;old=l
  for (a,l),(b,m) in itertools.product(*bursts):
   bits=initial.copy()
   for i in list(range(a,a+l))+list(range(b,b+m)):bits[idx[i]]^=1
   out=[];c=ln=0
   for bit in bits:
    c=c*2+bit;ln+=1
    if (ln,c) in table:out.append(table[ln,c]);c=ln=0
    elif ln>old:break
   else:
    if ln==0 and len(out)==q['plaintext_length']:
     msg=''.join(out)
     if zlib.crc32(msg.encode())==q['crc32']:return msg+f'|{a}:{l},{b}:{m}|'+','.join(f'{k}:{lengths[k]}' for k in missing)
SOLVERS.update({'Meridian Ash: Broken Datum':meridian,'Broken Telegraph: Lost Codebook':telegraph})
def projection(q):
 W=q['width'];H=q['height'];n=W*H
 A=np.array([e['mask'] for e in q['measurements']]);B=np.array([e['reading'] for e in q['measurements']])
 R=np.array([[int(i//W==y) for i in range(n)] for y in range(H)]+[[int(i%W==x) for i in range(n)] for x in range(W-1)])
 S=np.array(q['row_totals']+q['column_totals'][:-1]);rng=np.random.default_rng(0)
 for _ in range(20000):
  ids=rng.choice(len(B),n-len(S),replace=False)
  try:p=np.linalg.solve(np.vstack([R,A[ids]]),np.r_[S,B[ids]])
  except np.linalg.LinAlgError:continue
  if not np.allclose(p,np.round(p)) or p.min()<-1e-7 or p.max()>q['max_cell']+1e-7:continue
  p=np.round(p).astype(int);bad=np.where(A@p!=B)[0]
  if len(bad)==q['faults']:return ''.join(map(str,p))+'|'+','.join(sorted(q['measurements'][i]['id'] for i in bad))
def glass(obs):
 from PIL import Image
 import io,base64,zlib
 card=obs[-1]['json'];parts=collections.defaultdict(set)
 for j in range(0,len(obs)-1,2):
  E,R=[np.array(Image.open(io.BytesIO(base64.b64decode(e['base64']))))[:,:,::-1] for e in obs[j:j+2]]
  pts=[np.argwhere((R==color).all(axis=2))[:,::-1] for color in card['fiducial_bgr']]
  # points in x,y
  for o,a,b in itertools.product(*pts):
   u=a-o;v=b-o
   if np.count_nonzero(u)!=1 or np.count_nonzero(v)!=1 or u@v or u@u!=v@v:continue
   end=o+15*u+15*v
   if min(end)<0 or end[0]>=R.shape[1] or end[1]>=R.shape[0]:continue
   for c in range(3):
    bits=[]
    for y in range(1,16):
     for x in range(1,16):
      X,Y=o+x*u+y*v;k=(x+2*y+c)%3
      bits.append(int((E[Y,X,k]^R[Y,X,k])&1))
    p=np.packbits(bits).tobytes()[:26]
    if p[0]<3 and p[1]==20 and zlib.crc32(p[:22])==int.from_bytes(p[22:],'big'):parts[p[0]].add(p[2:22])
 for p in itertools.product(*(parts[i] for i in range(3))):
  msg=b''.join(p)
  if zlib.crc32(msg)==card['combined_crc32']:return msg.decode()
SOLVERS.update({'Projection Calc':projection,'Glass Orchard: False Plates':glass})
def vm(obs):
 q,r=[e['json'] for e in obs];tr=q['compound_traces'];ops=sorted({i[0] for t in tr for i in t['instructions']});names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
 def run(s,instr,mp,inv=False):
  for k,a,b in instr:
   op=mp[k]
   if op in ('SWAP','MIX','XORMIX') and b>=len(s):return
   if op=='XOR':s[a]^=b
   elif op=='ADD':s[a]=(s[a]+(-b if inv else b))%256
   elif op=='ROL':
    n=(-b if inv else b)%8;s[a]=((s[a]<<n)|(s[a]>>(8-n)))&255
   elif op=='SWAP':s[a],s[b]=s[b],s[a]
   elif op=='MIX':s[a]=(s[a]+(-s[b] if inv else s[b]))%256
   elif op=='MUL':s[a]=(s[a]*(pow(b|1,-1,256) if inv else b|1))%256
   elif op=='XORMIX':s[a]^=s[b]
  return s
 tr=[(list(bytes.fromhex(t['before'])),t['instructions'],list(bytes.fromhex(t['exported_after']))) for t in tr]
 for p in itertools.permutations(names):
  mp=dict(zip(ops,p));outputs=[]
  for s,ins,after in tr:
   a=run(s.copy(),ins,mp)
   if a is None or sorted(a)!=sorted(after):break
   outputs.append(a)
  else:
   bus=[list(zip(*outputs)).index(t) for t in zip(*(x[2] for x in tr))]
   if len(set(bus))!=len(bus):continue
   s=[0]*len(bus)
   for k,v in zip(bus,bytes.fromhex(r['exported_terminal'])):s[k]=v
   init=run(s,reversed(r['instructions']),mp,True)
   return bytes(init).hex()+'|'+','.join(map(str,bus))+'|'+','.join(f'{k}:{mp[k]}' for k in ops)
def resonance(obs):
 import zlib
 q,r=[e['json'] for e in obs]; A=np.array([a[1:]+[1] for a,b in q['trials']]);B=np.array([b-a[0] for a,b in q['trials']]);rng=np.random.default_rng(0)
 for _ in range(10000):
  ids=rng.choice(len(B),A.shape[1],replace=False)
  try:p=np.linalg.solve(A[ids],B[ids])
  except np.linalg.LinAlgError:continue
  if np.allclose(p,np.round(p)):
   p=np.round(p).astype(int)
   if sum(A@p!=B)==q['faults']:break
 coeff=[1]+list(map(int,p[:-1]));bias=int(p[-1]);samples=r['samples']
 for i in range(len(samples)):
  a=r['history_oldest_first'].copy();msg=[]
  for v in samples[i:]+samples[:i]:
   b=v-bias-sum(c*x for c,x in zip(coeff[1:],a[-8:][::-1]))
   if not 32<=b<=126:break
   a.append(b);msg.append(b)
  else:
   m=bytes(msg)
   if zlib.crc32(m)==r['message_crc32']:return m.decode()+'|'+','.join(map(str,coeff+[bias]))
SOLVERS.update({'Clockwork Oracle: Scrambled Register Bus':vm,'Resonance Kernel':resonance})

def wrap(fn):
 return lambda q:fn({'evidence':[{'json':q}]})
def unwritten(q):
 import zlib
 N=q['width']**2;eq=[]
 pass
 for i,v in q['known'].items():eq.append((1<<int(i),v))
 for r in q['parities']:eq.append((sum(1<<i for i in r['cells']),r['parity']))
 piv={}
 for a,b in eq:
  while a:
   i=a.bit_length()-1
   if i not in piv:piv[i]=(a,b);break
   c,d=piv[i];a^=c;b^=d
 x=0
 for i,(a,b) in sorted(piv.items()):
  if (a&x).bit_count()%2!=b:x|=1<<i
 s=''.join(str(x>>i&1) for i in range(N));return s
SOLVERS.update({'Sealed Cargo':wrap(old.cargo),'Unwritten Parities':unwritten})
def residue(obs):
 import hashlib
 q,r=[e['json'] for e in obs];print(q.keys(),r.keys())
 fits={}
 for e in r['channels']:
  p=e['modulus'];ts=e['test_vectors']
  for (x,y),(u,v) in itertools.combinations(ts,2):
   if (u-x)%p==0:continue
   a=(v-y)*pow(u-x,-1,p)%p;b=(y-a*x)%p
   if sum((a*x+b)%p==y for x,y in ts)==len(ts)-r['faults_per_channel']:
    fits[e['channel']]=(p,a,b);break
 rows=[]
 for e in q['records']:
  k=e['channel'];p,a,b=fits[k];rows.append((k,p,(e['captured']-b)*pow(a,-1,p)%p))
 import random
 rng=random.Random(0)
 for _ in range(100000):
  s=rng.sample(rows,15);M=math.prod(p for _,p,_ in s)
  x=sum(v*(M//p)*pow(M//p,-1,p) for _,p,v in s)%M
  if x.bit_length()>q['bit_limit']:continue
  bad=[k for k,p,v in rows if x%p!=v]
  if len(bad)==q['faults'] and hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==q['sha256']:return str(x)+'|'+','.join(sorted(bad))
SOLVERS.update({'Residue Chronicle':residue,'Blackout Timetable':lambda obs:old.gates({'evidence':obs})})
def drift(q):
 print({k:repr(v)[:150] for k,v in q.items()})
 fits={}
 for d in sorted({e['device'] for e in q['calibration']}):
  rows=[e for e in q['calibration'] if e['device']==d]
  n,g,b,p=max((n,g,b,p) for g in q['gain_options'] for p in range(q['step_period_bounds'][0],q['step_period_bounds'][1]+1) for b,n in C(e['raw']-g*e['reference']-e['reference']//p for e in rows).items())
  fits[d]=(g,b,p)
 events=[]
 for e in q['events']:
  g,b,p=fits[e['device']];v=e['raw']-b;t=v*p//(g*p+1)
  t=next(t for t in range(t-2,t+4) if g*t+t//p==v)
  events.append((t,e['id']))
 return ','.join(k for t,k in sorted(events))+'|'+';'.join(k+':'+','.join(map(str,v)) for k,v in fits.items())
SOLVERS.update({'Drift Register':drift,'Mosaic of Salt: Damaged Tesserae':lambda obs:old.mural({'evidence':obs})})
def overlap(q):
 mem={}
 for start,rot,vals in q['records']:
  a=vals[-rot:]+vals[:-rot] if rot else vals
  for j,v in enumerate(a):mem[(start+j)%101]=v
 return ','.join(str(mem[i]) for i in q['indices'])
SOLVERS.update({'Coupled Placement':wrap(old.place),'Overlapping Export':overlap})
def modsolve(A,b,p):
 a=[list(map(lambda x:int(x)%p,r))+[int(v)%p] for r,v in zip(A,b)];n=len(a[0])-1;row=0;piv=[]
 for j in range(n):
  i=next((i for i in range(row,len(a)) if a[i][j]),None)
  if i is None:continue
  a[i],a[row]=a[row],a[i];a[row]=[(x*pow(a[row][j],-1,p))%p for x in a[row]]
  for i in range(len(a)):
   if i!=row and a[i][j]:
    t=a[i][j];a[i]=[(x-t*y)%p for x,y in zip(a[i],a[row])]
  piv.append(j);row+=1
 if row!=n:raise ValueError('rank')
 return [a[i][-1] for i in range(n)]
def circular(q):
 p=q['p'];A=[];B=[]
 for x,y in q['probes']:
  n=len(x);A.extend([[x[(i-j)%n] for j in range(n)] for i in range(n)]);B.extend(y)
 k=modsolve(A,B,p);M=[[k[(i-j)%n] for j in range(n)] for i in range(n)]
 return bytes(v for y in q['target'] for v in modsolve(M,y,p)).rstrip(b'\0').decode()
SOLVERS.update({'Violet Transit: Curfew Network':wrap(old.route),'Circular Multiplication':circular})
def bw(points,p,degree,errors):
 # Q=P*E, E monic degree errors
 A=[];B=[]
 for x,y in points:
  A.append([pow(x,i,p) for i in range(degree+errors+1)]+[-y*pow(x,i,p)%p for i in range(errors)])
  B.append(y*pow(x,errors,p)%p)
 v=modsolve(A,B,p);Q=v[:degree+errors+1];E=v[degree+errors+1:]+[1];poly=[0]*(degree+1)
 for i in range(degree,-1,-1):
  t=Q[i+errors];poly[i]=t
  for j,e in enumerate(E):Q[i+j]=(Q[i+j]-t*e)%p
 return poly
def shares(q):
 p=q['p'];pos={( (x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
 points=[(pos[a,b],c) for a,b,c in q['shares']]
 return ','.join(map(str,bw(points,p,11,9)))
SOLVERS.update({'Polyform Foundry':wrap(old.foundry),'Numbered Shares':shares})
def recurrence(q):
 p=q['modulus'];n=q['order'];tr=q['traces'];print(tr[0])
 import random
 rng=random.Random(0)
 def extend(a,k,steps):
  a=list(a)
  for _ in range(steps):a.append(sum(c*v for c,v in zip(k,a[-n:][::-1]))%p)
  return a
 for _ in range(10000):
  sample=rng.sample(tr,n)
  k=modsolve([x[:n][::-1] for x in sample],[x[n] for x in sample],p)
  if all(sum(a!=b for a,b in zip(x,extend(x[:n],k,len(x)-n)))==1 for x in tr):
   return ','.join(map(str,k))+'|'+','.join(map(str,extend(q['terminal_seed'],k,q['forecast_count'])[n:]))
def twin(q):
 from sympy.ntheory import sqrt_mod
 p=q['modulus'];n=q['degree_each'];e=q['bad_pairs'];rows=[(r['x'],r['unordered_pair']) for r in q['rows'] if r['unordered_pair'] is not None]
 S=bw([(x,(a+b)%p) for x,(a,b) in rows],p,n,e)
 P=bw([(x,a*b%p) for x,(a,b) in rows],p,2*n,e)
 D=[(-4*v)%p for v in P]
 for i,a in enumerate(S):
  for j,b in enumerate(S):D[i+j]=(D[i+j]+a*b)%p
 d=[0]*(n+1);d[n]=int(sqrt_mod(D[-1],p))
 for i in range(n-1,-1,-1):
  v=sum(d[j]*d[n+i-j] for j in range(i+1,n) if 0<=n+i-j<=n)
  d[i]=(D[n+i]-v)*pow(2*d[n],-1,p)%p
 k=pow(2,-1,p);A,B=sorted([[(a+b)*k%p for a,b in zip(S,d)],[(a-b)*k%p for a,b in zip(S,d)]])
 bad=[x for x,ab in rows if sorted(ab)!=sorted(sum(a*pow(x,i,p) for i,a in enumerate(c))%p for c in (A,B))]
 return '|'.join(','.join(map(str,c)) for c in (A,B,sorted(bad)))
SOLVERS.update({'Frozen Recurrence':recurrence,'Parity Cathedral: Twin Choirs':twin})
def rational(q):
 import sympy as sp
 p=q['prime'];m=q['numerator_degree']+q['faults'];n=q['denominator_degree']+q['faults'];rows=q['rows'];A=[];B=[]
 for x,y in rows:
  A.append([pow(x,i,p) for i in range(m+1)]+[-y*pow(x,i,p)%p for i in range(n)])
  B.append(y*pow(x,n,p)%p)
 v=modsolve(A,B,p);X=sp.symbols('x')
 N=sp.Poly.from_list(v[:m+1][::-1],X,modulus=p);D=sp.Poly.from_list((v[m+1:]+[1])[::-1],X,modulus=p);g=sp.gcd(N,D)
 N=N.exquo(g);D=D.exquo(g);k=pow(int(D.LC()),-1,p);a=[int(v)*k%p for v in N.all_coeffs()[::-1]];b=[int(v)*k%p for v in D.all_coeffs()[::-1]]
 bad=[x for x,y in rows if (sum(v*pow(x,i,p) for i,v in enumerate(a))-y*sum(v*pow(x,i,p) for i,v in enumerate(b)))%p]
 return '|'.join(','.join(map(str,c)) for c in (a,b,sorted(bad)))
def mutual(q):
 L=q['left_preferences'];R=q['right_preferences'];cost=q['costs'];n=len(L);ranks=[{v:i for i,v in enumerate(row)} for row in R];best=(10**99,())
 for p in itertools.permutations(range(n)):
  c=sum(cost[i][j] for i,j in enumerate(p))
  if c>best[0]:continue
  inv=[0]*n
  for i,j in enumerate(p):inv[j]=i
  if any(ranks[j][i]<ranks[j][inv[j]] for i,k in enumerate(p) for j in L[i][:L[i].index(k)]):continue
  best=min(best,(c,p))
 return str(best[0])+'|'+','.join(map(str,best[1]))
SOLVERS.update({'Rational Refraction':rational,'Mutual Preference':mutual})
def packed(obs):
 import base64
 a,b,prog,c=obs;a=a['json'];b=b['json'];c=c['json']
 print(a['fixtures'][0],b['traces'][0])
 fits=[]
 for j in range(3):
  n,i,m=max((n,i,m) for i in range(3) for m,n in C(e['logical'][i]^bytes.fromhex(e['packed'])[j] for e in a['fixtures']).items());fits.append((i,m))
 def unpack(s):
  out=[]
  for k in range(0,len(s),3):
   p=[0]*3
   for j,(i,m) in enumerate(fits):p[i]=s[k+j]^m
   out.append(p)
  return out
 tr=[{'before':e['before'],'instructions':unpack(bytes.fromhex(e['packed_stream'])),'exported_after':e['exported_after']} for e in b['traces']]
 ans=vm([{'json':{'compound_traces':tr}},{'json':{'instructions':unpack(base64.b64decode(prog['base64'])),'exported_terminal':c['exported']}}])
 init,bus,ops=ans.split('|');return '|'.join([init,','.join(str(i) for i,m in fits),','.join(str(m) for i,m in fits),bus,ops])
def exponent(q):
 p=q['p'];exps=[next(e for e in range(1,p-1,2) if pow(a,e,p)==b) for a,b in q['calibration']]
 return bytes(pow(v,pow(exps[i%8],-1,p-1),p) for i,v in enumerate(q['target'])).decode()
SOLVERS.update({'Packed Oracle':packed,'Exponent Ledger':exponent})
def perspective(q):
 from fractions import Fraction
 import random
 print(q['control'][0],q['photograph'])
 A=[];B=[]
 for x,y,u,v in q['control']:
  u=float(Fraction(u));v=float(Fraction(v));A.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]]);B += [101*u,101*v]
 A=np.array(A);B=np.array(B)
 rng=random.Random(0)
 for _ in range(2000):
  ids=[i*2+j for i in rng.sample(range(len(B)//2),4) for j in range(2)]
  try:p=np.linalg.solve(A[ids],B[ids])
  except np.linalg.LinAlgError:continue
  if sum(np.isclose(A@p,B).reshape(-1,2).all(axis=1))>=len(B)//2-5:break
 a,b,c,d,e,f,g,h=p;u,v=map(lambda s:float(Fraction(s)),q['photograph'])
 for x,y in itertools.product(range(1,12),repeat=2):
  den=g*x+h*y+101
  if abs(den)>1e-8 and np.isclose((a*x+b*y+c)/den,u) and np.isclose((d*x+e*y+f)/den,v):return f'{x},{y}'
def inscription(q):
 import zlib
 result=[]
 for e in sorted(q['records'],key=lambda e:e['index']):
  s=max(e['copies'],key=len);n=q['original_length'];alpha=q['alphabet']
  if len(s)>n:opts=(s[:i]+s[i+1:] for i in range(len(s)))
  else:opts=(s[:i]+c+s[i:] for i in range(len(s)+1) for c in alpha)
  found=None
  for t in opts:
   for i in range(n):
    for c in alpha:
     u=t[:i]+c+t[i+1:]
     if zlib.crc32(u.encode())==e['crc32']:found=u;break
    if found:break
   if found:break
  result.append(found)
 return ''.join(result)
SOLVERS.update({'Perspective Survey':perspective,'Scarred Inscription':inscription})
def congruence(q):
 import random
 rng=random.Random(0);res=[]
 for t in q['tables']:
  print(t.keys())
  p=t['p'];rows=t['rows']
  for _ in range(1000):
   s=rng.sample(rows,5)
   try:v=modsolve([a[:5] for a in s],[a[5] for a in s],p)
   except ValueError:continue
   if sum(sum(a*b for a,b in zip(r,v))%p!=r[5] for r in rows)==3:res.append((p,v));break
 M=math.prod(p for p,v in res)
 return ','.join(str(sum(v[i]*(M//p)*pow(M//p,-1,p) for p,v in res)%M) for i in range(5))
def prism(obs):
 import random,zlib
 q,r=[e['json'] for e in obs];p=q['modulus']
 bus=max(itertools.permutations(range(6)),key=lambda ix:sum([e['canonical'][i] for i in ix]==e['exported'] for e in q['channel_labels']))
 inv=[bus.index(i) for i in range(6)]
 A=np.array([e['stimulus']+[1] for e in q['samples']]);B=np.array([[e['exported'][i] for i in inv] for e in q['samples']]);rng=random.Random(0)
 for _ in range(20000):
  ids=rng.sample(range(len(A)),7)
  try:F=np.array([modsolve(A[ids],B[ids,i],p) for i in range(6)]).T
  except ValueError:continue
  bad=np.where((A@F%p!=B).any(axis=1))[0]
  if len(bad)==q['sample_faults']:break
 prev=np.array(r['initial_feedback']);s=[]
 for b in r['blocks']:
  z=np.array([b[i] for i in inv]);x=(np.array(modsolve(F[:-1].T,(z-F[-1])%p,p))-prev)%p;s.extend(x);prev=z
 return ''.join(r['alphabet'][i] for i in s)+'|'+','.join(sorted(q['samples'][i]['id'] for i in bad))
SOLVERS.update({'Congruence Matrix':congruence,'Prism Matrix':prism})
def feedback(q):
 print(q['probes'][0],q['target'][:20])
 import hashlib
 for a in range(251):
  for period in range(5,11):
   bins=[C() for _ in range(period)]
   for m,c in q['probes']:
    for i in range(1,len(c)):bins[i%period][(c[i]-m[i]-a*c[i-1])%251]+=1
   k=[v.most_common(1)[0][0] for v in bins]
   errors=sum(sum(v.values())-v.most_common(1)[0][1] for v in bins)
   if errors>2:continue
   ivterm=C((c[0]-m[0]-k[0])%251 for m,c in q['probes']).most_common(1)[0][0]
   t=q['target'];b=[(t[0]-k[0]-ivterm)%251]+[(t[i]-k[i%period]-a*t[i-1])%251 for i in range(1,len(t))]
   s=bytes(b)
   if hashlib.sha256(s).hexdigest()==q['answer_sha256']:return s.decode()
def stateecho(obs):
 import hashlib,zlib
 q,r=[e['json'] for e in obs];E={};N={};tr=q['traces'];S=q['states'];A=q['input_symbols']
 for e in tr:E[e['start'],e['inputs'][0]]=e['outputs'][0]
 for s,a in itertools.product(S,A):
  rows=[e for e in tr if e['start']==s and e['inputs'][0]==a]
  N[s,a]=max(S,key=lambda t:sum(E[t,e['inputs'][1]]==e['outputs'][1] for e in rows))
 s=r['initial'];msg=''
 for b in r['encoded']:
  a=next(a for a in A if E[s,a]==b);msg+=a;s=N[s,a]
 assert s==r['terminal'] and zlib.crc32(msg.encode())==r['crc32']
 tab='\n'.join(f'{s},{a},{E[s,a]},{N[s,a]}' for s,a in itertools.product(S,A))
 return msg+'|'+hashlib.sha256(tab.encode()).hexdigest()
SOLVERS.update({'Feedback Alphabet':feedback,'State Echo':stateecho})
def mirrors(obs):
 import sympy as sp
 q,r=[e['json'] for e in obs];p=next(p for p in sp.primerange(*q['prime_interval']) if sum((a*b+c)%p!=d for a,b,c,d in q['register_tests'])==q['register_faults']);p=int(p)
 ts=q['tag_calibration']
 for (x,y),(u,v) in itertools.combinations(ts,2):
  if (u-x)%p==0:continue
  a=(v-y)*pow(u-x,-1,p)%p;b=(y-a*x)%p
  if sum((a*x+b)%p!=y for x,y in ts)==q['tag_faults']:break
 print(r['rows'][0])
 rows=[{'x':(e['tag']-b)*pow(a,-1,p)%p,'unordered_pair':e['pair']} for e in r['rows']]
 return f'{p},{a},{b}|'+twin({'modulus':p,'degree_each':r['degree'],'bad_pairs':r['corrupted_pairs'],'rows':rows})
def postfix(q):
 ops=['ADD','SUB','MUL','XOR','ROL','MIX']
 def calc(expr,mp):
  s=[]
  for v in expr:
   if isinstance(v,int):s.append(v);continue
   b=s.pop();a=s.pop();t=mp[v]
   s.append({'ADD':a+b,'SUB':a-b,'MUL':a*b,'XOR':a^b,'ROL':(a<<(b%8))|(a>>(8-b%8)),'MIX':3*a+5*b}[t]%256)
  return s[0]
 for perm in itertools.permutations(ops):
  mp=dict(zip(q['operators'],perm))
  if sum(calc(e['expression'],mp)!=e['result'] for e in q['calibration'])==q['faults']:
   return bytes(calc(e,mp) for e in q['program']).decode()+'|'+','.join(f'{k}:{v}' for k,v in sorted(mp.items()))
SOLVERS.update({'Field of Mirrors':mirrors,'Postfix Scriptorium':postfix})
def ghost(obs):
 q,a,b=[e['json'] for e in obs];perm=[max(range(8),key=lambda i:sum(t['canonical'][i]==t['sensor_b'][j] for t in q['feature_pairs'])) for j in range(8)];inv=[perm.index(i) for i in range(8)];z=q['quantum']
 g,bi=next((g,bi) for g in q['gain_options'] for bi in range(q['bias_bounds'][0],q['bias_bounds'][1]+1) if sum((g*e['level']+bi)//z*z!=e['reading'] for e in q['gain_calibration'])==q['gain_faults'])
 A=np.array([[1]+e['features'] for e in a['rows']]);B=np.array([e['reading'] for e in a['rows']]);C0=np.array([[1]+[e['features'][i] for i in inv] for e in b['rows']]);D=np.array([e['reading'] for e in b['rows']]);rng=np.random.default_rng(0)
 for _ in range(200000):
  ids=rng.choice(len(A),9,replace=False)
  try:k=np.linalg.solve(A[ids],B[ids])
  except np.linalg.LinAlgError:continue
  if not np.allclose(k,np.round(k)):continue
  k=np.round(k).astype(int);bad1=A@k!=B;bad2=(g*(C0@k)+bi)//z*z!=D
  if bad1.sum()==a['bad_count'] and bad2.sum()==b['bad_count']:
   bad=[e['id'] for r,mask in [(a,bad1),(b,bad2)] for e,v in zip(r['rows'],mask) if v]
   return '|'.join([','.join(map(str,k)),','.join(map(str,perm)),f'{g},{bi}',','.join(sorted(bad))])
def trellis(obs):
 import zlib
 q,r=[e['json'] for e in obs];rows=[]
 for e in r['training']:
  hist=0
  for i,b in enumerate(e['input']):
   x=(hist<<1)|int(b);hist=x&15;rows.append((x,e['output'][3*i:3*i+3]))
 fits=[min((sum(((x&m).bit_count()%2^p)!=int(y[j]) for x,y in rows),m,p) for m in range(1,32) for p in range(2))[1:] for j in range(3)]
 t=q['encoded'];d={0:(0,'')}
 for i in range(0,len(t),3):
  nd={}
  for h,(cost,s) in d.items():
   for b in [0,1]:
    x=h*2+b;v=(cost+sum(((x&m).bit_count()%2^p)!=int(y) for (m,p),y in zip(fits,t[i:i+3])),s+str(b))
    h2=x&15;nd[h2]=min(nd.get(h2,(10**9,'')),v)
  d=nd
 bits=d[0][1][:-q['tail_bits']];p=bytes(int(bits[i:i+8],2) for i in range(0,len(bits),8));assert zlib.crc32(p[:-4])==int.from_bytes(p[-4:],'big')
 return p[:-4].decode()+'|'+','.join(str(m) for m,p in fits)+'|'+''.join(str(p) for m,p in fits)
SOLVERS.update({'Ghost Instrument: Coupled Sensors':ghost,'Trellis Echo':trellis})
def red(q):
 print(q['jobs'][0],q['crews'][0])
 jobs=q['jobs'];opts=[]
 for i,crew in enumerate(q['crews']):
  a0=[]
  for a,b in itertools.permutations(range(len(jobs)),2):
   f1,f2=q['fees'][i][a],q['fees'][i][b]
   if f1 is None or f2 is None:continue
   j,k=jobs[a],jobs[b];tr=q['initial_travel'][i][a]
   s=max(j['earliest'],crew['ready']+tr);e=s+j['duration'];t=max(k['earliest'],e+q['transfer_time'][a][b]);u=t+k['duration']
   if e>j['latest_finish'] or u>k['latest_finish']:continue
   mask=(sum(1<<x for x in range(s,e)) if j['equipment'] else 0)|(sum(1<<x for x in range(t,u)) if k['equipment'] else 0)
   a0.append((f1+f2+q['transfer_fee'][a][b]+tr*q['travel_charge'],(a,b),(1<<a)|(1<<b),mask))
  opts.append(sorted(a0))
 best=(10**99,());p=[None]*len(opts)
 def dfs(todo,used,rig,cost):
  nonlocal best
  if not todo:best=min(best,(cost,tuple(p)));return
  ds={i:[o for o in opts[i] if not(o[2]&used or o[3]&rig)] for i in todo}
  if any(not v for v in ds.values()) or cost+sum(v[0][0] for v in ds.values())>best[0]:return
  i=min(todo,key=lambda i:len(ds[i]))
  for c,ab,m,r in ds[i]:
   p[i]=ab;dfs(todo-{i},used|m,rig|r,cost+c)
 dfs(set(range(len(opts))),0,0,0)
 return '|'.join(f'{c["id"]}:{jobs[a]["id"]}>{jobs[b]["id"]}' for c,(a,b) in zip(q['crews'],best[1]))+'|'+str(best[0])
def hamming(obs):
 import zlib
 q,r=[e['json'] for e in obs]
 def code(n):
  v=[0]*7
  for i,b in zip([2,4,5,6],f'{n:04b}'):v[i]=int(b)
  for i in [1,2,4]:v[i-1]=sum(v[j-1] for j in range(1,8) if j&i)%2
  return v
 codes=[code(n) for n in range(16)]
 fits=[min((sum((codes[n][i]^p)!=b[j] for n,b in r['training']),i,p) for i in range(7) for p in range(2))[1:] for j in range(7)]
 tags={e['tag']:e['actual_plane'] for e in r['plane_tags']};planes=[None]*7;N=q['word_count']
 for j,t in enumerate(q['planes']):planes[tags[t]]=q['bits'][j*N:(j+1)*N]
 nib=[]
 for b in zip(*planes):
  v=[0]*7
  for j,(i,p) in enumerate(fits):v[i]=int(b[j])^p
  nib.append(min(range(16),key=lambda n:sum(a!=b for a,b in zip(v,codes[n]))))
 s=bytes(a*16+b for a,b in zip(nib[::2],nib[1::2]));assert zlib.crc32(s[:-4])==int.from_bytes(s[-4:],'big')
 return s[:-4].decode()+'|'+','.join(str(i) for i,p in fits)+'|'+''.join(str(p) for i,p in fits)
SOLVERS.update({'Red Dispatch: Shared Rig':red,'Sheared Codebook':hamming})
def dendrite(q):
 d=collections.defaultdict(list)
 print(q['replicates'][0])
 for a,b,v in q['replicates']:d[tuple(sorted([a,b]))].append(v)
 pairs=sorted((C(v).most_common(1)[0][0],a,b) for (a,b),v in d.items());clusters={a:{a} for a in q['leaves']};out=[]
 for h,a,b in pairs:
  x,y=clusters[a],clusters[b]
  if x==y:continue
  z=x|y
  for k in z:clusters[k]=z
  out.append(str(h)+':'+','.join(sorted(z)))
 return ';'.join(out)
def fragment(q):
 import zlib,hashlib
 groups=collections.defaultdict(dict)
 for s in q['pages']:
  p=bytes.fromhex(s)
  if zlib.crc32(p[:-4])==int.from_bytes(p[-4:],'little'):
   groups[p[:4]][p[4]]=p[6:-4]
 frames={}
 for v in groups.values():
  s=b''.join(v[i] for i in sorted(v))
  if len(s)!=38 or zlib.crc32(s[:-4])!=int.from_bytes(s[-4:],'little') or hashlib.blake2s(s[:22],digest_size=12).digest()!=s[22:34]:continue
  frames[s[22:34]]=s
 x=bytes.fromhex(q['terminal']);out=[]
 while x!=bytes(12):
  s=frames[x];out.append(s[14:22]);x=s[2:14]
 return b''.join(out[::-1]).decode()
SOLVERS.update({'Hidden Dendrite':dendrite,'Fragment Pool':fragment})
def road(q):
 print(q['constraints'])
 import random,hashlib
 rng=random.Random(0);edges=q['constraints'];nodes={a for a,b,v in edges}|{b for a,b,v in edges}
 for _ in range(20000):
  adj=collections.defaultdict(list); es=edges.copy();rng.shuffle(es)
  for a,b,v in es:adj[a].append((b,v));adj[b].append((a,-v))
  p={rng.choice(sorted(nodes)):0};queue=list(p)
  for a in queue:
   for b,v in adj[a]:
    if b not in p:p[b]=p[a]+v;queue.append(b)
  if sum(p[b]-p[a]!=v for a,b,v in edges)==6:
   for rev in (False,True):
    s=','.join(sorted(p,key=p.get,reverse=rev))
    if hashlib.sha256(s.encode()).hexdigest()==q['answer_sha256']:return s
def film(q):
 a=[]
 for y,p,m in sorted(q['rows']):
  if y%2:p=p[::-1]
  a.extend(v^m^17 for v in p)
 return ''.join(q['alphabet'][a[i]] for i in q['indices'])
SOLVERS.update({'Signed Road Register':road,'Serpentine Film':film})
def interaction(q):
 rng=np.random.default_rng(0);A=np.array([[1]+e['features'] for e in q['rows']]);B=np.array([e["output"] for e in q['rows']])
 for i,j in itertools.combinations(range(6),2):
  X=np.column_stack([A,A[:,i+1]*A[:,j+1]])
  for _ in range(300):
   ids=rng.choice(len(A),8,replace=False)
   try:v=np.linalg.solve(X[ids],B[ids])
   except np.linalg.LinAlgError:continue
   if not np.allclose(v,np.round(v)):continue
   v=np.round(v).astype(int);bad=np.where(X@v!=B)[0]
   if len(bad)==q['corrupt_rows']:return f'{i},{j}|'+','.join(map(str,v))+'|'+','.join(sorted(q['rows'][i]['id'] for i in bad))
def relative(obs):
 q,r=[e['json'] for e in obs];groups=collections.defaultdict(list)
 for e in r['ties']:groups[e['a'],e['b']].append(e)
 fits={'F0':(tuple(range(3)),np.ones(3,dtype=int),np.zeros(3,dtype=int))}
 def trans(f,p):
  ax,s,t=fits[f];return np.array(p)[...,list(ax)]*s+t
 while len(fits)<len(r['frames']):
  for (a,b),rows in groups.items():
   if (a in fits)==(b in fits):continue
   if a in fits:G=trans(a,[e['a_local'] for e in rows]);L=np.array([e['b_local'] for e in rows]);f=b
   else:G=trans(b,[e['b_local'] for e in rows]);L=np.array([e['a_local'] for e in rows]);f=a
   done=False
   for ax in itertools.permutations(range(3)):
    for signs in itertools.product([1,-1],repeat=3):
     for s in r['scales']:
      S=np.array(signs)*s;t,n=C(map(tuple,G-L[:,ax]*S)).most_common(1)[0]
      if n==r['genuine_per_pair']:fits[f]=(ax,S,np.array(t));done=True;break
     if done:break
    if done:break
 bad=[e['id'] for e in r['ties'] if not np.array_equal(trans(e['a'],e['a_local']),trans(e['b'],e['b_local']))]
 P=np.array([trans(e['frame'],e['local']) for e in q['stations']]);D=np.array([e['squared_range'] for e in q['stations']])
 for ids in itertools.combinations(range(len(P)),4):
  a=ids[0];b=list(ids[1:]);X=2*(P[b]-P[a]);Y=D[a]-D[b]+(P[b]**2).sum(axis=1)-(P[a]**2).sum()
  try:v=np.linalg.solve(X,Y)
  except np.linalg.LinAlgError:continue
  if not np.allclose(v,np.round(v)):continue
  v=np.round(v).astype(int);bad2=np.where(((P-v)**2).sum(axis=1)!=D)[0]
  if len(P)-len(bad2)==q['genuine_ranges']:return ','.join(map(str,v))+'|'+','.join(sorted(bad))+'|'+','.join(sorted(q['stations'][i]['id'] for i in bad2))
SOLVERS.update({'Interaction Ghost':interaction,'Relative Datum':relative})
def choir(obs):
 import wave,io,base64,zlib
 def audio(e):
  w=wave.open(io.BytesIO(base64.b64decode(e['base64'])));a=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float).reshape(-1,2);return a[:,0]-a[:,1],w.getframerate()
 pilot,fs=audio(obs[0]);q=obs[1]['json'];a,fs=audio(obs[2])
 idx=np.where(pilot!=0)[0];g=np.where(np.diff(idx)>10)[0][0];dur=[int(idx[g]-idx[0]+1),int(idx[-1]-idx[g+1]+1)];scale=dur[0]/q['nominal_pilot_samples'][0]
 freq=np.array(q['low_nominal_hz']+q['high_nominal_hz'])/scale;alpha=q['alphabet'];cnt=len(q['sync'])+q['payload_symbols']+7
 starts=np.where(a!=0)[0];start=int(starts[0])
 for t0 in range(max(0,start-3),start+4):
  for first in range(2):
   pos=t0;s=''
   for i in range(cnt):
    l=dur[(i+first)%2];v=a[pos:pos+l];pos+=l
    powers=abs(np.exp(-2j*np.pi*freq[:,None]*np.arange(len(v))/fs)@v)
    s+=alpha[int(np.argmax(powers[:4]))*8+int(np.argmax(powers[4:]))]
   if s.startswith(q['sync']):
    msg=s[len(q['sync']):-7];crc=0
    for c in s[-7:]:crc=crc*32+alpha.index(c)
    if zlib.crc32(msg.encode())==crc:return msg
def carved(q):
 import base64,hashlib,zlib
 a=base64.b64decode(q['image']);frames={};marker=bytes.fromhex('9d5352')
 i=0
 while (i:=a.find(marker,i))>=0:
  p=i+3;n=a[p+22];s=a[p:p+23+n+16+4];i+=1
  if len(s)<23+n+20:continue
  if hashlib.sha256(s[:-20]).digest()[:16]!=s[-20:-4] or zlib.crc32(s[:-4])!=int.from_bytes(s[-4:],'big'):continue
  frames[s[-20:-4]]=s
 x=bytes.fromhex(q['terminal']);out=[]
 while x!=bytes(16):
  s=frames[x];out.append(s[23:-20]);x=s[6:22]
 return b''.join(out[::-1]).decode()
SOLVERS.update({'Phantom Choir: Detuned Pilot':choir,'Carved Record Trail':carved})
def factory(q):
 jobs=q['jobs'];M=q['machines'];n=len(jobs);best=(10**9,());seen=set()
 def dfs(pos,JR,MR,path):
  nonlocal best
  lb=max(max(JR[i]+sum(t for m,t in jobs[i][pos[i]:]) for i in range(n)),max(MR[m]+sum(t for i in range(n) for k,t in jobs[i][pos[i]:] if k==m) for m in range(M)))
  if lb>best[0] or (lb==best[0] and path>best[1][:len(path)]):return
  if all(x==3 for x in pos):best=min(best,(max(JR),path));return
  st=(pos,JR,MR)
  if st in seen:return
  seen.add(st)
  for i in range(n):
   if pos[i]==3:continue
   m,t=jobs[i][pos[i]];end=max(JR[i],MR[m])+t
   p=list(pos);j=list(JR);r=list(MR);p[i]+=1;j[i]=r[m]=end
   dfs(tuple(p),tuple(j),tuple(r),path+(i,))
 dfs((0,)*n,(0,)*n,(0,)*M,())
 return str(best[0])+'|'+','.join(map(str,best[1]))
def delta(q):
 import zlib
 groups=collections.defaultdict(list)
 for seq,k,p,s,crc in q['rows']:groups[seq].append((k,p,s,crc))
 out=[]
 for seq,rows in sorted(groups.items()):
  # decode replicas; reconstruct majority or try cartesian combinations of stored bytes
  k,p,_,crc=rows[0]
  opts=[list(C(r[2][j] for r in rows)) for j in range(8)]
  for s in itertools.product(*opts):
   v=p;msg=[]
   for b in s:v=v^k^b;msg.append(v)
   msg=bytes(msg)
   if zlib.crc32(msg)==crc:out.append(msg);break
 return b''.join(out).decode()
SOLVERS.update({'Factory Interlock':factory,'Redundant Delta Log':delta})
def itinerary(q):
 W=q['costs'];n=len(W);r=[0]*n
 for a,b in q['precedence']:r[b]|=1<<a
 @functools.lru_cache(None)
 def dp(m,k):
  if k==n-1:return (0,()) if m==(1<<n)-1 else (10**9,())
  return min(((c+v,(i,)+p) for i,c in enumerate(W[k]) if c is not None and not m>>i&1 and r[i]&m==r[i] for v,p in [dp(m|1<<i,i)]),default=(10**9,()))
 c,p=dp(1,0);return str(c)+'|'+','.join(map(str,(0,)+p))
SOLVERS.update({'Sequence Alignment':wrap(old.align),'Single-Pass Itinerary':itinerary})
def causal(q):
 import zlib
 print(q['groups'])
 opts=[]
 for g in q['groups']:
  ns=sorted(g['members']);a=g['slot_sum'];b=g['weighted'];O=[]
  for x,y in itertools.permutations(range(24),2):
   # z+w=a-x-y, 3z+4w=b-x-2y
   w=b-x-2*y-3*(a-x-y);z=a-x-y-w
   if not(0<=w<24 and 0<=z<24 and len({x,y,z,w})==4):continue
   p=dict(zip(ns,[x,y,z,w]))
   if any(p[u]>=p[v] for u,v in q['precedence'] if u in p and v in p):continue
   O.append(p)
  opts.append(O)
 def dfs(i,p,used):
  if i==len(opts):
   s=','.join(sorted(p,key=p.get))
   return s if zlib.crc32(s.encode())==q['order_crc32'] else None
  for a in opts[i]:
   if used&set(a.values()):continue
   t=p|a
   if any(t[u]>=t[v] for u,v in q['precedence'] if u in t and v in t):continue
   r=dfs(i+1,t,used|set(a.values()))
   if r:return r
 return dfs(0,{},set())
def bitbus(q):
 fits=[min((sum(((a>>i&1)^p)!=(b>>j&1) for a,b in q['probes']),i,p) for i in range(32) for p in range(2))[1:] for j in range(32)]
 return b''.join(sum(((b>>j&1)^p)<<i for j,(i,p) in enumerate(fits)).to_bytes(4,'little') for b in q['target']).decode()
SOLVERS.update({'Causal Order':causal,'Rotated Bit Bus':bitbus})
def column(q):
 print(q['probes'][:3],q['target'])
 for perm in itertools.permutations(range(7)):
  mp={};inv={};ok=True
  for a,b in q['probes']:
   for i in range(0,len(a),7):
    for j,k in enumerate(perm):
     x,y=a[i+k],b[i+j]
     if (x in mp and mp[x]!=y) or (y in inv and inv[y]!=x):ok=False;break
     mp[x]=y;inv[y]=x
    if not ok:break
   if not ok:break
  if ok:
   s=q['target'];out=[]
   for i in range(0,len(s),7):
    a=['']*7
    for j,k in enumerate(perm):a[k]=inv[s[i+j]]
    out.extend(a)
   return ''.join(out)[:q['length']]
def textile(obs):
 import base64,zlib,hashlib
 q,r=[e['json'] for e in obs[:2]];init=[C(e['observations']).most_common(1)[0][0] for e in sorted(r['witnesses'],key=lambda e:e['index'])];parts=collections.defaultdict(list)
 for e in obs[2:]:
  b=base64.b64decode(e['base64']);crc=int.from_bytes(b[:4],'big');n=int.from_bytes(b[4:6],'big');parent=b[6];mtf=init.copy();s=[];valid=True
  for cnt,k in zip(b[7::2],b[8::2]):
   if not cnt or k>=len(mtf):valid=False;break
   a=mtf.pop(k);mtf.insert(0,a);s.extend([a]*cnt) # repeated same index must update each time! 
   if cnt>1 and k!=0:
    # undo repeated a and simulate subsequent pulls
    del s[-(cnt-1):]
    for _ in range(cnt-1):a=mtf.pop(k);mtf.insert(0,a);s.append(a)
  if not valid or len(s)!=n:continue
  table=[b'']*n
  for _ in range(n):table=sorted(bytes([c])+t for c,t in zip(s,table))
  for t in table:
   if zlib.crc32(t)==crc and t[2:3]==b'|':
    try:i=int(t[:2])
    except:continue
    parts[i].append((t[3:],parent,crc));break
 def dfs(i,prev,msg):
  if i==q['parts']:
   if prev==q['terminal_crc32'] and hashlib.sha256(msg).hexdigest()==q['archive_sha256']:return msg.decode()
   return
  for part,parent,crc in set(parts[i]):
   if parent==prev%256:
    v=dfs(i+1,crc,msg+part)
    if v:return v
 return dfs(0,0,b'')
SOLVERS.update({'Column Cipher':column,'Textile Codec':textile})
def networkprojection(q):
 print(q['probe_tests'][0],q['label_calibration'][0])
 perm=[max(range(len(q['nodes'])),key=lambda j:sum(a[j]==b[i] for a,b in q['label_calibration'])) for i in range(len(q['nodes']))]
 A=np.array([e['probe'] for e in q['probe_tests']]);B=np.array([e['measured'] for e in q['probe_tests']]);rng=np.random.default_rng(0);n=A.shape[1]
 edges=[]
 for k,i in enumerate(perm):
  for _ in range(10000):
   ids=rng.choice(len(A),n,replace=False)
   try:v=np.linalg.solve(A[ids],B[ids,k])
   except np.linalg.LinAlgError:continue
   if not np.allclose(v,np.round(v)):continue
   v=np.round(v).astype(int)
   if all(x in (0,1) for x in v) and sum(A@v!=B[:,k])<=q['max_corrupt_per_channel']:
    edges.extend(f'{q["nodes"][i]}>{q["nodes"][j]}' for j,x in enumerate(v) if x and i<j);break
 return ','.join(sorted(edges))+'|'+','.join(map(str,perm))
def nonlinear(q):
 import random,zlib
 masks=[0]+[1<<i for i in range(8)]+[(1<<i)|(1<<j) for i,j in itertools.combinations(range(8),2)]
 def f(x):return sum(1<<i for i,m in enumerate(masks) if x&m==m)
 rows=[(f(x),y) for x,y in q['examples']];rng=random.Random(0);cs=[]
 for b in range(8):
  best=(10**9,0)
  for _ in range(5000):
   piv={}
   for x,y in rng.sample(rows,len(masks)+4):
    y=y>>b&1
    while x:
     i=x.bit_length()-1
     if i not in piv:piv[i]=x,y;break
     a,v=piv[i];x^=a;y^=v
   if len(piv)!=len(masks):continue
   k=0
   for i,(a,v) in sorted(piv.items()):
    if (a&k).bit_count()%2!=v:k|=1<<i
   errors=sum((x&k).bit_count()%2!=(y>>b&1) for x,y in rows)
   if errors<best[0]:best=(errors,k)
   if errors<=4:break
  cs.append(best[1])
 P=bytes(sum(((f(x)&k).bit_count()%2)<<b for b,k in enumerate(cs)) for x in range(256))
 msg=bytes(P.index(y) for y in q['ciphertext']);assert zlib.crc32(msg)==q['crc32']
 return msg.decode()+'|'+P.hex()
SOLVERS.update({'Network Projection':networkprojection,'Nonlinear Parity':nonlinear})
def statebus(q):
 mp={(s,o):(a,t) for s,a,o,t in q['probes']};s=0;msg=[]
 for o in q['target']:
  a,s=mp[s,o];msg.append(str(a))
 return ''.join(msg)
SOLVERS.update({'State Bus':statebus,'Matching Vault':lambda obs:old.registers({'evidence':obs})})
def triangular(q):
 w=q['width'];fits=[]
 for i in range(w):
  for a,b in (itertools.combinations(range(i),2) if i>=2 else [(None,None)]):
   A=[[1]+[x>>j&1 for j in range(i)] for x,y in q['probes']]
   B=[(x>>i&1)^(y>>i&1)^((x>>a&1)&(x>>b&1) if a is not None else 0) for x,y in q['probes']]
   try:v=modsolve(A,B,2)
   except ValueError:continue
   if all(sum(a*b for a,b in zip(row,v))%2==b for row,b in zip(A,B)):fits.append((a,b,v));break
 def inv(y):
  x=0
  for i,(a,b,v) in enumerate(fits):
   bit=(y>>i&1)^v[0]^sum(v[j+1]*(x>>j&1) for j in range(i))%2^((x>>a&1)&(x>>b&1) if a is not None else 0)
   x|=bit<<i
  return x
 print(q['packing'])
 return b''.join(inv(y).to_bytes(w//8,'little') for y in q['target']).decode()
def loom(q):
 print(q['calibration'][0],q['exported_terminal'])
def triangular(q):
 w=q['width'];rows=q['probes'];cols=[sum((x>>j&1)<<i for i,(x,y) in enumerate(rows)) for j in range(w)];target=[sum(((x^y)>>j&1)<<i for i,(x,y) in enumerate(rows)) for j in range(w)];fits=[];basis={}
 def reduce(v):
  k=0
  for i,(a,b) in sorted(basis.items(),reverse=True):
   if v>>i&1:v^=a;k^=b
  return v,k
 def add(v,k):
  v,t=reduce(v);k^=t
  if v:basis[v.bit_length()-1]=v,k
 add((1<<len(rows))-1,1)
 for j in range(w):
  cand=itertools.combinations(range(j),2) if j>=2 else [(None,None)]
  for a,b in cand:
   v,k=reduce(target[j]^(cols[a]&cols[b] if a is not None else 0))
   if v==0:fits.append((a,b,k));break
  add(cols[j],1<<(j+1))
 def inv(y):
  x=0
  for j,(a,b,k) in enumerate(fits):
   bit=(y>>j&1)^(((x<<1|1)&k).bit_count()%2)^((x>>a&1)&(x>>b&1) if a is not None else 0);x|=bit<<j
  return x
 return b''.join(inv(y).to_bytes(w//8,'little') for y in q['target']).rstrip(b'\0').decode()
def loom(q):
 w=q['width'];mask=(1<<w)-1
 def rot(x,k):k%=w;return ((x<<k)|(x>>(w-k)))&mask
 def fun(x,r):
  L=rot(x,1);R=rot(x,-1);out=0
  for i in range(8):
   if r>>i&1:out|=(L if i&4 else ~L)&(x if i&2 else ~x)&(R if i&1 else ~R)
  return out&mask
 for r in range(256):
  a,b=q['calibration'][0]['initial']
  for _ in range(q['calibration'][0]['steps']):a,b=b,a^fun(b,r)
  for k in range(w):
   if [rot(a,k),rot(b,k)]!=q['calibration'][0]['exported']:continue
   ok=True
   for e in q['calibration'][1:]:
    a,b=e['initial']
    for _ in range(e['steps']):a,b=b,a^fun(b,r)
    if [rot(a,k),rot(b,k)]!=e['exported']:ok=False;break
   if ok:
    a,b=[rot(v,-k) for v in q['exported_terminal']]
    for _ in range(q['main_steps']):a,b=b^fun(a,r),a
    return f'{r},{k},{a},{b}'
SOLVERS.update({'Triangular Function':triangular,'Reversible Loom':loom})
def quiet(obs):
 import base64,zlib
 a=np.frombuffer(base64.b64decode(obs[0]['base64']),'<i2').astype(int);pilot=np.frombuffer(base64.b64decode(obs[1]['base64']),'<i2');q=obs[2]['json']
 runs=np.diff(np.r_[0,np.where(np.diff(pilot)!=0)[0]+1,len(pilot)]);base=min(runs);p=np.where(runs>base)[0][0]+1
 n=len(q['sync'])+q['payload_bytes']*2*7;chips=n*31;lengths=np.full(chips,base);lengths[p-1::p]+=1;off=np.r_[0,np.cumsum(lengths)]
 signs=np.array([1 if b=='1' else -1 for b in q['sync']]);scores=[]
 for j,code in enumerate(q['chip_candidates']):
  template=np.repeat((signs[:,None]*code).ravel(),lengths[:len(signs)*31]); corr=np.correlate(a[:q['start_interval'][1]+len(template)+1],template,'valid')
  for i,v in enumerate(corr):scores.append((abs(v),i,j,np.sign(v)))
 def decode(bits):
  def code(n):
   v=[0]*7
   for i,b in zip([2,4,5,6],f'{n:04b}'):v[i]=int(b)
   for i in [1,2,4]:v[i-1]=sum(v[j-1] for j in range(1,8) if i&j)%2
   return v
  codes=np.array([code(i) for i in range(16)])
  words=bits.reshape(7,-1).T;nibs=[int(np.argmin((codes!=w).sum(axis=1))) for w in words]
  return bytes(x*16+y for x,y in zip(nibs[::2],nibs[1::2]))
 cs=np.r_[0,np.cumsum(a)]
 for score,i,j,pol in sorted(scores,reverse=True)[:100]:
  if i+off[-1]>len(a):continue
  v=cs[i+off[1:]]-cs[i+off[:-1]]
  b=(v.reshape(-1,31)@q['chip_candidates'][j]*pol>0).astype(int)
  msg=decode(b[len(signs):])
  if zlib.crc32(msg[:-4])==int.from_bytes(msg[-4:],'big'):return msg[:-4].decode()
def adjacent(q):
 inv={a:b for _,b,a in q['probes']}
 return ','.join(str(inv[x]) for x in q['target'])
SOLVERS.update({'Quiet Carrier: Overlapping Frames':quiet,'Adjacent Powers':adjacent})
def erasure(q):
 print(q['lane_calibration'],q['packets'][0])
 p=q['p'];lanes=dict(q['lane_calibration']);groups=collections.defaultdict(list)
 for i,j,v in q['packets']:groups[i].append((lanes[j],v))
 return bytes(c for _,rows in sorted(groups.items()) for c in modsolve([[pow(x,i,p) for i in range(6)] for x,v in rows],[v for x,v in rows],p)).decode()
SOLVERS.update({'Balanced Severance':wrap(old.partition),'Anonymous Erasure Rows':erasure})
def logbook(obs):
 import hashlib
 a,h,b=[e['json'] for e in obs];print(h['clock_calibration'])
 offs={m:C(e['trusted']-e['raw'] for e in h['clock_calibration'] if e['medium']==m).most_common(1)[0][0] for m in ['amber','obsidian']}
 valid={}
 for e in h['headers']:
  A=[v['fragment'] for v in a['fragments'] if abs(v['raw_time']+offs['amber']-e['time'])<=2];B=[v['fragment'] for v in b['fragments'] if abs(v['raw_time']+offs['obsidian']-e['time'])<=2]
  for x,y in itertools.product(A,B):
   s=x+y;t=f'{e["id"]}|{e["sequence"]}|{e["time"]}|{s}|{e["parent"]}'
   if hashlib.sha256(t.encode()).hexdigest()==e['digest']:valid[e['digest']]=(e,s)
 x=h['terminal'];out=[]
 while x!=h['genesis']:
  e,s=valid[x];out.append((e['id'],s));x=e['parent']
 out=out[::-1];return ','.join(k for k,s in out)+'|'+hashlib.sha256(''.join(s for k,s in out).encode()).hexdigest()
def composite(q):
 import random
 rng=random.Random(0);p=q['p'];A=np.array([x+[1] for x,y in q['probes']]);B=np.array([y for x,y in q['probes']]);n=B.shape[1]
 for _ in range(1000):
  ids=rng.sample(range(len(A)),n+1)
  try:F=np.array([modsolve(A[ids],B[ids,i],p) for i in range(n)]).T
  except ValueError:continue
  if sum((A@F%p!=B).any(axis=1))==5:break
 return bytes(x for y in q['target'] for x in modsolve(F[:-1].T,(np.array(y)-F[-1])%p,p)).rstrip(b'\0').decode()
SOLVERS.update({'Last Logbook: Anonymous Media':logbook,'Composite Register':composite})
def residuemirror(q):
 rows=[]
 for p,s,t,a,b,c,d in q['rows']:
  v=next(v for v in range(p) if (v*(s-v))%p==t and (a*v*v+b*v)%p==c and (v**3+3*v+5)%p==d);rows.append((p,v))
 M=math.prod(p for p,v in rows);return str(sum(v*(M//p)*pow(M//p,-1,p) for p,v in rows)%M)
def grammar(q):
 nouns={};verbs={}
 for e in q['examples']:
  words=e['utterance'].split();s,o=next(w for w in words if w.startswith('qu')),next(w for w in words if w.startswith('za'));v=next(w for w in words if w not in (s,o))
  g=e['gloss']
  for w,n,num in [(s,g[0],g[1]),(o,g[3],g[4])]:
   if n!='?':nouns[w[2:]]=(n,num)
  if g[2]!='?':verbs[v[:-2]]=g[2]
 out=[]
 for s in q['queries']:
  words=s.split();sub,obj=next(w for w in words if w.startswith('qu')),next(w for w in words if w.startswith('za'));v=next(w for w in words if w not in (sub,obj))
  if sub[2:] not in nouns or obj[2:] not in nouns:print('missing noun',sub,obj);continue
  a,b=nouns[sub[2:]];d,e=nouns[obj[2:]];out.append('-'.join([a,b,verbs[v[:-2]],d,e,{'um':'present','ak':'past','es':'future'}[v[-2:]]]))
 return '|'.join(out)
SOLVERS.update({'Residue Mirror':residuemirror,'Sable Grammar: Fractured Dialects':grammar})
def bloom(obs):
 q,r=[e['json'] for e in obs];k=r['k'];n=r['length'];anchor=r['anchor'];rev=lambda s:s.translate(str.maketrans('ACGT','TGCA'))[::-1];canon=lambda s:min(s,rev(s))
 cnt={s:round(v/r['nominal_depth']) for s,v in C(canon(s) for s in r['reads']).items() if round(v/r['nominal_depth'])>0}
 adj=collections.defaultdict(list)
 for s in cnt:
  for t in set([s,rev(s)]):adj[t[:-1]].append(t)
 print(n,k,anchor,len(cnt),sum(cnt.values()),q['bridges'][:1])
 def check(s):
  t=s+s
  for e in q['bridges']:
   l,a,d=e['left'],e['right'],e['start_distance']
   if not any(t[i:i+k]==l and t[i+d:i+d+k]==a or t[i:i+k]==rev(a) and t[i+d:i+d+k]==rev(l) for i in range(n)):return False
  return True
 cnt[canon(anchor)]-=1
 def dfs(s,j):
  if j==n:
   if s[-(k-1):]==anchor[:k-1] and check(s[:n]):return s[:n]
   return
  for t in adj[s[-(k-1):]]:
   c=canon(t)
   if cnt[c]:
    cnt[c]-=1;v=dfs(s+t[-1],j+1);cnt[c]+=1
    if v:return v
 return dfs(anchor,1)
def pendulum(q):
 impulses=q['impulses'];N=len(impulses);read=q['readings']
 for d in range(q['divisors'][0],q['divisors'][1]+1):
  for vf in range(q['final_velocity_bounds'][0],q['final_velocity_bounds'][1]+1):
   x=q['final_position'];v=vf;pos=[x]
   for f in impulses[::-1]:
    x-=v;v=v-f+x//d;pos.append(x)
   if not(q['initial_x_bounds'][0]<=x<=q['initial_x_bounds'][1] and q['initial_v_bounds'][0]<=v<=q['initial_v_bounds'][1]):continue
   pos=pos[::-1]
   for k in range(q['clock_shifts'][0],q['clock_shifts'][1]+1):
    for g in q['gain_options']:
     # index after update, convention tick zero vs one
     for delta in (1,0):
      vals=[e['sensor']-g*pos[e['tick']+k+delta] for e in read]
      b,num=C(vals).most_common(1)[0]
      if num==len(read)-q['corrupt_count'] and q['bias_bounds'][0]<=b<=q['bias_bounds'][1]:
       return ','.join(map(str,[x,v,d,vf,k,g,b]))+'|'+','.join(map(str,sorted(e['tick'] for e,t in zip(read,vals) if t!=b)))
SOLVERS.update({'Circular Bloom: Repeated Islands':bloom,'Black Pendulum: Phantom Clock':pendulum})
def radix(q):
 bases=q['bases']
 def digs(n):
  a=[]
  for b in bases:a.append(n%b);n//=b
  return a
 rows=[(digs(x),y) for x,y in q['probes']];perm=[next(i for i in range(len(bases)) if all(a[i]==b[j] for a,b in rows)) for j in range(len(bases))]
 vals=[0]*len(bases)
 for i,v in zip(perm,q['target']):vals[i]=v
 x=0
 for b,v in reversed(list(zip(bases,vals))):x=x*b+v
 return str(x)
def subset(q):
 import hashlib
 w=q['weights'];n=len(w);k=n//2;d=collections.defaultdict(list)
 def subsets(start,end):
  for m in range(1<<(end-start)):
   p=tuple(i for i in range(start,end) if m>>(i-start)&1)
   yield (len(p),sum(w[i] for i in p),sum((i+1)**3 for i in p)),p
 for t,p in subsets(0,k):d[t].append(p)
 for (a,b,c),p in subsets(k,n):
  for v in d.get((15-a,q['sum']-b,q['check']-c),[]):
   s=','.join(map(str,v+p))
   if hashlib.sha256(s.encode()).hexdigest()==q['answer_sha256']:return s
SOLVERS.update({'Mixed Radix':radix,'Subset Transcript':subset})
def stripe(obs):
 import base64,struct,zlib
 q=obs[0]['json'];p=q['field'];g=collections.defaultdict(list);bad=[];out=[]
 for e in obs[1:]:
  b=base64.b64decode(e['base64']);g[b[:10]].append((e['name'].split('/')[-1].split('.')[0],b[10],struct.unpack('>20H',b[11:])))
 for rows in g.values():
  c=bw([(x,v[0]) for _,x,v in rows],p,q['degree'],q['corrupt_per_group'])
  clean=[]
  for k,x,v in rows:
   if sum(a*pow(x,i,p) for i,a in enumerate(c))%p==v[0]:clean.append((x,v))
   else:bad.append(k)
  A=[[pow(x,i,p) for i in range(q['degree']+1)] for x,v in clean]
  F=np.array([modsolve(A,[v[j] for x,v in clean],p) for j in range(20)]).T
  s=bytes(F.ravel().tolist());i,l=s[:2];assert zlib.crc32(s[:2+l])==int.from_bytes(s[2+l:6+l],'big');out.append((i,s[2:2+l]))
 return b''.join(s for i,s in sorted(out)).decode()+'|'+','.join(sorted(bad))
SOLVERS.update({'Trajectory Forge':wrap(old.track),'Stripe Morgue':stripe})
def projective(q):
 p=q['p'];rows=q['probes'];print(rows[:5])
 A=[]
 for x,y in rows:
  A.append(([x,1,-y*x,-y] if x!=p else [1,0,-y,0]) if y!=p else ([0,0,x,1] if x!=p else [0,0,1,0]))
 import random
 rng=random.Random(0)
 for _ in range(1000):
  ix=rng.sample(range(len(A)),3)
  for j in range(4):
   try:v=modsolve([[A[i][k] for k in range(4) if k!=j] for i in ix],[-A[i][j] for i in ix],p)
   except ValueError:continue
   v.insert(j,1);a,b,c,d=v
   if sum(sum(x*y for x,y in zip(row,v))%p!=0 for row in A)==9 and (a*d-b*c)%p:
    return bytes((b-y*d)*pow(y*c-a,-1,p)%p if y!=p else -d*pow(c,-1,p)%p for y in q['target']).decode()
def binary(q):
 import random
 n=q['width'];rows=[(x|1<<n,y) for x,y in q['traces']];rng=random.Random(0);cs=[]
 for b in range(n):
  for _ in range(20000):
   piv={}
   for x,y in rng.sample(rows,n+4):
    y=y>>b&1
    while x:
     i=x.bit_length()-1
     if i not in piv:piv[i]=x,y;break
     a,v=piv[i];x^=a;y^=v
   if len(piv)!=n+1:continue
   k=0
   for i,(a,v) in sorted(piv.items()):
    if (a&k).bit_count()%2!=v:k|=1<<i
   if sum((x&k).bit_count()%2!=(y>>b&1) for x,y in rows)<=q['max_faults_per_output_bit']:cs.append(k);break
 A=[[k>>i&1 for i in range(n)] for k in cs];out=[]
 for y in q['capture']:
  v=modsolve(A,[(y>>i&1)^(k>>n&1) for i,k in enumerate(cs)],2)
  out.append(f'{sum(t<<i for i,t in enumerate(v)):05x}')
 return ','.join(out)
SOLVERS.update({'Projective Alphabet':projective,'Binary Lattice':binary})
def spectrumcard(obs):
 import wave,base64,io,zlib
 def read(e):
  w=wave.open(io.BytesIO(base64.b64decode(e['base64'])));return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float),w.getframerate()
 a,fs=read(obs[0]);q=obs[1]['json'];train,fs=read(obs[2]);n=len(train)//len(q['training_symbols']);scale=n/q['nominal_training_samples'];freq=np.array(q['nominal_frequency_candidates'])
 def pair(v):
  amp=abs(np.exp(-2j*np.pi*(freq/scale)[:,None]*np.arange(len(v))/fs)@v);return tuple(sorted(freq[np.argsort(amp)[-2:]]))
 code={pair(train[i*n:(i+1)*n]):c for i,c in enumerate(q['training_symbols'])}
 N=len(q['sync'])+q['payload_symbols']+7;idx=np.where(a!=0)[0];start=idx[0];end=idx[-1]+1
 for delta in q['actual_duration_delta_candidates']:
  for first in range(2):
   for short in range(n-100,n+101):
    lens=[short+delta*((i+first)%2) for i in range(N)]
    if abs(sum(lens)-(end-start))>4:continue
    for i0 in range(start-2,start+3):
     pos=i0;s=''
     for l in lens:
      c=code.get(pair(a[pos:pos+l]),'?');s+=c;pos+=l
      if len(s)<=len(q['sync']) and not q['sync'].startswith(s):break
     if len(s)==N and '?' not in s:
      msg=s[len(q['sync']):-7];crc=0
      for c in s[-7:]:crc=crc*32+q['alphabet'].index(c)
      if zlib.crc32(msg.encode())==crc:
       inv={c:p for p,c in code.items()};return msg+'|'+','.join(f'{inv[c][0]}/{inv[c][1]}' for c in q['alphabet'])
def quadrature(q):
 N=q['block_samples'];bins=q['bins']
 def decode(a):
  f=abs(np.fft.rfft(a));power=f[bins];return tuple(b for b,v in zip(bins,power) if v>max(power)*0.25)
 mp={decode(q['pilot'][i*N:(i+1)*N]):c for i,c in enumerate(q['alphabet'])}
 return ''.join(mp[decode(q['target'][i:i+N])] for i in range(0,len(q['target']),N))
SOLVERS.update({'Spectrum Card':spectrumcard,'Quadrature Watermark':quadrature})
def feedbackcell(q):
 p=q['p'];print(q['probes'][:3])
 a,b=modsolve([r[:2] for r in q['probes']],[r[2] for r in q['probes']],p);v=q['terminal']
 for x in q['inputs'][::-1]:v=(v-b*x)*pow(a,-1,p)%p
 return str(v)
def nonogram(q):
 n=q['size'];print(q['rows'][:2]);print(q['diagonals'])
 def line(e):
  runs=e['runs'];miss=[i for i,v in enumerate(runs) if v is None];total=e['total']-sum(v or 0 for v in runs)
  variants=[]
  for p in itertools.product(range(1,total+1),repeat=len(miss)):
   if sum(p)!=total:continue
   r=runs.copy()
   for i,v in zip(miss,p):r[i]=v
   variants.append(r)
  out=set()
  for r in variants:
   def gen(i,pos,mask):
    if i==len(r):out.add(mask);return
    end=n-sum(r[i:])-(len(r)-i-1)
    for start in range(pos,end+1):gen(i+1,start+r[i]+1,mask|((1<<r[i])-1)<<start)
   gen(0,0,0)
  return out
 D=[line(e) for e in q['rows']+q['columns']]
 mask=(1<<n)-1
 def dfs(d):
  while True:
   change=False
   for i in range(2*n):
    if not d[i]:return
    a=mask;b=0
    for v in d[i]:a&=v;b|=v
    for j in range(n):
     if (a>>j&1) or not(b>>j&1):
      ix=j+n if i<n else j;k=i%n;bit=a>>j&1
      if any((v>>k&1)!=bit for v in d[ix]):
       d[ix]={v for v in d[ix] if (v>>k&1)==bit};change=True
       if not d[ix]:return
   if not change:break
  if all(len(v)==1 for v in d):
   a=[next(iter(v)) for v in d[:n]]
   if [sum((a[y]>>x&1) for y in range(i*n//2,(i+1)*n//2) for x in range(j*n//2,(j+1)*n//2)) for i,j in itertools.product(range(2),repeat=2)]!=q['quadrants']:return
   if [sum(a[i]>>i&1 for i in range(n)),sum(a[i]>>(n-1-i)&1 for i in range(n))]!=q['diagonals']:return
   return ''.join(str(v>>i&1) for v in a for i in range(n))
  i=min((i for i in range(2*n) if len(d[i])>1),key=lambda i:len(d[i]))
  for v in d[i]:
   b=d.copy();b[i]={v};s=dfs(b)
   if s:return s
 return dfs(D)
SOLVERS.update({'Feedback Cell':feedbackcell,'Ivory Mosaic: Missing Runs':nonogram})
def copper(obs):
 q,r,s=[e['json'] for e in obs]
 bal=q['opening'].copy();offset={t:collections.Counter(x['raw']-x['trusted'] for x in r['clock_calibration'] if x['terminal']==t).most_common(1)[0][0] for t in {x['terminal'] for x in r['clock_calibration']}}
 def cv(a,rate):
  n,d=r['rates'][rate];return (2*n*a+d)//(2*d)
 def uniq(a):return {x['id']:x for x in a}.values()
 P=collections.defaultdict(list);C=collections.defaultdict(list)
 for x in uniq(s['events']):P[x['terminal'],x['auth'],x['rate'],cv(x['minor'],x['rate'])].append(x)
 for x in uniq(r['credits']):C[x['terminal'],x['auth'],x['rate'],x['settled_minor']].append(x)
 matched={}
 for k,p in P.items():
  for x,y in zip(sorted(p,key=lambda x:(x['time'],x['id'])),sorted(C[k],key=lambda y:(y['raw_time']-offset[y['terminal']],y['id']))):
   assert y['raw_time']-offset[y['terminal']]-x['time'] in (0,1)
   bal[x['source']]-=x['minor'];bal[y['destination']]+=y['settled_minor'];matched[x['id']]=(x,y)
 for z in uniq(s['refunds']):
  x,y=matched[z['payment']];bal[x['source']]+=z['minor'];bal[y['destination']]-=cv(z['minor'],x['rate'])
 return ','.join(f'{a}:{q["reported_close"][a]-bal[a]}' for a in sorted(bal) if bal[a]!=q['reported_close'][a])
def archive(obs):
 q=obs[0]['json'];edges=collections.defaultdict(set)
 for e in obs[1:]:
  b=base64.b64decode(e['base64'])
  for rev in (0,1):
   if rev==0:t,o,n,c=struct.unpack('<BBHI',b[:8])
   else:c,o,t,n=struct.unpack('>IBBH',b[:8])
   if o>7 or n!=len(b)-8 or n%2:continue
   p=bytes(x^((t^(o*29))&255) for x in b[8:]);out=bytearray();prev=0
   for i in range(0,len(p),2):
    a,v=p[i:i+2]
    if rev:a,v=v,a
    if not a:break
    for _ in range(a):prev^=v;out.append(prev)
   else:
    if zlib.crc32(out)==c:edges[o,t].add((c,bytes(out)))
 def dfs(i,c,p):
  if i==q['blocks']:
   if c==q['terminal_crc32'] and hashlib.sha256(p).hexdigest()==q['archive_sha256']:return p.decode()
   return
  for d,b in edges[i%8,c&255]:
   s=dfs(i+1,d,p+b)
   if s:return s
 return dfs(0,0,b'')
SOLVERS.update({'Copper Ledger: Split Settlement':copper,'Archive of Echoes: Broken Directory':archive})
def ungloss(obs):
 q,r=[e['json'] for e in obs];D={s:None for s in q['symbols']}
 for x in q['examples']:
  g=x['gloss'];e=x['encoded'];opts=[]
  for a,b,c in itertools.product(range(2,5),repeat=3):
   if a+b+c!=len(e):continue
   v=[e[:a],e[a:a+b],e[a+b:]];m=dict(zip(g,v))
   if any(m[s]!=w for s,w in zip(g,v)):continue
   opts.append(m)
  for s in g:
   z={m[s] for m in opts};D[s]=z if D[s] is None else D[s]&z
 assert all(len(v)==1 for v in D.values())
 D={s:next(iter(v)) for s,v in D.items()};t=r['encoded'];out=''
 while t:
  s,w=next((s,w) for s,w in D.items() if t.startswith(w));out+=s;t=t[len(w):]
 assert len(out)==r['symbol_count'] and zlib.crc32(out.encode())==r['crc32']
 return out+'|'+','.join(D[s] for s in q['symbols'])
def phase(q):
 p=q['modulus'];a,v=q['anchor'];d={}
 for x in q['readings']:d[x['a'],x['b']]=x['delta'];d[x['b'],x['a']]=-x['delta']%p
 h={a:v}
 for b in q['nodes']:
  if b!=a:h[b]=(v+collections.Counter((d[a,c]+d[c,b])%p for c in q['nodes'] if c not in (a,b)).most_common(1)[0][0])%p
 bad=sorted(x['id'] for x in q['readings'] if (h[x['b']]-h[x['a']])%p!=x['delta'])
 assert len(bad)==q['faults']
 return ','.join(str(h[b]) for b in q['nodes'])+'|'+','.join(bad)
SOLVERS.update({'Unglossed Register':ungloss,'Phase Mesh':phase})
def eight(q):
 fits=[min((sum(((a>>i&1)^p)!=(b>>j&1) for a,b in q['probes']),i,p) for i in range(8) for p in range(2))[1:] for j in range(8)]
 nib=[]
 for b in q['channel']:
  v=sum(((b>>j&1)^p)<<i for j,(i,p) in enumerate(fits));s=0
  for i in range(1,8):
   if v>>(i-1)&1:s^=i
  if s:v^=1<<(s-1)
  nib.append(sum((v>>(i-1)&1)<<(3-j) for j,i in enumerate([3,5,6,7])))
 s=bytes(a*16+b for a,b in zip(nib[::2],nib[1::2]));assert hashlib.sha256(s).hexdigest()==q['answer_sha256'];return s.decode()
def weighted(q):
 t=q['terminals'];D={}
 for i,v in enumerate(t):
  for a in q['symbols']:D[i,i+1,a]=(q['leaf_costs'][a][v],f'{a}({v})')
 for l in range(2,len(t)+1):
  for i in range(len(t)-l+1):
   j=i+l
   for k in range(i+1,j):
    for a,b,c,w in q['rules']:
     if (i,k,b) not in D or (k,j,c) not in D:continue
     x,y=D[i,k,b];z,h=D[k,j,c];v=(x+z+w,f'{a}({y},{h})');key=i,j,a
     if key not in D or v<D[key]:D[key]=v
 v,s=D[0,len(t),q['root']];return f'{v}|{s}'
SOLVERS.update({'Eight-Lane Stegogram':eight,'Weighted Syntax':weighted})
def clocks2(q):
 from fractions import Fraction as F
 G=collections.defaultdict(list)
 for c,x,y in q['tie_points']:G[c].append((x,y))
 fit={}
 for c,pts in G.items():
  best=(-1,None)
  for (x,y),(u,v),(s,t) in itertools.combinations(pts,3):
   if len({x,u,s})<3:continue
   a=(F(t-y,s-x)-F(v-y,u-x))/(s-u);b=F(v-y,u-x)-a*(u+x);d=y-a*x*x-b*x
   if a<=0 or any(z.denominator!=1 for z in (a,b,d)):continue
   a,b,d=map(int,(a,b,d));score=sum(a*x*x+b*x+d==y for x,y in pts)
   if score>best[0]:best=score,(a,b,d)
  fit[c]=best[1]
 out=[]
 for c,y in q['targets']:
  a,b,d=fit[c];r=math.isqrt(b*b+4*a*(y-d));x=(r-b)//(2*a);assert a*x*x+b*x+d==y;out.append(x)
 s=','.join(map(str,out));assert hashlib.sha256(s.encode()).hexdigest()==q['answer_sha256'];return s
def fractional(q):
 from fractions import Fraction as F
 x=F(int(q['tag_hex'],16),2**q['denominator_power']);w=q['weights'];T=sum(w);out=''
 for _ in range(q['length']):
  x*=T
  for a,n in zip(q['alphabet'],w):
   if x<n:out+=a;x/=n;break
   x-=n
 assert zlib.crc32(out.encode())==q['crc32'];return out
SOLVERS.update({'Drifted Public Clocks':clocks2,'Fractional Press':fractional})
def inventory(q):
 items=q['items'];k=len(items)//2;target=(q['total_mass'],q['total_flux'],*q['class_counts'])
 def subs(a):
  rows=[((0,0,0,0,0,0,0),0)]
  for i,v in enumerate(a):
   w=(v['mass'],v['flux'],*(int(j==v['class']) for j in range(5)))
   rows += [(tuple(x+y for x,y in zip(t,w)),m|(1<<i)) for t,m in rows]
  return rows
 d=dict(subs(items[:k]))
 for t,m in subs(items[k:]):
  v=tuple(x-y for x,y in zip(target,t))
  if v in d:
   mask=d[v]|m<<k;return ','.join(sorted(x['id'] for i,x in enumerate(items) if mask>>i&1))
def scans(q):
 G=np.array(q['global']);out=[]
 for scan in sorted(q['scans'],key=lambda x:x['id']):
  P=np.array(scan['points']);found=None
  for a in itertools.permutations(range(3)):
   for s in itertools.product((-1,1),repeat=3):
    v=G[:,None,:]-P[:,a][None,:,:]*s
    vals,c=np.unique(v.reshape(-1,3),axis=0,return_counts=True);j=c.argmax()
    if c[j]>=q['matching_points']:found=(*a,*s,*vals[j]);break
   if found:break
  assert found;out.append(scan['id']+':'+','.join(map(str,found)))
 return ';'.join(out)
SOLVERS.update({'Twofold Inventory':inventory,'Anonymous Scans':scans})
def halves(q):
 F={};G={}
 for a,b in q['probes']:
  F[a&15]=(a>>4)^(b>>4);G[b>>4]=(a&15)^(b&15)
 out=[]
 for b in q['target']:
  l=b>>4;r=(b&15)^G[l];out.append(((l^F[r])<<4)|r)
 s=bytes(out);assert hashlib.sha256(s).hexdigest()==q['answer_sha256'];return s.decode()
def budgets(q):
 items=sorted(q['items'],key=lambda x:-x['value']);best=(0,())
 def dfs(i,b,v,ids):
  nonlocal best
  if v>best[0] or v==best[0] and tuple(sorted(ids))<best[1]:best=(v,tuple(sorted(ids)))
  if i==len(items):return
  feasible=[x for x in items[i:] if all(a<=c for a,c in zip(x['costs'],b))]
  if v+sum(x['value'] for x in feasible)<best[0]:return
  for j in range(3):
   rem=b[j];lim=v
   for x in sorted(feasible,key=lambda x:x['value']/max(x['costs'][j],.00001),reverse=True):
    c=x['costs'][j]
    if c<=rem:lim+=x['value'];rem-=c
    else:lim+=x['value']*rem/c;break
   if lim<best[0]:return
  x=items[i];c=x['costs']
  if all(a<=d for a,d in zip(c,b)):dfs(i+1,[d-a for a,d in zip(c,b)],v+x['value'],ids+[x['id']])
  dfs(i+1,b,v,ids)
 dfs(0,q['budgets'],0,[]);return f'{best[0]}|'+','.join(best[1])
SOLVERS.update({'Two Half-Rounds':halves,'Threefold Budget':budgets})


import struct, collections, zlib, hashlib,json,sys
path=sys.argv[1] if len(sys.argv)>1 else 'Last_Light_Dispatch.pcap'
groups=collections.defaultdict(dict); ends={}
with open(path,'rb') as f:
 f.read(24)
 while h:=f.read(16):
  _,_,n,_=struct.unpack('<IIII',h); p=f.read(n)
  if p[12:14]!=b'\x08\x00':continue
  ip=p[14:];ihl=(ip[0]&15)*4;length,id,frag=struct.unpack('>HHH',ip[2:8]); key=(ip[12:20],ip[9],id)
  off=(frag&8191)*8; groups[key][off]=ip[ihl:length]
  if not frag&8192:ends[key]=off+length-ihl
records=collections.defaultdict(lambda:collections.defaultdict(set)); sizes={}; control=[];bad=0;counts=collections.Counter()
for key,g in groups.items():
 if key not in ends:continue
 pos=0;dat=b''
 for off,b in sorted(g.items()):
  if off!=pos:break
  dat+=b;pos+=len(b)
 if pos!=ends[key] or key[1]!=17:continue
 data=dat[8:struct.unpack('>H',dat[4:6])[0]]
 m=data[:4];counts[m]+=1
 if m==b'LDC3':control.append(data[4:]);continue
 if m not in (b'LDP3',b'LDA3'):continue
 seq,part,total,l=struct.unpack('>HHHH',data[4:12])
 if len(data)!=16+l or zlib.crc32(data[:-4])!=int.from_bytes(data[-4:],'big'):bad+=1;continue
 records[m,seq][part].add(data[12:-4]);sizes[m,seq]=total
print('DATAGRAMS',counts,'bad',bad)
for v in set(control):print('CONTROL',v)
import itertools
c=json.loads(control[0])
for k,parts in sorted(records.items()):
 print(k, len(parts), 'alternates',[(i,len(v)) for i,v in parts.items() if len(v)>1])
def candidates(m,seq):
 parts=records[m,seq]
 for p in itertools.product(*(parts[i] for i in sorted(parts))):yield b''.join(p)
for b in candidates(b'LDP3',0):
 try:p=zlib.decompress(b)
 except zlib.error:continue
 print('DISPATCH',p,hashlib.sha256(p).hexdigest(),hashlib.sha256(b).hexdigest())
 if c['anchor_sha256'] in (hashlib.sha256(p).hexdigest(),hashlib.sha256(b).hexdigest()):prev=p.decode();break
def page(i,prev):
 for b in candidates(b'LDA3',i):
  mask=hashlib.shake_256(b'LL'+struct.pack('>I',i)+prev.encode()).digest(len(b))
  try:p=zlib.decompress(bytes(x^y for x,y in zip(b,mask)))
  except zlib.error:continue
  if i==55:print('FLAG',p.decode());return
  if not p.startswith(b'LNP3'):continue
  rows=[];at=4
  while at<len(p):
   n=struct.unpack('<I',p[at:at+4])[0];at+=4;rows.append(json.loads(p[at:at+n]));at+=n
  print('PAGE',i,'records',len(rows))
  return rows
 raise ValueError('failed page '+str(i))
for i in range(1,56):
 r=page(i,prev)
 if i==55:break
 ans=[]
 for v in r:
  if v['record'] not in SOLVERS: print('MISSING',v['record']);sys.exit(0)
  a=SOLVERS[v['record']](v['observations'][0]['json'] if len(v['observations'])==1 else v['observations']);print('ANSWER',v['record'],a);ans.append(a)
 prev='\n'.join(ans)

