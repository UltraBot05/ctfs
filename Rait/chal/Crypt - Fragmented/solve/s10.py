# run in WSL venv: python s10.py "<p1>" ... "<p9>"   (resumable via s10_state.txt)
import sys,os,time,hashlib,gmpy2
from Crypto.Cipher import AES
D='../extracted/raitctf-ten-pennants/10-the-last-clock/'
N=gmpy2.mpz(open(D+'n.txt').read()); T=int(open(D+'t.txt').read())
ck=open(D+'checkpoint.txt').read().strip()
seed=''.join(sys.argv[1:]).encode()
x0=gmpy2.mpz(int.from_bytes(hashlib.shake_256(seed).digest(256),'big'))%N
ST='s10_state.txt'; CH=1<<24
tick,x=0,x0
if os.path.exists(ST):
    s,v,h=open(ST).read().split()
    assert h==hashlib.sha256(seed).hexdigest(), 'state is for different pieces'
    tick,x=int(s),gmpy2.mpz(v,16)
t0=time.time(); start=tick
while tick<T:
    x=gmpy2.powmod(x,gmpy2.mpz(2)**CH,N); tick+=CH
    if tick==CH:
        ok=hashlib.sha256(int(x).to_bytes(256,'big')).hexdigest()==ck
        print('checkpoint', 'OK' if ok else 'MISMATCH', flush=True)
        if not ok: sys.exit(1)
    open(ST+'.tmp','w').write(f'{tick} {int(x):x} {hashlib.sha256(seed).hexdigest()}'); os.replace(ST+'.tmp',ST)
    if tick % (CH*16)==0:
        el=time.time()-t0; print(f'tick 2^24*{tick//CH}/{T//CH} eta {(T-tick)*el/(tick-start)/3600:.2f}h',flush=True)
raw=bytes.fromhex(open(D+'drawer.hex').read().strip())
key=hashlib.sha256(int(x).to_bytes(256,'big')).digest()
print(AES.new(key,AES.MODE_GCM,nonce=raw[:12]).decrypt_and_verify(raw[12:-16],raw[-16:]))
