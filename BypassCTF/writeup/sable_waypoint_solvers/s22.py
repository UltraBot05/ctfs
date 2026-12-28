from drv import *
import numpy as np,base64,io,itertools,subprocess,zlib as Z
from PIL import Image
a,b=load(22);card=a['plate-card.json']
im=lambda n:np.array(Image.open(io.BytesIO(base64.b64decode(a[n]['base64']))).convert('RGB'))[:,:,::-1].astype(int)
fr=[]
for p in range(4):
    R,E=im(f'plate-{p}-reference.bmp'),im(f'plate-{p}-exposed.bmp');X=R^E;H,W=R.shape[:2]
    f=[[(int(x),int(y)) for y,x in np.argwhere((R==np.array(c)).all(2))] for c in card['fiducial_bgr']]
    k=0
    for o in f[0]:
        for u in f[1]:
            for v in f[2]:
                U=(u[0]-o[0],u[1]-o[1]);V=(v[0]-o[0],v[1]-o[1])
                if U[0]*U[1] or V[0]*V[1] or U[0]*V[0]+U[1]*V[1] or abs(sum(U))!=abs(sum(V)):continue
                g=[(o[0]+x*U[0]+y*V[0],o[1]+x*U[1]+y*V[1],x,y) for y in range(1,16) for x in range(1,16)]
                if not all(0<=q[0]<W and 0<=q[1]<H for q in g):continue
                k+=1
                for c in range(3):
                    B=''.join(str(X[q[1],q[0],(q[2]+2*q[3]+c)%3]&1) for q in g);r=bytes(int(B[i:i+8],2) for i in range(0,208,8))
                    if Z.crc32(r[:22])==int.from_bytes(r[22:],'big') and r[1]==20:fr.append((r[0],r[2:22].decode()));print(p,o,U,V,c,fr[-1])
    print(p,list(map(len,f)),k)
S={x+y+z for i,x in fr for j,y in fr for l,z in fr if (i,j,l)==(0,1,2) and Z.crc32((x+y+z).encode())==card['combined_crc32']};print(S)
c,s=json.loads(subprocess.run(['node','qap.js'],input=json.dumps(b['placement.json']),capture_output=True,text=True).stdout);print(c,s)
go(22,[S.pop(),','.join(map(str,s[0]))+f'|{c}'])
