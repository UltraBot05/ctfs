import sys,base64,hashlib,zlib,struct
import numpy as np
from PIL import Image
im=np.array(Image.open(sys.argv[1]).convert('L')).astype(int)<100
names='5WPUROVG674QMESZDJC3LBYKNXAI2HFT'
G={}
def atl(r,c):return im[91+10*r:98+10*r,37+10*c:42+10*c]
i=0
for r in range(96):
    for c in range(96):
        k=atl(r,c).tobytes()
        if k not in G:G[k]=names[i];i+=1
P=[(1020,112),(1308,112),(1596,112),(1020,438),(1308,438),(1596,438)]
V=[(0,0,72,58),(1,1,16,16),(0,0,2,58),(1,3,58,2),(1,0,2,16),(1,0,2,44)]
inv={v:np.frombuffer(k,bool).reshape(7,5) for k,v in G.items()}
D={d:inv[d] for d in '234567'}
def T(s):return np.array([[ch=='#' for ch in l] for l in s.split()])
D['0']=T('.###. #...# #..## #.#.# ##..# #...# .###.');D['1']=T('..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.')
D['8']=T('.###. #...# #...# .###. #...# #...# .###.');D['9']=T('.###. #...# #...# .#### ....# ....# .###.')
out=''
for (x,y),(f,rot,r0,c0) in zip(P,V):
    n=np.zeros((11,11),int)
    for r in range(11):
        for c in range(11):
            b=im[y+25*r+7:y+25*r+14,x+25*c+6:x+25*c+17]
            if b.any():
                t=''
                for q in (b[:,:5],b[:,6:]):
                    e=sorted(((q!=m).sum(),d) for d,m in D.items());t+=e[0][1]
                    if e[0][0]:print('ocr',e[:2])
                n[r,c]=int(t)
    w=np.rot90(n[:,::-1] if f else n,rot)
    L={int(w[r,c]):G[atl(r0+r,c0+c).tobytes()] for r in range(11) for c in range(11) if w[r,c]}
    assert sorted(L)==list(range(1,len(L)+1)),L
    s=''.join(L[k] for k in range(1,len(L)+1));print(s);out+=s
raw=base64.b32decode(out+"="*(-len(out)%8));print(out,raw)
d=open(sys.argv[1],'rb').read();i=8;R={}
while i<len(d):
    n,t=struct.unpack('>I4s',d[i:i+8])
    if t==b'aSTr':R[struct.unpack('>I',d[i+8:i+12])[0]]=d[i+12:i+8+n]
    i+=12+n
ct=R[1]
for k in (raw,raw.rstrip(b'\0'),raw.strip(),out.encode()):
    ks=hashlib.shake_256(b'SW'+struct.pack('>I',1)+k).digest(len(ct))
    try:print(zlib.decompress(bytes(a^b for a,b in zip(ct,ks))).decode());break
    except Exception as e:print(e)
