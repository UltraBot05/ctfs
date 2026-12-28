import sys, json, struct, hashlib, hmac, zlib
import numpy as np

WAV = sys.argv[1]
OUT = sys.argv[2]
raw = open(WAV,'rb').read()

# ---- parse RIFF chunks ----
chunks = {}
off = 12
while off+8 <= len(raw):
    cid = raw[off:off+4]; csz = struct.unpack('<I', raw[off+4:off+8])[0]
    chunks[cid] = raw[off+8:off+8+csz]
    off += 8+csz+(csz&1)
cfg = json.loads(chunks[b'bCFG'])['signal']
arch = json.loads(chunks[b'bCFG'])['archive']
bdat = chunks[b'bDAT']

# ---- audio data ----
pcm = np.frombuffer(chunks[b'data'], dtype='<i2').astype(np.float64)
st = pcm.reshape(-1,2)          # (frames,2) L,R
cal = np.array(cfg['calibration'], dtype=np.float64)  # (96,2) pre-mix [source,interf]
nC = len(cal)

# recorded_n = M @ premix_n  ->  R = C @ M^T  -> solve M^T
R = st[:nC]            # (96,2)
C = cal                # (96,2)
MT,_,_,_ = np.linalg.lstsq(C, R, rcond=None)   # M^T (2,2)
M = MT.T
Mi = np.round(M)
print("M (rounded int):\n", Mi.astype(int))
print("fit residual (raw lstsq):", np.abs(C@MT - R).max())
Minv = np.linalg.inv(Mi)
premix = (Minv @ st.T).T        # (frames,2)
source = premix[:,0]
# verify against calibration
err = np.abs(source[:nC] - cal[:,0]).max()
print("source vs calibration max err:", err)

SR=cfg['sample_rate']
def template(mode,k,sf):
    n = np.arange(sf)
    t = n/sf
    chip = np.floor(16*t).astype(int)
    if mode=='FSK':   y = np.sin(2*np.pi*(k+2)*t)
    elif mode=='QAM': y = ((2*(k//4)-3)*np.sin(10*np.pi*t)+(2*(k%4)-3)*np.cos(10*np.pi*t))/6
    elif mode=='WALSH':
        p = np.array([bin(k&c).count('1')&1 for c in chip]); y = 1-2*p
    elif mode=='PPM':  y = (chip==k).astype(float)
    elif mode=='MULTI':
        y = sum(((1 if (k>>j)&1 else -1)*np.sin(2*np.pi*(j+3)*t)) for j in range(4))/4
    elif mode=='PWM':  y = np.where(chip<=k,1.0,-1.0)
    elif mode=='PSK':  y = np.sin(12*np.pi*t+2*np.pi*k/16)
    elif mode=='CHIRP':y = np.sin(2*np.pi*(3*t+(k+1)*t*t/2))
    else: raise ValueError(mode)
    return 1600.0*y

def detect(seg,mode,sf):
    best=None;bi=-1
    for k in range(16):
        tpl=template(mode,k,sf)
        d=np.sum((seg-tpl)**2)        # nearest template (amplitude known = 1600)
        if best is None or d<best: best=d;bi=k
    return bi

def affine_solve(det4, lbl4):
    # find a (odd),b in 0..15 s.t. det = (a*lbl+b)%16 for all 4
    for a in range(1,16,2):
        for b in range(16):
            if all((a*l+b)%16==d for l,d in zip(lbl4,det4)):
                ainv=pow(a,-1,16)
                return a,b,ainv
    return None

databytes=bytearray()
for bu in cfg['bursts']:
    mode=bu['mode']; sf=bu['symbol_frames']; fs,fe=bu['frames']
    nsym=(fe-fs)//sf
    det=[]
    for j in range(nsym):
        s0=fs+j*sf
        seg=source[s0:s0+sf]
        det.append(detect(seg,mode,sf))
    sol=affine_solve(det[:4], bu['training'])
    assert sol, (bu['number'],mode,det[:4],bu['training'])
    a,b,ainv=sol
    labels=[(ainv*(d-b))%16 for d in det]   # recovered labels (nibbles)
    nib=labels[4:]  # 12 nibbles
    bts=bytes((nib[i]<<4)|nib[i+1] for i in range(0,len(nib),2))
    databytes+=bts
    print(f"burst {bu['number']:2d} {mode:5s} det4={det[:4]} a={a} b={b} bytes={bts.hex()}")

print("\nconcatenated data bytes (hex):", databytes.hex())
print("len:", len(databytes))

# ---- token candidates ----
def try_token(tok_bytes, label):
    key=hashlib.sha256(tok_bytes).digest()
    nonce=bytes.fromhex(arch['nonce'])
    need=len(bdat); ks=bytearray(); ctr=0
    while len(ks)<need:
        ks+=hmac.new(key,nonce+struct.pack('>I',ctr),hashlib.sha256).digest(); ctr+=1
    pt_c=bytes(c^k for c,k in zip(bdat,ks[:need]))
    try:
        pt=zlib.decompress(pt_c)
    except Exception as e:
        print(f"[{label}] inflate fail: {e}"); return None
    h=hashlib.sha256(pt).hexdigest()
    ok = h==arch['sha256']
    print(f"[{label}] inflate ok len={len(pt)} sha256={h} match={ok}")
    return pt if ok else None

candidates=[
    (databytes.hex().encode(), "hex-ascii"),
    (bytes(databytes), "raw"),
    (databytes.hex().upper().encode(), "HEX-ascii"),
]
plaintext=None
for tb,lab in candidates:
    r=try_token(tb,lab)
    if r is not None:
        plaintext=r; print("TOKEN =", tb.decode('latin1')); break

if plaintext is not None:
    outwav=OUT+"/decoded_"+arch['filename'].replace(' ','_')
    open(outwav,'wb').write(plaintext)
    print("wrote", outwav, len(plaintext))
else:
    print("no token candidate matched")
