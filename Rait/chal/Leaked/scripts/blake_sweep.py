import hashlib
tb=bytes.fromhex("416b07d9b02754e9cccefe9448b399971745a101760536e6265edd753fed337d")
Sa=b"8ebb65"; Sh=bytes.fromhex("8ebb65")
def mk(word):
    r=[]
    # blake2b-256 basic
    r.append(("b2b(p)",hashlib.blake2b(word,digest_size=32).digest()))
    r.append(("b2b(p+s)",hashlib.blake2b(word+Sa,digest_size=32).digest()))
    r.append(("b2b(s+p)",hashlib.blake2b(Sa+word,digest_size=32).digest()))
    # blake2 NATIVE salt param (ascii 6B fits b2b16/b2s8; hex 3B fits)
    for nm,sv in (("saltA",Sa),("saltH",Sh)):
        try: r.append((f"b2b_{nm}(p)",hashlib.blake2b(word,digest_size=32,salt=sv).digest()))
        except Exception: pass
        try: r.append((f"b2s_{nm}(p)",hashlib.blake2s(word,digest_size=32,salt=sv).digest()))
        except Exception: pass
        # native salt + key, and salt with person
        try: r.append((f"b2b_{nm}_key(p)",hashlib.blake2b(word,digest_size=32,key=sv).digest()))
        except Exception: pass
        try: r.append((f"b2s_{nm}_key(p)",hashlib.blake2s(word,digest_size=32,key=sv).digest()))
        except Exception: pass
    return r
found=None
with open("C:/hashcat/rockyou.txt","rb") as f:
    for i,line in enumerate(f):
        w=line.rstrip(b"\r\n")
        for n,d in mk(w):
            if d==tb: found=(n,w);break
        if found:break
        if i%3000000==0 and i: print("scanned",i,flush=True)
print(("!!! FOUND %s pw=%r"%found) if found else "no blake2 match (rockyou)",flush=True)
