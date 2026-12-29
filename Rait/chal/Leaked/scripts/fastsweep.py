import hashlib,time
from Crypto.Hash import keccak as _k
def kec(b): return _k.new(digest_bits=256,data=b).digest()
def sha3(b): return hashlib.sha3_256(b).digest()
def bl2s(b): return hashlib.blake2s(b).digest()
tb=bytes.fromhex("416b07d9b02754e9cccefe9448b399971745a101760536e6265edd753fed337d")
sb=b"8ebb65"; shb=bytes.fromhex("8ebb65")
algos={"keccak":kec,"sha3":sha3,"blake2s":bl2s}
def variants(w): return [("p",w),("p+s",w+sb),("s+p",sb+w),("p+hex",w+shb),("hex+p",shb+w)]
lists=["C:/hashcat/rockyou.txt",
       "C:/Users/B3ast/AppData/Local/Temp/claude/s/121996512730/scratchpad/wl/crackstation-human.txt"]
found=None
for wl in lists:
    print("### list",wl,time.strftime("%T"),flush=True)
    with open(wl,"rb") as f:
        for i,line in enumerate(f):
            w=line.rstrip(b"\r\n")
            for vn,vv in variants(w):
                for an,af in algos.items():
                    if af(vv)==tb: found=(an,vn,w);break
                if found:break
            if found:break
            if i%5000000==0 and i: print("  scanned",i,time.strftime("%T"),flush=True)
    if found:break
print(("!!! FOUND algo=%s scheme=%s pw=%r"%found) if found else "no match (keccak/sha3/blake all schemes, rockyou+64M)",flush=True)
