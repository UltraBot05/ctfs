import sys,os,json,zlib,struct,urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
W=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,W)
from route import route
U='http://20.207.193.56:8790/';get=lambda p:urllib.request.urlopen(U+p,timeout=20).read()
pts=route(sys.argv[1]);idx={(t['x'],t['z']):t['path'] for t in json.loads(get('terrain-index.json')) if t['size']==32}
def load(k):
    d=zlib.decompress(get(idx[k]),-15);n,=struct.unpack_from('<i',d);o=4
    v=np.frombuffer(d,'<f4',11*n,o).reshape(-1,11)[:,:3]+[k[0],0,k[1]];o+=44*n
    c,=struct.unpack_from('<i',d,o);f=np.frombuffer(d,'<u4',c,o+4);o+=4+4*c
    m,=struct.unpack_from('<i',d,o);o+=4;s=0;g=[]
    for _ in range(m):
        q,l=struct.unpack_from('<IB',d,o);g.append((d[o+5:o+5+l].decode(),v[f[s:s+q]]));o+=5+l;s+=q
    return g
ks=sorted({(x//32*32,z//32*32) for x,z in pts})
with ThreadPoolExecutor(4) as e: T=dict(zip(ks,e.map(load,ks)))
out={}
for i,(x,z) in enumerate(pts):
    near=[];signs=[]
    for name,v in T[x//32*32,z//32*32]:
        w=v[(v[:,0]>=x-.01)&(v[:,0]<=x+1.01)&(v[:,2]>=z-.01)&(v[:,2]<=z+1.01)]
        if len(w):
            near.append((name,round(float(w[:,1].min()),1),round(float(w[:,1].max()),1)))
            if 'sign' in name: signs.append(float(w[:,1].min()))
    top=max(n[2] for n in near) if near else None
    y=min(signs) if signs else top
    if y is not None: out[str(i)]=y+1
    if i<4 or not signs: print(i+1,(x,z),'sign' if signs else 'top',y,near)
print(len(out),{int(k)+1:round(v,1) for k,v in out.items()})
json.dump(out,open(W+'/heights.tmp','w'))
