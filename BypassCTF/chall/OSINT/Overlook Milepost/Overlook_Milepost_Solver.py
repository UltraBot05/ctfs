from PIL import Image
import json, hashlib, hmac, base64, zlib, struct, itertools
import sys
if len(sys.argv)!=2:
    raise SystemExit('Usage: python Overlook_Milepost_Solver.py Overlook_Milepost.png')
im=Image.open(sys.argv[1])
d=json.loads(im.info['Survey'])
N=d['chart_width']
palette=list(map(tuple,d['landmark_palette'])); terrain=list(map(tuple,d['legend']))
rows=[]
for c in d['charts']:
    i=c['chart']; L=c['landmark_coordinates']
    P=[next((x,y) for x in range(N) for y in range(N) if im.getpixel((i*N+x,y))==color) for color in palette]
    # fit affine coordinate independently by direct search
    def fit(j):
        return next((a,b,s) for a in range(N) for b in range(N) for s in [(P[0][j]-a*L[0][0]-b*L[0][1])%N] if all((a*x+b*y+s)%N==p[j] for (x,y),p in zip(L,P)))
    a,b,s=fit(0); e,f,t=fit(1)
    print(i,P,(a,b,s,e,f,t))
    for obs in c['range_observations']:
        candidates=[(x,y) for x in range(N) for y in range(N) if [x,y] not in L and sum((x-u)**2+(y-v)**2==r for (u,v),r in zip(L,obs))==5]
        assert len(candidates)==1,candidates
        x,y=candidates[0]
        color=im.getpixel((i*N+(a*x+b*y+s)%N,(e*x+f*y+t)%N))
        rows.append([i,x,y,terrain.index(color)])
print(rows)
prev=hashlib.sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest()
print('token',prev)
def decrypt(n,prev):
    p=d['notebook']['pages'][n-1]
    key=hashlib.sha256(prev.encode()+bytes.fromhex(d['notebook']['salt'])).digest()
    body=base64.b64decode(p['body'])
    stream=b''.join(hmac.digest(key,struct.pack('>HI',n,c),'sha256') for c in range((len(body)+31)//32))
    plain=zlib.decompress(bytes(x^y for x,y in zip(body,stream)))
    return plain
import io,numpy as np
def page(n,prev):
    p=decrypt(n,prev)
    assert hashlib.sha256(p).hexdigest()==d['notebook']['pages'][n-1]['sha256']
    if n==20: print('SHA256 verified:', n); print(p.decode()); return
    j=json.loads(p)
    print('PAGE',n,j['description'])
    print('SHA256 verified:', n)
    return j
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
j=page(1,prev); prev=mural(j);print('ANSWER',prev); j=page(2,prev)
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
prev=track(j);print('ANSWER',prev);j=page(3,prev)
from collections import Counter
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
prev=clouds(j);print('ANSWER',prev);j=page(4,prev)
def plate(j):
 q=j['evidence'][0]['json']; labels=[r[0] for r in q['base']]; g=np.array([r[1:] for r in q['base']]); p=np.array(q['plate'])
 for axes in itertools.permutations(range(2)):
  for signs in itertools.product([1,-1],repeat=2):
   for scale in range(2,6):
    b=g[:,axes]*signs*scale
    trans,num=Counter(map(tuple,(p[:,None,:]-b[None,:,:]).reshape(-1,2))).most_common(1)[0]
    if num==22:
     ps=set(map(tuple,p));return ','.join(sorted(k for k,r in zip(labels,b+trans) if tuple(r) in ps))
prev=plate(j);print('ANSWER',prev);j=page(5,prev)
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
prev=clocks(j);print('ANSWER',prev);j=page(6,prev)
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
prev=route(j);print('ANSWER',prev);j=page(7,prev)
def gates(j):
 q=j['evidence'][0]['json']; fits={}
 for g in q['gates']:
  n,p,a,s=min((sum(((t-a)%p<s)!=v for t,v in g['observations']),p,a,s) for p in range(q['period_range'][0],q['period_range'][1]+1) for a in range(p) for s in range(1,p))
  fits[g['gate']]=(p,a,s)
 net=j['evidence'][1]['json'];net['edges']=[e[:-1]+list(fits[e[-1]]) for e in net['edges']]
 return ';'.join(k+':'+','.join(map(str,v)) for k,v in sorted(fits.items()))+'|'+route({'evidence':[{'json':net}]})
prev=gates(j);print('ANSWER',prev);j=page(8,prev)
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
prev=registers(j);print('ANSWER',prev);j=page(9,prev)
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
prev=place(j);print('ANSWER',prev);j=page(10,prev)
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
prev=cargo(j);print('ANSWER',prev);j=page(11,prev)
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
prev=partition(j);print('ANSWER',prev);j=page(12,prev)
def polygon(j):
 q=j['evidence'][0]['json'];n=q['vertices'];D=q['diagonal_cost'];from functools import lru_cache
 @lru_cache(None)
 def dp(i,k):
  if k-i<=1:return (0,())
  pairs=() if (i==0 and k==n-1) else ((i,k),)
  return min((a+b+(D[i][k] if pairs else 0),tuple(sorted(p+r+pairs))) for m in range(i+1,k) for a,p in [dp(i,m)] for b,r in [dp(m,k)])
 cost,p=dp(0,n-1);return str(cost)+'|'+','.join(f'{a}-{b}' for a,b in p)
prev=polygon(j);print('ANSWER',prev);j=page(13,prev)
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
prev=align(j);print('ANSWER',prev);j=page(14,prev)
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
prev=budgets(j);print('ANSWER',prev);j=page(15,prev)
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
prev=foundry(j);print('ANSWER',prev);j=page(16,prev)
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
prev=beacon(j);print('ANSWER',prev);j=page(17,prev)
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
prev=rays(j);print('ANSWER',prev);j=page(18,prev)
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
prev=walk(j);print('ANSWER',prev);j=page(19,prev)
def aliases(j):
 q=j['evidence'][0]['json'];opts=[]
 for k,s in q['aliases']:
  opts.append([a for a,t in q['locations'] if sum(x!=y for x,y in zip(s,t))==11])
 print(opts)
 for p in itertools.product(*opts):
  if len(set(p))==len(p):
   ans=','.join(p)
   if hashlib.sha256(ans.encode()).hexdigest()==q['answer_sha256']:return ans
prev=aliases(j);print('ANSWER',prev);page(20,prev)
