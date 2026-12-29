import hashlib
TARGET = "416b07d9b02754e9cccefe9448b399971745a101760536e6265edd753fed337d"
tb = bytes.fromhex(TARGET)
S = "8ebb65"
sb = S.encode()
shb = bytes.fromhex(S)  # hex-decoded salt (3 bytes)

def s256(b): return hashlib.sha256(b).digest()
def s256h(b): return hashlib.sha256(b).hexdigest()
def md5h(b): return hashlib.md5(b).hexdigest()
def sha1h(b): return hashlib.sha1(b).hexdigest()

# each scheme: name -> function(w_bytes)->digest bytes
schemes = {
 "sha256(p)": lambda w: s256(w),
 "sha256(p+s)": lambda w: s256(w+sb),
 "sha256(s+p)": lambda w: s256(sb+w),
 "sha256(p+hexsalt)": lambda w: s256(w+shb),
 "sha256(hexsalt+p)": lambda w: s256(shb+w),
 "sha256(sha256(p))": lambda w: s256(s256(w)),
 "sha256(sha256hex(p))": lambda w: s256(s256h(w).encode()),
 "sha256(sha256hex(p)+s)": lambda w: s256(s256h(w).encode()+sb),
 "sha256(s+sha256hex(p))": lambda w: s256(sb+s256h(w).encode()),
 "sha256(sha256(p).digest+s)": lambda w: s256(s256(w)+sb),
 "sha256(s+sha256(p).digest)": lambda w: s256(sb+s256(w)),
 "sha256(sha256hex(p)+hexsalt)": lambda w: s256(s256h(w).encode()+shb),
 "sha256(sha256(p+s))": lambda w: s256(s256(w+sb)),
 "sha256(sha256hex(p+s))": lambda w: s256(s256h(w+sb).encode()),
 "sha256(sha256(s+p))": lambda w: s256(s256(sb+w)),
 "sha256(sha256hex(s+p))": lambda w: s256(s256h(sb+w).encode()),
 "sha256(md5hex(p)+s)": lambda w: s256(md5h(w).encode()+sb),
 "sha256(s+md5hex(p))": lambda w: s256(sb+md5h(w).encode()),
 "sha256(md5hex(p))": lambda w: s256(md5h(w).encode()),
 "sha256(sha1hex(p)+s)": lambda w: s256(sha1h(w).encode()+sb),
 "sha256(p+s+p)": lambda w: s256(w+sb+w),
 "sha256(s+p+s)": lambda w: s256(sb+w+sb),
 "sha256(p+s) x3 hex": lambda w: s256(s256h(s256h(s256h(w+sb).encode()+sb).encode()+sb).encode()) if False else s256(w),  # placeholder skip
}
# iterated sha256 hex N times of (p) and (p+s)
def iter_hex(w, n, salt_each=False, pre=b""):
    cur = pre + w
    for _ in range(n):
        cur = s256h(cur).encode()
    return s256(cur) if False else bytes.fromhex(s256h(cur))

names = list(schemes.keys())
funcs = [schemes[n] for n in names]
import io
found=None
with open("C:/hashcat/rockyou.txt","rb") as f:
    for i,line in enumerate(f):
        w=line.rstrip(b"\r\n")
        for n,fn in zip(names,funcs):
            try:
                if fn(w)==tb:
                    found=(n,w); break
            except Exception:
                pass
        if found: break
        if i%2000000==0 and i: print("scanned",i)
if found:
    print("!!! FOUND scheme=%s password=%r" % (found[0], found[1]))
else:
    print("no standard/nested scheme matched rockyou")
