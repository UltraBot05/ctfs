#!/usr/bin/env python3
"""Firefly Darkroom — reproducible solver for supplied challenge ZIP or BMP.
Python 3.10+; pip install numpy pillow scipy
"""
from pathlib import Path
import sys, struct, json, itertools, hashlib, hmac, zlib, io, zipfile
import numpy as np
from PIL import Image

def read_input(path):
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            member=next(n for n in archive.namelist() if n.endswith("Firefly_Darkroom.bmp"))
            return archive.read(member)
    return Path(path).read_bytes()

def recover_archive(d):
    size=struct.unpack_from('<I',d,2)[0]
    assert d[size:size+8]==b'SNTRAIL1'
    n=struct.unpack_from('<I',d,size+8)[0]
    meta=json.loads(d[size+12:size+12+n])
    enc=d[size+12+n:]
    a=np.asarray(Image.open(io.BytesIO(d)),dtype=np.int16)
    out=bytearray()
    N=23
    grid=np.arange(N*N).reshape(N,N)
    for panel in meta['panels']:
     i=panel['panel']
     ref=a[:,48*i:48*i+23]
     neg=a[:,48*i+25:48*i+48]
     # coords in anchors: [reference row,col,negative row,col]
     anchors=np.asarray(panel['anchors'])
     r,c,y,x=anchors.T
     best=(-1,None)
     for flip in (False,True):
      for rot in range(4):
       g=np.rot90(np.fliplr(grid) if flip else grid,rot)
       for dy in range(N):
        for dx in range(N):
         idx=g[(y-dy)%N,(x-dx)%N]
         score=np.sum(idx==r*N+c)
         if score>best[0]: best=(score,(flip,rot,dy,dx,g))
     score,(flip,rot,dy,dx,g)=best
     mapping=np.roll(g,(dy,dx),axis=(0,1))
     # mapping: negative coordinates to corresponding reference index
     rr=ref.reshape(-1,3)[mapping]
     bestcolor=(-1,None)
     for perm in itertools.permutations(range(3)):
      delta=(neg-rr[:,:,perm])%256
      offsets=[np.bincount(delta[:,:,ch].ravel(),minlength=256).argmax() for ch in range(3)]
      same=np.sum(delta==offsets)
      if same>bestcolor[0]: bestcolor=(same,(perm,offsets))
     same,(perm,offsets)=bestcolor
     aligned=np.empty_like(ref).reshape(-1,3)
     restored=((neg-offsets)%256)[:,:,np.argsort(perm)]
     aligned[mapping.ravel()]=restored.reshape(-1,3)
     aligned=aligned.reshape(N,N,3)
     bits=[]
     for r,c in panel['readout_positions']:
      diff=(int(aligned[r,c,(r+c)%3])-int(ref[r,c,(r+c)%3]))%256
      assert diff in [1,255], (i,r,c,diff)
      bits.append(int(diff==1))
     data=np.packbits(bits).tobytes()
     out.extend(data)
     print(f'Panel {i}: {score}/9 anchors, {same}/1587 unchanged channels, {data.hex()}')
    token=out.hex()
    print('TOKEN:',token)
    key=hashlib.sha256(token.encode()).digest()
    nonce=bytes.fromhex(meta['archive']['nonce'])
    stream=b''.join(hmac.new(key,nonce+struct.pack('>I',j),hashlib.sha256).digest() for j in range((len(enc)+31)//32))
    raw=zlib.decompress(bytes(a^b for a,b in zip(enc,stream)))
    assert hashlib.sha256(raw).hexdigest()==meta['archive']['sha256']
    print('Decrypted',len(raw),'bytes; SHA256 verified.')
    return raw

def recover_packets(d):
    base=54+98304
    assert d[base:base+4]==b'BMF3'
    l=struct.unpack_from('>I',d,base+4)[0]
    m=json.loads(d[base+8:base+8+l])

    a=np.array(Image.open(io.BytesIO(d)),dtype=int)
    delta=a[:,128:,2]-a[:,:128,2]

    bits=[]
    for row in range(19):
     y=4+6*row
     cal=delta[y,1]!=0
     bits.extend([(delta[y,3+5*col]!=0)^cal for col in range(24)])
    data=np.packbits(bits).tobytes()
    assert zlib.crc32(data)==m['dispatch_crc']
    print('Dispatch:',data.decode(),'(CRC verified)')
    pos=base+8+l
    packets=[]
    while pos<len(d):
     l=struct.unpack_from('>I',d,pos)[0]
     packets.append(d[pos+4:pos+4+l])
     pos+=4+l
    assert len(packets)==m['count']
    print('Encrypted packets:',len(packets))
    return data.decode(),packets

def decrypt_packet(packets, seq, previous):
    enc=packets[seq-1]
    key=hashlib.shake_256(b'SN'+struct.pack('>I',seq)+previous.encode()).digest(len(enc))
    return zlib.decompress(bytes(a^b for a,b in zip(enc,key))).decode()

import re,html,itertools,random,sys
from pathlib import Path
def parse(s):
 return [(html.unescape(a),html.unescape(b),json.loads(c)) for a,b,c in re.findall(r'<article><h2>(.*?)</h2><pre>(.*?)</pre><script type="application/json">(.*?)</script></article>',s,re.S)]
def seating(d):
 names=d['names']; cs=d['constraints']
 def valid(vals,con):
  a,b,k,v=con['a'],con['b'],con['kind'],con['value']
  if a not in vals or b not in vals:return True
  a,b=vals[a],vals[b]
  return {'before':a<b,'distance':abs(a-b)==v,'parity':abs(a-b)%2==v,'gap':abs(a-b)>=v}[k]
 order=sorted(names,key=lambda n: -sum(n in [c['a'],c['b']] for c in cs))
 def rec(vals,used):
  if len(used)==len(names):return vals
  n=order[len(used)]
  for i in range(len(names)):
   if i in used:continue
   vs={**vals,n:i}
   if all(valid(vs,c) for c in cs):
    ans=rec(vs,used|{i})
    if ans:return ans
 v=rec({},set())
 return ','.join(sorted(v,key=v.get))
def projection(d):
 w,h=d['width'],d['height']
 A=np.array([x['mask'] for x in d['measurements']]); b=np.array([x['reading'] for x in d['measurements']])
 B=np.array([np.tile(np.arange(h).reshape(-1,1)==i,(1,w)).ravel() for i in range(h)]+[np.tile(np.arange(w)==j,(h,1)).ravel() for j in range(w-1)],dtype=int)
 s=np.array(d['row_totals']+d['column_totals'][:-1])
 rng=np.random.default_rng(123)
 for _ in range(20000):
  ix=rng.choice(len(A),w*h-len(B),replace=False)
  try:sol=np.linalg.solve(np.vstack((B,A[ix])),np.r_[s,b[ix]])
  except np.linalg.LinAlgError:continue
  if np.max(np.abs(sol-np.rint(sol)))>1e-6:continue
  x=np.rint(sol).astype(int)
  if np.min(x)<0 or np.max(x)>d['max_cell']:continue
  bad=np.nonzero(A@x!=b)[0]
  if len(bad)==d['faults'] and np.all(B@x==s):
   return ''.join(map(str,x))+'|'+','.join(d['measurements'][i]['id'] for i in bad)
 raise ValueError('projection not solved')
import base64,io
def film(obs):
 d=obs[0]['json']
 a=np.array(Image.open(io.BytesIO(base64.b64decode(obs[1]['base64']))),dtype=int)[:,:,0]
 a=np.concatenate([np.roll(row,sh) for row,sh in zip(a,d['row_left_shifts'])])
 prot=np.array([np.median(x['samples']) for x in d['calibration']])
 symbols=np.array([x['nibble'] for x in d['calibration']])[np.abs(a[:,None]-prot).argmin(1)]
 raw=bytes((symbols[::2]*16+symbols[1::2]).astype(np.uint8))[:d['size']]
 assert hashlib.sha256(raw).hexdigest()==d['archive_sha256']
 return raw[256:304].decode()
def modsolve(A,B,p):
 A=np.array(A,dtype=np.int64)%p; B=np.array(B,dtype=np.int64)%p
 if B.ndim==1:B=B[:,None];flat=True
 else:flat=False
 n=A.shape[1];M=np.hstack((A,B))
 for j in range(n):
  piv=next((i for i in range(j,len(M)) if M[i,j]),None)
  if piv is None:raise ValueError('singular')
  M[[j,piv]]=M[[piv,j]]
  M[j]=M[j]*pow(int(M[j,j]),-1,p)%p
  fac=M[:,j].copy();fac[j]=0
  M=(M-fac[:,None]*M[j])%p
 if np.any(M[n:,n:]):raise ValueError('inconsistent')
 return M[:n,n:].ravel() if flat else M[:n,n:]
def composite(d):
 p=d['p']; A=np.array([x[0]+[1] for x in d['probes']]); B=np.array([x[1] for x in d['probes']])
 rng=np.random.default_rng(42)
 for _ in range(1000):
  ix=rng.choice(len(A),A.shape[1],replace=False)
  try:X=modsolve(A[ix],B[ix],p)
  except ValueError:continue
  if np.sum((A@X)%p!=B)==5:break
 else:raise ValueError('not found')
 a=modsolve(X[:-1].T, (np.array(d['target'])-X[-1]).T,p).T
 ans=bytes(a.ravel().tolist()).rstrip(b'\0')
 assert hashlib.sha256(ans).hexdigest()==d['answer_sha256']
 return ans.decode()
def parity(d):
 n=d['width']**2; A=[];B=[]
 for i,v in d['known'].items():
  row=np.zeros(n,dtype=int);row[int(i)]=1;A.append(row);B.append(v)
 for q in d['parities']:
  row=np.zeros(n,dtype=int);row[q['cells']]=1;A.append(row);B.append(q['parity'])
 x=modsolve(A,B,2)
 ans=''.join(map(str,x))
 assert zlib.crc32(ans.encode())==d['checksum']
 return ans
def walking(d):
 a=np.array(d['base']);h,w=a.shape
 for dirs in itertools.permutations([(0,1),(1,0),(0,-1),(-1,0)]):
  route=np.vstack(([[0,0]],np.cumsum([dirs[i] for i in d['moves']],axis=0)))
  xs,ys=route.T
  for x in range(-xs.min(),w-xs.max()):
   for y in range(-ys.min(),h-ys.max()):
    if np.sum(a[y+ys,x+xs]!=d['observations'])!=7:continue
    ans=f'{x},{y}|{x+xs[-1]},{y+ys[-1]}'
    if hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']:return ans
 raise ValueError('walk')
from collections import Counter
def scans(d):
 ans=[];a=np.array(d['global'])
 for sc in sorted(d['scans'],key=lambda x:x['id']):
  b=np.array(sc['points'])
  found=False
  for perm in itertools.permutations(range(3)):
   for signs in itertools.product([1,-1],repeat=3):
    t=a[:,None,:]-b[None,:,perm]*np.array(signs)
    u,c=np.unique(t.reshape(-1,3),axis=0,return_counts=True)
    j=c.argmax()
    if c[j]>=d['matching_points']:
     ans.append(sc['id']+':'+','.join(map(str,(*perm,*signs,*u[j]))));found=True;break
   if found:break
  assert found
 return ';'.join(ans)
def overlap(d):
 a={}
 for start,shift,vals in d['records']:
  for i,v in enumerate(np.roll(vals,shift)):
   k=(start+i)%101
   assert k not in a or a[k]==v
   a[k]=v
 return ','.join(str(a[i]) for i in d['indices'])
def meridian(obs):
 d=obs[0]['json'];sur=obs[1]['json'];fs={}
 for f in sorted(set(x['frame'] for x in d['ties'])):
  ties=[x for x in d['ties'] if x['frame']==f]
  a=np.array([x['local'] for x in ties]);b=np.array([x['global'] for x in ties]);opts=[]
  for perm in itertools.permutations(range(2)):
   for sign in itertools.product([1,-1],repeat=2):
    for scale in d['scales']:
     aa=a[:,perm]*sign*scale;off=b-aa
     for t,n in Counter(map(tuple,off)).items():
      if n==d['valid_per_frame']:
       opts.append((perm,sign,scale,t,[x['id'] for x,v in zip(ties,off) if tuple(v)!=t]))
  fs[f]=opts
 stations=sur['stations'];r=np.array([x['square_range'] for x in stations])
 for opts in itertools.product(*fs.values()):
  cons=dict(zip(fs,opts));bad=sum([v[-1] for v in opts],[])
  a=np.array([np.array(x['local'])[list(cons[x['frame']][0])]*cons[x['frame']][1]*cons[x['frame']][2]+cons[x['frame']][3] for x in stations])
  rhs=(a*a).sum(1)-r
  for i,j,k in itertools.combinations(range(len(a)),3):
   u,v=2*(a[j]-a[i]),2*(a[k]-a[i]);b,c=rhs[j]-rhs[i],rhs[k]-rhs[i]
   det=u[0]*v[1]-u[1]*v[0]
   if not det:continue
   xnum=b*v[1]-c*u[1];ynum=c*u[0]-b*v[0]
   if xnum%det or ynum%det:continue
   x,y=xnum//det,ynum//det
   if max(abs(x),abs(y))>sur['limit']:continue
   wrong=((a-[x,y])**2).sum(1)!=r
   if np.sum(~wrong)==sur['valid_ranges']:
    return f'{x},{y}|'+','.join(sorted(bad))+'|'+','.join(sorted(st['id'] for st,b in zip(stations,wrong) if b))
 raise ValueError('meridian')
def network(d):
 nodes=d['nodes'];n=len(nodes)
 c=Counter(tuple(a.index(x) for x in b) for a,b in d['label_calibration'] if len(set(a))==n and set(a)==set(b))
 perm=c.most_common(1)[0][0]
 A=np.array([x['probe'] for x in d['probe_tests']]); B=np.array([x['measured'] for x in d['probe_tests']])
 edges=[];rng=np.random.default_rng(42)
 for j,k in enumerate(perm):
  b=B[:,j];cols=[i for i in range(n) if i!=k]; aa=A[:,cols]
  x=np.rint(np.linalg.lstsq(aa,b,rcond=None)[0]).astype(int).clip(0,1)
  for tries in range(10000):
   if np.sum(aa@x!=b)<=d['max_corrupt_per_channel']:break
   ix=rng.choice(len(aa),len(cols),replace=False)
   try:x=np.rint(np.linalg.solve(aa[ix],b[ix])).astype(int).clip(0,1)
   except np.linalg.LinAlgError:continue
  else:raise ValueError('network')
  edges.extend((nodes[k],nodes[i]) for i,v in zip(cols,x) if v and i>k)
 return ','.join(a+'>'+b for a,b in sorted(edges))+'|'+','.join(map(str,perm))
def relative(obs):
 sur,d=[x['json'] for x in obs]
 fs={'F0':(tuple(range(3)),(1,1,1),1,(0,0,0))}
 def tr(a,f):
  p,s,sc,t=fs[f];return np.asarray(a)[...,list(p)]*s*sc+t
 while len(fs)<len(d['frames']):
  for f in d['frames']:
   if f in fs:continue
   found=False
   for g in list(fs):
    ties=[x for x in d['ties'] if {x['a'],x['b']}=={f,g}]
    if not ties:continue
    a=np.array([x['a_local'] if x['a']==f else x['b_local'] for x in ties])
    b=tr([x['a_local'] if x['a']==g else x['b_local'] for x in ties],g)
    for perm in itertools.permutations(range(3)):
     for sign in itertools.product([1,-1],repeat=3):
      for scale in d['scales']:
       off=b-a[:,perm]*sign*scale
       t,n=Counter(map(tuple,off)).most_common(1)[0]
       if n==d['genuine_per_pair']:
        fs[f]=(perm,sign,scale,t);found=True;break
      if found:break
     if found:break
    if found:break
 bad=[x['id'] for x in d['ties'] if np.any(tr(x['a_local'],x['a'])!=tr(x['b_local'],x['b']))]
 a=np.array([tr(x['local'],x['frame']) for x in sur['stations']])
 r=np.array([x['squared_range'] for x in sur['stations']]);rhs=(a*a).sum(1)-r
 for i,j,k,l in itertools.combinations(range(len(a)),4):
  try:pt=np.linalg.solve(2*(a[[j,k,l]]-a[i]),rhs[[j,k,l]]-rhs[i])
  except np.linalg.LinAlgError:continue
  p=np.rint(pt).astype(int)
  if np.max(np.abs(p-pt))>1e-6 or not np.all((sur['bounds'][0]<=p)&(p<=sur['bounds'][1])):continue
  wrong=((a-p)**2).sum(1)!=r
  if np.sum(~wrong)==sur['genuine_ranges']:
   return ','.join(map(str,p))+'|'+','.join(sorted(bad))+'|'+','.join(sorted(st['id'] for st,b in zip(sur['stations'],wrong) if b))
 raise ValueError('relative')
def bitbus(d):
 xs,ys=np.array(d['probes'],dtype=np.uint64).T
 A=(xs[:,None]>>np.arange(32,dtype=np.uint64))&1;B=(ys[:,None]>>np.arange(32,dtype=np.uint64))&1
 perm=[];mask=[]
 for col in B.T:
  scores=(A!=col[:,None]).sum(0)
  j=np.minimum(scores,len(A)-scores).argmin()
  perm.append(j);mask.append(int(scores[j]>len(A)//2))
 raw=bytearray()
 for v in d['target']:
  x=sum((((v>>j)&1)^mask[j])<<int(perm[j]) for j in range(32))
  raw.extend(x.to_bytes(4,'little'))
 return raw.rstrip(b'\0').decode()
def mosaic(obs):
 d=obs[0]['json'];N=d['size']
 ids=[];edges=[]
 for x in obs[1:]:
  ids.append(Path(x['name']).stem)
  a=np.array(Image.open(io.BytesIO(base64.b64decode(x['base64']))),dtype=int)
  for k in range(4):
   b=np.rot90(a,-k)
   edges.append([b[0,1:-1],b[1:-1,-1],b[-1,-2:0:-1],b[-2:0:-1,0]])
 E=np.array(edges);dark=(E<=6).all(axis=(2,3));idx=np.arange(len(E))
 adj=[]
 for side in range(4):
  dis=np.abs(E[:,None,side]-E[None,:,(side+2)%4,::-1]).sum(axis=(2,3))
  adj.append([set(np.where((r<=d['threshold']) & (idx//4!=i//4) & ~dark[:,(side+2)%4] & ~dark[i,side])[0]) for i,r in enumerate(dis)])
 dom=[];neighbors=[]
 for i in range(N*N):
  y,x=divmod(i,N);out=[y==0,x==N-1,y==N-1,x==0]
  cand=set(np.where((dark==out).all(axis=1))[0])
  if i==0:cand={v for v in cand if ids[v//4]==d['anchor']}
  dom.append(cand)
  neighbors.append([(side,j) for side,j in enumerate([i-N,i+1,i+N,i-1]) if not out[side]])
 def dfs(dom,assigned):
  if len(assigned)==N*N:return assigned
  i=min((j for j in range(N*N) if j not in assigned),key=lambda j:len(dom[j]))
  for v in dom[i]:
   ds=[q.copy() for q in dom];ds[i]={v}
   bad=False
   for j in range(N*N):
    if j!=i and j not in assigned:
     ds[j]-=set(range(v//4*4,v//4*4+4))
     if not ds[j]:bad=True;break
   if bad:continue
   for side,j in neighbors[i]:
    ds[j]&=adj[side][v]
    if not ds[j]:bad=True;break
   if bad:continue
   result=dfs(ds,{**assigned,i:v})
   if result:return result
  return None
 result=dfs(dom,{})
 assert result
 return ','.join(ids[result[i]//4]+':'+str(result[i]%4) for i in range(N*N))
def shifted(d):
 return ''.join(d['alphabet'][min(range(len(d['alphabet'])),key=lambda k:np.sum(np.roll(a,-k-1)!=b))] for a,b,c in d['scans'])
def spectrum(d):
 costs=d['costs'];n=len(costs);adj=[set() for _ in costs]
 for i,j in d['edges']:adj[i].add(j);adj[j].add(i)
 best=[10**9,None]
 def dfs(dom,chosen,cost):
  if len(chosen)==n:
   v=tuple(chosen[i] for i in range(n))
   if cost<best[0] or (cost==best[0] and v<best[1]):best[:]=cost,v
   return
  rem=[i for i in range(n) if i not in chosen]
  if cost+sum(min(costs[i][k] for k in dom[i]) for i in rem)>best[0]:return
  i=min(rem,key=lambda i:(len(dom[i]),-len(adj[i])))
  for k in sorted(dom[i],key=lambda k:costs[i][k]):
   nd=[x.copy() for x in dom]
   for j in adj[i]-chosen.keys():nd[j].discard(k)
   if any(not nd[j] for j in rem if j!=i):continue
   dfs(nd,{**chosen,i:k},cost+costs[i][k])
 dfs([set(range(4)) for _ in costs],{},0)
 return str(best[0])+'|'+''.join(map(str,best[1]))
def scar(d):
 ans=[]
 for rec in sorted(d['records'],key=lambda r:r['index']):
  text=next((s for s in rec['copies'] if len(s)>d['original_length']),None)
  if text:
   bases=(text[:i]+text[i+1:] for i in range(len(text)))
  else:
   text=rec['copies'][0];bases=(text[:i]+c+text[i:] for i in range(len(text)+1) for c in d['alphabet'])
  found=None
  for base in bases:
   for i in range(len(base)):
    for c in d['alphabet']:
     s=base[:i]+c+base[i+1:]
     if zlib.crc32(s.encode())==rec['crc32']:found=s;break
    if found:break
   if found:break
  assert found
  ans.append(found)
 return ''.join(ans)
def vault(obs):
 l,r=[x['json'] for x in obs];a,b=np.array(r['calibration']).transpose(1,0,2)
 perm=[];sign=[];offset=[]
 for j in range(a.shape[1]):
  best=max((Counter(b[:,j]-a[:,i]*s).most_common(1)[0][1],i,s,Counter(b[:,j]-a[:,i]*s).most_common(1)[0][0]) for i in range(a.shape[1]) for s in [-1,1])
  _,i,s,t=best;perm.append(i);sign.append(s);offset.append(t)
 a=np.array([x['signature'] for x in l['records']])[:,perm]*sign+offset
 b=np.array([x['signature'] for x in r['records']])
 matches=(a[:,None,:]==b[None,:,:]).sum(axis=2)
 pairs=[x['id']+':'+r['records'][int(j)]['id'] for x,j in zip(l['records'],matches.argmax(1))]
 return ','.join(sorted(pairs))
def landmarks(d):
 a=np.array([r[1:] for r in d['base']]);b=np.array(d['plate'])
 for perm in itertools.permutations(range(2)):
  for sign in itertools.product([-1,1],repeat=2):
   for scale in range(2,6):
    x=a[:,perm]*sign*scale
    t=b[:,None,:]-x[None,:,:]
    v,n=Counter(map(tuple,t.reshape(-1,2))).most_common(1)[0]
    if n==22:
     match=set(map(tuple,b))
     return ','.join(sorted(r[0] for r,y in zip(d['base'],x+v) if tuple(y) in match))
 raise ValueError('landmarks')
def serpentine(d):
 a=[]
 for y,row,m in sorted(d['rows']):
  if y%2:row=row[::-1]
  a.extend(v^(m^17) for v in row)
 return ''.join(d['alphabet'][a[i]] for i in d['indices'])
def glass(obs):
 files={x['name']:x for x in obs};d=files['plate-card.json']['json'];opts=[set() for _ in range(3)]
 for i in range(4):
  ref,ex=[np.array(Image.open(io.BytesIO(base64.b64decode(files[f'plate-{i}-{s}.bmp']['base64']))))[:,:,::-1] for s in ('reference','exposed')]
  loc=[np.argwhere((ref==col).all(2)) for col in d['fiducial_bgr']]
  h,w,_=ref.shape
  for a,b,c in itertools.product(*loc):
   u,v=b-a,c-a
   if np.count_nonzero(u)!=1 or np.count_nonzero(v)!=1 or np.dot(u,v)!=0 or np.abs(u).sum()!=np.abs(v).sum():continue
   coords=np.array([a+x*u+y*v for y in range(1,16) for x in range(1,16)])
   ys,xs=coords.T
   if min(ys)<0 or min(xs)<0 or max(ys)>=h or max(xs)>=w:continue
   diff=ref[ys,xs]^ex[ys,xs]
   for off in range(3):
    ch=[(x+2*y+off)%3 for y in range(1,16) for x in range(1,16)]
    raw=np.packbits(diff[np.arange(len(ch)),ch]&1).tobytes()[:26]
    if raw[0]<3 and raw[1]==20 and zlib.crc32(raw[:22])==int.from_bytes(raw[22:26],'big'):
     opts[raw[0]].add(raw[2:22])
 for p in itertools.product(*opts):
  ans=b''.join(p)
  if zlib.crc32(ans)==d['combined_crc32']:return ans.decode()
 raise ValueError('glass')
def interaction(d):
 a=np.array([x['features'] for x in d['rows']]); b=np.array([x['output'] for x in d['rows']]);rng=np.random.default_rng(42)
 for i,j in itertools.combinations(range(d['features']),2):
  A=np.column_stack((np.ones(len(a),dtype=int),a,a[:,i]*a[:,j]))
  for _ in range(300):
   ix=rng.choice(len(a),8,replace=False)
   try:x=np.linalg.solve(A[ix],b[ix])
   except np.linalg.LinAlgError:continue
   v=np.rint(x).astype(int)
   if np.max(np.abs(v-x))>1e-6 or np.max(np.abs(v))>d['bound'] or v[-1]==0:continue
   bad=A@v!=b
   if bad.sum()==d['corrupt_rows']:
    return f'{i},{j}|'+','.join(map(str,v))+'|'+','.join(sorted(r['id'] for r,wrong in zip(d['rows'],bad) if wrong))
 raise ValueError('interaction')
def alignment(d):
 a,b=d['first'],d['second'];n,m=len(a),len(b)
 dp={(n,m):(0,'')}
 for i in range(n,-1,-1):
  for j in range(m,-1,-1):
   if (i,j)==(n,m):continue
   opts=[]
   for op,ii,jj,c in [('D',i+1,j,d['deletion'][a[i]] if i<n else 0),('I',i,j+1,d['insertion'][b[j]] if j<m else 0),('M',i+1,j+1,d['substitution'][a[i]][b[j]] if i<n and j<m else 0)]:
    if (ii,jj) in dp:val,path=dp[ii,jj];opts.append((val+c,op+path))
   dp[i,j]=min(opts)
 val,path=dp[0,0];return f'{val}|{path}'
def trajectory(d):
 p=np.array(d['anchored_position']);fr=sorted(d['frames'],key=lambda x:x['tick'])
 sets=[set(map(tuple,f['points'])) for f in fr]
 for ax,ay in itertools.product(range(d['acceleration_bounds'][0],d['acceleration_bounds'][1]+1),repeat=2):
  a=np.array([ax,ay])
  for vx,vy in itertools.product(range(d['velocity_bounds'][0],d['velocity_bounds'][1]+1),repeat=2):
   v=np.array([vx,vy]);coords=[]
   for f,pts in zip(fr,sets):
    t=f['tick'];q=tuple(p+v*t+a*t*(t-1)//2)
    if q not in pts:break
    coords.append(q)
   if len(coords)==len(fr):return ','.join(map(str,(*p,*v,*a)))+'|'+';'.join(','.join(map(str,q)) for q in coords)
 raise ValueError('trajectory')
def circular(d):
 p=d['p'];n=len(d['probes'][0][0]);A=lambda x:np.column_stack([np.roll(x,j) for j in range(n)])
 for a,b in d['probes']:
  try:k=modsolve(A(a),b,p);break
  except ValueError:continue
 raw=bytes(np.concatenate([modsolve(A(k),x,p) for x in d['target']]).tolist()).rstrip(b'\0')
 return raw.decode()
def constellation(obs):
 from scipy.spatial import cKDTree
 cat,d=[x['json'] for x in obs];ids=[x[0] for x in cat['stars']];points=np.array([x[1:] for x in cat['stars']]);inds=[ids.index(i) for i in d['possible_fiducial_ids']]
 obsf=np.array(d['fiducials']);o=obsf[:,0]+1j*obsf[:,1]
 i,j=max(itertools.combinations(range(len(o)),2),key=lambda ij:abs(o[ij[0]]-o[ij[1]]))
 for reflect in [1,-1]:
  z=points[:,0]+1j*points[:,1]*reflect;c=z[inds];tree=cKDTree(np.c_[c.real,c.imag])
  for a,b in itertools.permutations(c,2):
   if a==b:continue
   scale=(o[j]-o[i])/(b-a)
   if not d['scale_bounds'][0]<=abs(scale)<=d['scale_bounds'][1]:continue
   t=o[i]-a*scale
   predicted=(o-t)/scale
   dis,ix=tree.query(np.c_[predicted.real,predicted.imag])
   if len(set(ix))!=len(o) or max(dis)*abs(scale)>8:continue
   coef=np.linalg.lstsq(np.column_stack((c[ix],np.ones(len(ix)))),o,rcond=None)[0];scale,t=coef
   if max(abs(c[ix]*scale+t-o))>d['matching_tolerance']:continue
   zz=z*scale+t;tree2=cKDTree(np.c_[zz.real,zz.imag]);dis2,ix2=tree2.query(np.array(d['detected_stars']))
   match=dis2<=d['matching_tolerance']
   if match.sum()!=d['genuine_stars']:
    # refine fit from promising matches
    sel=dis2<=8
    if sel.sum()<d['genuine_stars']-3:continue
    m=np.array(d['detected_stars'])[sel];q=m[:,0]+1j*m[:,1]
    scale,t=np.linalg.lstsq(np.column_stack((np.r_[z[ix2[sel]],c[ix]],np.ones(sel.sum()+len(ix)))),np.r_[q,o],rcond=None)[0]
    zz=z*scale+t;tree2=cKDTree(np.c_[zz.real,zz.imag])
    dis2,ix2=tree2.query(np.array(d['detected_stars']));match=dis2<=d['matching_tolerance']
   if match.sum()==d['genuine_stars']:
    return ','.join(sorted(ids[k] for k in ix2[match]))+'|'+','.join(sorted(d['possible_fiducial_ids'][k] for k in ix))
 raise ValueError('constellation')
def binary(d):
 w=d['width'];xs,ys=np.array(d['traces'],dtype=np.int64).T
 A=np.column_stack(((xs[:,None]>>np.arange(w))&1,np.ones(len(xs),dtype=int)))
 B=(ys[:,None]>>np.arange(w))&1
 X=np.zeros((w+1,w),dtype=int);known=set();rng=np.random.default_rng(42)
 for _ in range(5000):
  ii=rng.choice(len(A),w+1,replace=False)
  try:C=modsolve(A[ii],B[ii],2)
  except ValueError:continue
  errs=((A@C)%2!=B).sum(0)
  for j in range(w):
   if errs[j]<=d['max_faults_per_output_bit']:X[:,j]=C[:,j];known.add(j)
  if len(known)==w:break
 else:raise ValueError('binary')
 Y=(np.array(d['capture'])[:,None]>>np.arange(w))&1
 vals=modsolve(X[:-1].T,(Y^X[-1]).T,2).T@ (1<<np.arange(w))
 return ','.join(f'{v:05x}' for v in vals)
def phase(d):
 p=d['modulus'];nodes=d['nodes'];n=len(nodes);D=np.zeros((n,n),dtype=int);ids={k:i for i,k in enumerate(nodes)}
 for x in d['readings']:
  i,j=ids[x['a']],ids[x['b']];D[i,j]=x['delta'];D[j,i]=-x['delta']%p
 i=ids[d['anchor'][0]];ph=np.array([(d['anchor'][1]+Counter((D[i]+D[:,j])%p).most_common(1)[0][0])%p for j in range(n)])
 bad=[x['id'] for x in d['readings'] if (ph[ids[x['b']]]-ph[ids[x['a']]])%p!=x['delta']]
 assert len(bad)==d['faults']
 return ','.join(map(str,ph))+'|'+','.join(sorted(bad))
def watermark(d):
 a=np.frombuffer(base64.b64decode(d['rgb']),dtype=np.uint8).reshape(d['height'],d['width'],3)
 for flip in [False,True]:
  b=np.packbits([(a[y,x] if not flip else a[x,y]).sum()%2 for x,y in d['fiducials']]).tobytes()
  if hashlib.sha256(b).hexdigest()==d['answer_sha256']:return b.decode()
 raise ValueError('watermark')
def perspective(d):
 from fractions import Fraction
 A=[];b=[]
 for x,y,u,v in d['control']:
  u,v=map(Fraction,[u,v])
  A.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]]);b.extend([101*u,101*v])
 A=np.array(A,dtype=float);b=np.array(b,dtype=float);rng=np.random.default_rng(42)
 for _ in range(1000):
  ix=rng.choice(len(b)//2,4,replace=False);ix=np.ravel(np.column_stack([2*ix,2*ix+1]))
  try:z=np.linalg.solve(A[ix],b[ix])
  except np.linalg.LinAlgError:continue
  if np.sum((np.abs(A@z-b)>1e-6).reshape(-1,2).any(1))<=5:break
 else:raise ValueError('perspective')
 u,v=map(Fraction,d['photograph']);u,v=float(u),float(v)
 for x,y in itertools.product(range(1,12),repeat=2):
  if abs(np.dot(z[:3],[x,y,1])/(101+np.dot(z[6:],[x,y]))-u)<1e-6 and abs(np.dot(z[3:6],[x,y,1])/(101+np.dot(z[6:],[x,y]))-v)<1e-6:return f'{x},{y}'
 raise ValueError('perspective target')
def dendrite(d):
 pairs={}
 for a,b,v in d['replicates']:pairs.setdefault(tuple(sorted([a,b])),[]).append(v)
 heights=sorted((Counter(v).most_common(1)[0][0],a,b) for (a,b),v in pairs.items())
 sets={i:{i} for i in d['leaves']};ans=[]
 for h,a,b in heights:
  if sets[a]==sets[b]:continue
  u=sets[a]|sets[b]
  for i in u:sets[i]=u
  ans.append(str(h)+':'+','.join(sorted(u)))
 return ';'.join(ans)
def hamming(obs):
 cap,cal=[x['json'] for x in obs];codes=[]
 for n in range(16):
  d=[0,0,(n>>3)&1,0,(n>>2)&1,(n>>1)&1,n&1]
  for bit in [1,2,4]:d[bit-1]=sum(d[i-1] for i in range(1,8) if i&bit)%2
  codes.append(d)
 codes=np.array(codes);A=codes[[n for n,_ in cal['training']]];B=np.array([b for _,b in cal['training']]);perm=[];mask=[]
 for b in B.T:
  errs=(A!=b[:,None]).sum(0);j=np.minimum(errs,len(A)-errs).argmin();perm.append(j);mask.append(int(errs[j]>len(A)/2))
 planes={x['tag']:x['actual_plane'] for x in cal['plane_tags']}
 c=np.array(list(map(int,cap['bits']))).reshape(7,-1)
 c=c[np.argsort([planes[x] for x in cap['planes']])].T
 decoded=(c^mask)[:,np.argsort(perm)]
 nibs=np.abs(decoded[:,None,:]-codes[None,:,:]).sum(2).argmin(1)
 raw=bytes((nibs[::2]*16+nibs[1::2]).tolist())
 assert zlib.crc32(raw[:-4])==int.from_bytes(raw[-4:],'big')
 return raw[:-4].decode()+'|'+','.join(map(str,perm))+'|'+''.join(map(str,mask))
def stripe(obs):
 d=obs[0]['json'];groups={};p=d['field'];n=d['degree']+1
 for x in obs[1:]:
  raw=base64.b64decode(x['base64']);groups.setdefault(raw[:10],[]).append((Path(x['name']).stem,raw[10],list(struct.unpack('>20H',raw[11:]))))
 chunks={};bad=[]
 for records in groups.values():
  A=np.array([[pow(x,j,p) for j in range(n)] for _,x,_ in records]);B=np.array([v for _,_,v in records])
  for ix in itertools.combinations(range(len(A)),n):
   ix=list(ix)
   try:C=modsolve(A[ix],B[ix],p)
   except ValueError:continue
   wrong=((A@C)%p!=B).any(1)
   if wrong.sum()!=d['corrupt_per_group']:continue
   if C.max()>255:continue
   raw=bytes(C.ravel().tolist());k,l=raw[:2]
   if zlib.crc32(raw[:l+2])!=int.from_bytes(raw[l+2:l+6],'big'):continue
   chunks[k]=raw[2:l+2].decode();bad.extend(r[0] for r,b in zip(records,wrong) if b);break
  else:raise ValueError('stripe')
 return ''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad))
def placement(d):
 C=d['placement'];W=d['interaction'];D=d['distance'];n=len(C);dom=[{j for j,c in enumerate(row) if c is not None} for row in C];best=[10**9,None]
 def dfs(assign,used,cost):
  if len(assign)==n:
   if cost<best[0]:best[:]=cost,assign.copy()
   return
  rem=[i for i in range(n) if i not in assign]
  opts={i:dom[i]-used for i in rem}
  if any(not v for v in opts.values()):return
  cv={i:{s:C[i][s]+sum(W[i][j]*D[s][t] for j,t in assign.items()) for s in opts[i]} for i in rem}
  bound=sum(min(cv[i].values()) for i in rem)
  if cost+bound>=best[0]:return
  i=min(rem,key=lambda i:len(opts[i]))
  for s,v in sorted(cv[i].items(),key=lambda q:q[1]):dfs({**assign,i:s},used|{s},cost+v)
 dfs({},set(),0)
 return ','.join(str(best[1][i]) for i in range(n))+'|'+str(best[0])
def bitplanes(obs):
 d=obs[0]['json'];xs,ys=np.array(d['samples']).T
 A=(xs[:,None]>>np.arange(8))&1;B=(ys[:,None]>>np.arange(8))&1
 perm=[];mask=[]
 for b in B.T:
  e=(A!=b[:,None]).sum(0);j=np.minimum(e,len(A)-e).argmin();perm.append(j);mask.append(int(e[j]>len(A)/2))
 planes=[]
 for x in sorted(obs[1:],key=lambda x:x['name']):
  raw=base64.b64decode(x['base64'])
  planes.append([v for bit,n in struct.iter_unpack('<BI',raw) for v in [bit]*n])
 for ps in [planes,planes[::-1]]:
  bits=(np.array(ps).T^mask)[:,np.argsort(perm)]
  raw=bytes((bits@(1<<np.arange(8))).tolist())[:d['size']]
  if hashlib.sha256(raw).hexdigest()==d['archive_sha256']:return raw[256:304].decode()
 raise ValueError('bitplanes')
def polyform(d):
 board=set(itertools.product(range(d['width']),range(d['height'])))-set(map(tuple,d['holes']))
 anchors={k:tuple(v) for k,v in d['anchors'].items()};dom={}
 for k,shape in d['pieces'].items():
  opts=set();a=np.array(shape)
  for perm in itertools.permutations(range(2)):
   for sign in itertools.product([1,-1],repeat=2):
    b=a[:,perm]*sign
    for point in b:
     cells=frozenset(map(tuple,b-point+anchors[k]))
     if cells<=board and not any(v in cells for j,v in anchors.items() if j!=k):opts.add(cells)
  dom[k]=opts
 def dfs(dom,remaining,assigned):
  if not dom:return assigned if not remaining else None
  bycell={p:[] for p in remaining}
  for k,opts in dom.items():
   if not opts:return None
   for v in opts:
    for p in v:bycell[p].append((k,v))
  cell=min(bycell,key=lambda p:len(bycell[p]));key=min(dom,key=lambda k:len(dom[k]))
  opts=bycell[cell] if len(bycell[cell])<len(dom[key]) else [(key,v) for v in dom[key]]
  for k,v in opts:
   res=dfs({j:{s for s in ss if not s&v} for j,ss in dom.items() if j!=k},remaining-v,{**assigned,k:v})
   if res:return res
  return None
 out=dfs(dom,board,{})
 assert out
 return '|'.join(k+':'+','.join(f'{x}.{y}' for x,y in sorted(out[k],key=lambda p:(p[1],p[0]))) for k in sorted(out))
def fracture(d):
 n=d['vertices'];w=d['diagonal_cost'];dp={(i,i+1):(0,()) for i in range(n-1)}
 for span in range(2,n):
  for i in range(n-span):
   j=i+span;choices=[]
   for k in range(i+1,j):
    a,p=dp[i,k];b,q=dp[k,j];val=a+b;edges=list(p+q)
    for u,v in [(i,k),(k,j)]:
     if v-u>1 and (u,v)!=(0,n-1):val+=w[u][v];edges.append((u,v))
    choices.append((val,tuple(sorted(edges))))
   dp[i,j]=min(choices)
 val,edges=dp[0,n-1]
 return str(val)+'|'+','.join(f'{i}-{j}' for i,j in edges)
solvers={'Fragmented Seating':seating,'Projection Calc':projection,'Composite Register':composite,'Calibration Film':film,'Unwritten Parities':parity,'Walking Survey':walking,'Anonymous Scans':scans,'Overlapping Export':overlap,'Meridian Ash: Broken Datum':meridian,'Network Projection':network,'Relative Datum':relative,'Rotated Bit Bus':bitbus,'Mosaic of Salt: Damaged Tesserae':mosaic,'Shifted Scanlines':shifted,'Interference Spectrum':spectrum,'Scarred Inscription':scar,'Matching Vault':vault,'Anonymous Landmarks':landmarks,'Serpentine Film':serpentine,'Glass Orchard: False Plates':glass,'Interaction Ghost':interaction,'Sequence Alignment':alignment,'Trajectory Forge':trajectory,'Circular Multiplication':circular,'Cold Constellation: Twin Plates':constellation,'Binary Lattice':binary,'Phase Mesh':phase,'Three-Plane Watermark':watermark,'Perspective Survey':perspective,'Hidden Dendrite':dendrite,'Sheared Codebook':hamming,'Stripe Morgue':stripe,'Coupled Placement':placement,'Transposed Bitplanes':bitplanes,'Polyform Foundry':polyform,'Fracture Plane':fracture}

def main():
    if len(sys.argv)!=2:
        raise SystemExit("Usage: python Firefly_Darkroom_Solver.py 'Firefly Darkroom.zip'")
    raw=recover_archive(read_input(sys.argv[1]))
    prev,packets=recover_packets(raw)
    multi={"Calibration Film","Meridian Ash: Broken Datum","Relative Datum",
           "Mosaic of Salt: Damaged Tesserae","Matching Vault","Glass Orchard: False Plates",
           "Cold Constellation: Twin Plates","Sheared Codebook","Stripe Morgue",
           "Transposed Bitplanes"}
    for i in range(1,len(packets)+1):
        s=decrypt_packet(packets,i,prev)
        if i==len(packets):
            assert s.startswith("BYPASS_CTF{") and s.endswith("}")
            print("FLAG:",s)
            return
        rs=parse(s)
        assert len(rs)==2
        answers=[]
        print(f"Packet {i:02d}:")
        for title,desc,obs in rs:
            ans=solvers[title](obs if title in multi else obs[0]['json'])
            # Some observations supply SHA-256 or CRC; the following packet also
            # validates the exact canonical answer through successful decryption.
            answers.append(ans)
            print(f"  {title}: {ans}")
        prev="\n".join(answers)

if __name__=="__main__":
    main()
