import hashlib
TARGET="416b07d9b02754e9cccefe9448b399971745a101760536e6265edd753fed337d"
tb=bytes.fromhex(TARGET)
S="8ebb65"
variants_salt = {
 "s":S.encode(), "S_upper":S.upper().encode(), "s_rev":S[::-1].encode(),
 "hexbytes":bytes.fromhex(S), "hexbytes_rev":bytes.fromhex(S)[::-1],
 "colon_s":(":"+S).encode(), "s_colon":(S+":").encode(),
}
def s256(b): return hashlib.sha256(b).digest()
found=None
with open("C:/hashcat/rockyou.txt","rb") as f:
    for i,line in enumerate(f):
        w=line.rstrip(b"\r\n")
        for sn,sv in variants_salt.items():
            if s256(w+sv)==tb: found=("p+"+sn,w);break
            if s256(sv+w)==tb: found=(sn+"+p",w);break
        if found:break
        # colon-joined explicitly
        if s256(w+b":"+S.encode())==tb: found=("p:colon:s",w);break
        if s256(S.encode()+b":"+w)==tb: found=("s:colon:p",w);break
        if i%3000000==0 and i: print("scanned",i,flush=True)
print(("!!! FOUND %s pw=%r"%found) if found else "no match (sweep2)",flush=True)
