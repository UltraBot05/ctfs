from keccak256 import keccak256 as k
tb=bytes.fromhex("416b07d9b02754e9cccefe9448b399971745a101760536e6265edd753fed337d")
sb=b"8ebb65"; shb=bytes.fromhex("8ebb65")
schemes={"k(p+s)":lambda w:k(w+sb),"k(s+p)":lambda w:k(sb+w),"k(p)":lambda w:k(w),
 "k(p+hex)":lambda w:k(w+shb),"k(hex+p)":lambda w:k(shb+w)}
names=list(schemes);funcs=[schemes[n] for n in names]
LIMIT=2_000_000
found=None
with open("C:/hashcat/rockyou.txt","rb") as f:
    for i,line in enumerate(f):
        if i>=LIMIT:break
        w=line.rstrip(b"\r\n")
        for n,fn in zip(names,funcs):
            if fn(w)==tb: found=(n,w);break
        if found:break
        if i%250000==0 and i: print("scanned",i,flush=True)
print(("!!! FOUND %s pw=%r"%found) if found else "no salted-keccak match (top %d)"%LIMIT,flush=True)
