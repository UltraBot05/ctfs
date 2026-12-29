import hashlib
from Crypto.Hash import keccak
def kec(b):return keccak.new(digest_bits=256,data=b).digest()
tb=bytes.fromhex("416b07d9b02754e9cccefe9448b399971745a101760536e6265edd753fed337d")
Sa=b"8ebb65"; Sh=bytes.fromhex("8ebb65")
schemes=[("k(p)",lambda w:kec(w)),("k(s+p)",lambda w:kec(Sa+w)),("k(p+s)",lambda w:kec(w+Sa)),
         ("k(hex+p)",lambda w:kec(Sh+w)),("k(p+hex)",lambda w:kec(w+Sh))]
found=None
wl="C:/Users/B3ast/AppData/Local/Temp/claude/s/121996512730/scratchpad/wl/crackstation-human.txt"
with open(wl,"rb") as f:
    for i,line in enumerate(f):
        w=line.rstrip(b"\r\n")
        for n,fn in schemes:
            if fn(w)==tb: found=(n,w);break
        if found:break
        if i%10000000==0 and i: print("scanned",i,flush=True)
print(("!!! FOUND %s pw=%r"%found) if found else "no keccak match (64M)",flush=True)
