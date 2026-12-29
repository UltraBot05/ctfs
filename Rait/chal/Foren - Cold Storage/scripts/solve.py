"""Cold Storage - run: python solve.py   (Python 3.14+ for stdlib zstd, plus `cryptography`)
Reads ../cold-storage.zip, writes the recovered slip to slip.jpg beside this script."""
import hashlib, io, json, pathlib, re, struct, zipfile, zlib
from compression import zstd
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.serialization import Encoding, pkcs7

HERE = pathlib.Path(__file__).resolve().parent
PG = 4096
SSAID = "dfacaf3bfeb41c17"        # system/users/0/settings_ssaid.xml, com.coldstore.vault
THUMB = "c3b5460ce095196f043677fda04efbd720e64622b0bb75906cf003a5dd2f7e5a"  # REMOVEd in cache journal
THUMB_LEN = 31146                 # size from the same journal's CLEAN line
SEAL = "CS-XPTV-NW6F"             # read by eye from slip.jpg
PIECE2 = "thumbn41ls_n3v3r_f0rg3t"  # read by eye from slip.jpg (wraps over two lines)
sha = lambda b: hashlib.sha256(b).digest()
u32 = lambda b, o=0: struct.unpack_from("<I", b, o)[0]

with zipfile.ZipFile(HERE.parent / "cold-storage.zip") as z:
    img = zstd.decompress(z.read("Forensic-Cold_storage/cold_storage.img.zst"))
assert sha(img).hex() == "6fac3be55e1d67784d39aff38b0ed22a9ca680cfbdafdb87e0ee939d9b2245af"
blocks = range(0, len(img), PG)

# 1. Piece one: deleted week-50 message = zlib in a freed SQLite cell + its freed overflow page.
db = next(img[o:o + 73728] for o in blocks
          if img[o:o + 15] == b"SQLite format 3"
          and b"conversations" in img[o:o + PG])
def inflate(buf):
    d, out = zlib.decompressobj(), b""
    try:
        for b in buf: out += d.decompress(bytes([b]))
    except zlib.error: pass
    return d.eof, out             # eof => Adler-32 checksum matched
def deleted_messages():
    for m in re.finditer(rb"zlib(?=\x78\xda)", db):
        s = m.end()
        for cut in range(s + 10, (s // PG + 1) * PG - 3):
            p = int.from_bytes(db[cut:cut + 4], "big")
            if 1 < p <= len(db) // PG:
                ok, out = inflate(db[s:cut] + db[(p - 1) * PG + 4:p * PG])
                if ok: yield out.decode()
week50 = next(t for t in deleted_messages() if t.startswith("week 50"))
piece1 = re.search(r"piece one: (\S+)", week50)[1]
print("[1]", *[l for l in week50.splitlines() if not l.startswith("W50")], sep="\n    ")

# 2. vault.cfg is sealed with SHA256(label || SHA256(APK signing cert)).
def apk_cert():
    for o in blocks:
        if img[o:o + 4] == b"PK\3\4":
            try:
                a = zipfile.ZipFile(io.BytesIO(img[o:o + 16785]))
                if b"coldstore" in a.read("classes.dex"):
                    return pkcs7.load_der_pkcs7_certificates(a.read("META-INF/RELEASE.RSA"))[0]
            except (zipfile.BadZipFile, KeyError): pass
sig = sha(apk_cert().public_bytes(Encoding.DER))
cfg_key = AESGCM(sha(b"coldstore/vault.cfg/v2" + sig))

# Small files live inline in 512-byte inodes, so journalled inode blocks keep old versions.
def inline(o):
    size = u32(img, o + 4)
    if img[o + 1] >> 4 != 8 or not u32(img, o + 32) & 0x10000000 or not 60 < size < 400: return
    base = o + 128 + struct.unpack_from("<H", img, o + 128)[0]
    if u32(img, base) != 0xEA020000: return
    p, data = base + 4, img[o + 40:o + 100]
    while p < o + 496 and img[p]:
        nlen, idx, off, _, vlen = struct.unpack_from("<BBHII", img, p)
        if idx == 7 and img[p + 16:p + 16 + nlen] == b"data":
            data += img[base + 4 + off:base + 4 + off + vlen]
        p += 16 + (nlen + 3 & ~3)
    return data[:size]
cfgs, boxes = {}, {}
for o in range(0, len(img), 512):
    d = inline(o)
    if not d: continue
    if d[:4] == b"CVB1": boxes[u32(img, o + 16)] = d
    else:
        try: c = json.loads(cfg_key.decrypt(d[:12], d[12:], None)); cfgs[c["gen"]] = c
        except Exception: pass    # not a vault.cfg
for g in sorted(cfgs): print("[2] cfg gen", g, cfgs[g].get("kdf_salt", "WIPED"))

# 3. Deleted slip thumbnail: AES-CTR, key from vault_id, IV from cache name. Match JPEG magic.
key = sha(b"coldstore/thumbs/v1" + cfgs[2]["vault_id"].encode())[:16]
ctr = lambda b: Cipher(algorithms.AES(key), modes.CTR(sha(THUMB.encode())[:16])).decryptor().update(b)
want = ctr(b"\xff\xd8\xff")
off, slip = next((o, j) for o in blocks if img[o:o + 3] == want
                 for j in [ctr(img[o:o + THUMB_LEN])] if j.endswith(b"\xff\xd9"))
(HERE / "slip.jpg").write_bytes(slip)
print(f"[3] slip thumbnail carved at {off:#x} -> slip.jpg; seal {SEAL}; piece two: {PIECE2}")

# 4. Current (newest) box: PBKDF2(code + SSAID, sig || kdf_salt), config gen 2.
box, c = boxes[max(boxes)], cfgs[2]
k = hashlib.pbkdf2_hmac("sha256", (SEAL + "kestrel" + SSAID).encode(),
                        sig + bytes.fromhex(c["kdf_salt"]), c["iter"], 32)
note = AESGCM(k).decrypt(box[6:18], box[18:], box[:18]).decode()  # raises if anything is wrong
print("[4]", *note.strip().splitlines(), sep="\n    ")
piece3 = re.search(r"piece three: (\S+)", note)[1]
print(f"\nRAITCTF{{{piece1}_{PIECE2}_{piece3}}}")
