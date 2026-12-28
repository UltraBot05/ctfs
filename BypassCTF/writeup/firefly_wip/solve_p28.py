import struct, json, base64, zlib, numpy as np, itertools
raw=open('rec14.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
go=recs[1]; card={k:v for o in go['observations'] if isinstance(o.get('json'),dict) for k,v in o['json'].items()}
obs={o['name']:o for o in go['observations']}
FID=[tuple(c) for c in card['fiducial_bgr']]; CCRC=card['combined_crc32']
def loadbmp(nm):
    b=base64.b64decode(obs[nm]['base64'])
    off=struct.unpack('<I',b[10:14])[0]; w=struct.unpack('<i',b[18:22])[0]; h=struct.unpack('<i',b[22:26])[0]
    topdown=h<0; H=abs(h); stride=(w*3+3)//4*4
    rows=[]
    for r in range(H):
        row=b[off+r*stride:off+r*stride+w*3]
        rows.append(np.frombuffer(row,dtype=np.uint8).reshape(w,3))  # BGR
    img=np.array(rows if topdown else rows[::-1])  # top-to-bottom, [y][x][BGR]
    return img
def find_lattice(ref):
    H,W,_=ref.shape
    def pix(color):
        m=np.all(ref==np.array(color),axis=2); ys,xs=np.where(m); return list(zip(xs.tolist(),ys.tolist()))
    c0=pix(FID[0]); c1=pix(FID[1]); c2=pix(FID[2]); cands=[]
    for O in c0:
        for P1 in c1:
            u=(P1[0]-O[0],P1[1]-O[1])
            if not (u[0]==0 or u[1]==0): continue
            s2=u[0]*u[0]+u[1]*u[1]
            if s2==0: continue
            for P2 in c2:
                v=(P2[0]-O[0],P2[1]-O[1])
                if not (v[0]==0 or v[1]==0): continue
                if u[0]*v[0]+u[1]*v[1]!=0: continue
                if v[0]*v[0]+v[1]*v[1]!=s2: continue
                # all cells x,y 0..15 in bounds
                ok=True
                for x in range(16):
                    for y in range(16):
                        px=O[0]+x*u[0]+y*v[0]; py=O[1]+x*u[1]+y*v[1]
                        if not(0<=px<W and 0<=py<H): ok=False;break
                    if not ok: break
                if ok: cands.append((O,u,v))
    return cands
def read_frame(exp,ref,O,u,v,c):
    bits=[]
    for y in range(1,16):
        for x in range(1,16):
            px=O[0]+x*u[0]+y*v[0]; py=O[1]+x*u[1]+y*v[1]
            ch=(x+2*y+c)%3
            bits.append(int(exp[py][px][ch]^ref[py][px][ch])&1)
    # first 208 bits -> 26 bytes MSB first
    by=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,208,8))
    return by
frames=[]
for n in range(4):
    exp=loadbmp('plate-%d-exposed.bmp'%n); ref=loadbmp('plate-%d-reference.bmp'%n)
    lats=find_lattice(ref); assert lats,('no lattice',n)
    got=None
    for (O,u,v) in lats:
        for c in (0,1,2):
            by=read_frame(exp,ref,O,u,v,c)
            if struct.unpack('>I',by[22:26])[0]==(zlib.crc32(by[:22])&0xffffffff):
                try: msg=by[2:2+20].decode('ascii')
                except: continue
                got=(by[0],msg,c); break
        if got: break
    assert got,('no valid frame',n,'nlat',len(lats))
    frames.append(got); print('plate',n,'part',got[0],'c',got[2],'msg',got[1])
# find 3 frames (one per index 0,1,2) whose concat matches combined crc
byidx={0:[],1:[],2:[]}
for idx,msg,c in frames: byidx.setdefault(idx,[]).append(msg)
sol=None
for m0 in byidx.get(0,[]):
    for m1 in byidx.get(1,[]):
        for m2 in byidx.get(2,[]):
            full=m0+m1+m2
            if (zlib.crc32(full.encode())&0xffffffff)==CCRC: sol=full
assert sol,'no combo matches combined crc'
open('ans28.txt','w').write(sol); print('ANSWER',sol)
