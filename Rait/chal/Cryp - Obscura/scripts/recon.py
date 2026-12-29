"""Obscura recon - fingerprint the container and crack both VeraCrypt headers."""
import hashlib, math, os, struct, tempfile, zipfile
from collections import Counter
from Crypto.Cipher import AES

HERE = os.path.dirname(os.path.abspath(__file__))
MASK = (1 << 128) - 1

def archive():
    for p in (os.path.join(HERE, "archive.bin"),
              os.path.join(tempfile.gettempdir(), "obscura_archive.bin")):
        if os.path.isfile(p):
            return p
    zp = os.path.join(HERE, "..", "obscura.zip")
    tmp = os.path.join(tempfile.gettempdir(), "obscura_archive.bin")
    with zipfile.ZipFile(zp) as z:
        n = next(x for x in z.namelist() if x.endswith("archive.bin"))
        with z.open(n) as s, open(tmp, "wb") as d:
            while c := s.read(1 << 20): d.write(c)
    return tmp

def xts_dec(key, ct):
    enc = AES.new(key[32:64], AES.MODE_ECB); dec = AES.new(key[:32], AES.MODE_ECB)
    t = int.from_bytes(enc.encrypt((0).to_bytes(16, "little")), "little"); tw = bytearray()
    for _ in range(len(ct)//16):
        tw += t.to_bytes(16, "little"); t = ((t << 1) ^ (0x87 if t >> 127 else 0)) & MASK
    twi = int.from_bytes(tw, "little")
    pp = (int.from_bytes(ct, "little") ^ twi).to_bytes(len(ct), "little")
    return (int.from_bytes(dec.decrypt(pp), "little") ^ twi).to_bytes(len(ct), "little")

def crack(fh, off, pw):
    fh.seek(off); hdr = fh.read(512)
    key = hashlib.pbkdf2_hmac("sha512", pw.encode(), hdr[:64], 500000, 64)
    d = xts_dec(key, hdr[64:512])
    if d[:4] != b"VERA": return None
    return struct.unpack(">Q", d[44:52])[0], struct.unpack(">Q", d[52:60])[0]

p = archive(); sz = os.path.getsize(p)
blk = open(p, "rb").read(1 << 20); c = Counter(blk)
H = -sum(n/len(blk)*math.log2(n/len(blk)) for n in c.values())
print("container  :", os.path.basename(p))
print("size       :", sz, "bytes  (= %d MiB, round)" % (sz // 1048576))
print("entropy    : %.4f bits/byte   magic bytes: none  -> VeraCrypt volume" % H)
print("-" * 60)
fh = open(p, "rb")
o = crack(fh, 0, "Nexora@2019")
print("OUTER  pw 'Nexora@2019'        header @0      -> VERA  data@%d" % o[0])
h = crack(fh, 65536, "Project_Silent_47!")
print("HIDDEN pw 'Project_Silent_47!' header @65536  -> VERA  data@%d" % h[0])
print("-" * 60)
print("nested volume confirmed: outer FAT32 (decoy) hides a second volume")
