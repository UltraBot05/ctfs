import hashlib
tb=bytes.fromhex("416b07d9b02754e9cccefe9448b399971745a101760536e6265edd753fed337d")
sb=b"8ebb65"; shb=bytes.fromhex("8ebb65")
try:
    from Crypto.Hash import keccak
    def kec(b): return keccak.new(digest_bits=256,data=b).digest()
    HAVE_KEC=True
except Exception:
    HAVE_KEC=False
def sha3(b): return hashlib.sha3_256(b).digest()
def bl2s(b): return hashlib.blake2s(b).digest()
schemes={
 "sha3(p+s)":lambda w:sha3(w+sb),"sha3(s+p)":lambda w:sha3(sb+w),"sha3(p)":lambda w:sha3(w),
 "sha3(p+hex)":lambda w:sha3(w+shb),"sha3(hex+p)":lambda w:sha3(shb+w),
 "blake2s(p+s)":lambda w:bl2s(w+sb),"blake2s(s+p)":lambda w:bl2s(sb+w),"blake2s(p)":lambda w:bl2s(w),
 "blake2s_key_s(p)":lambda w:hashlib.blake2s(w,key=sb).digest(),
}
if HAVE_KEC:
    schemes["keccak(p+s)"]=lambda w:kec(w+sb)
    schemes["keccak(s+p)"]=lambda w:kec(sb+w)
    schemes["keccak(p)"]=lambda w:kec(w)
print("keccak available:",HAVE_KEC,"schemes:",len(schemes),flush=True)
names=list(schemes); funcs=[schemes[n] for n in names]
found=None
with open("C:/hashcat/rockyou.txt","rb") as f:
    for i,line in enumerate(f):
        w=line.rstrip(b"\r\n")
        for n,fn in zip(names,funcs):
            try:
                if fn(w)==tb: found=(n,w);break
            except Exception: pass
        if found:break
        if i%4000000==0 and i: print("scanned",i,flush=True)
print(("!!! FOUND %s pw=%r"%found) if found else "no alt-algo match",flush=True)
