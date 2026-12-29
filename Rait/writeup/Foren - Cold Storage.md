# Cold Storage: RAITCTF Writeup

**Category:** Forensics · 300 pts
**Status:** Solved (flag accepted)

**Flag:** `RAITCTF{fr33l1st_wh1sp3rs_thumbn41ls_n3v3r_f0rg3t_j0urn4l_k3pt_th3_k3y_2e8490}`

## Challenge

We get a decrypted ext4 `userdata` partition from an Android 14 phone. Its owner deleted a chat, then pressed the panic button in a photo vault app. The task is to find "the three pieces she was paid for".

Each piece survives in a different place: SQLite free space, an orphaned thumbnail, and the ext4 journal.

## 1. Two apps matter

`debugfs -R "rdump / dump" cold_storage.img` extracts the live files. The relevant ones are:

- `io.nightjar.chat`: chat app, `nightjar.db`
- `com.coldstore.vault`: photo vault, with `vault.cfg`, `box/0001.cvb` and an encrypted thumbnail cache

The vault's preferences hold a complete flag, `RAITCTF{pr3fs_4r3_n0t_pr00f_882a49}`. It is a decoy.

## 2. Piece one: deleted chat messages

Message IDs in `nightjar.db` have gaps, and the app's bytecode sets `PRAGMA secure_delete=OFF`. Deleted rows are therefore unlinked but not erased. The raw database still holds messages from a contact called `corvid`, including:

> proof of delivery comes back in three pieces, joined with underscores inside RAITCTF{ }. piece one is in the week 50 manifest, piece two is written on the slip, piece three is in the box as it is now.

> week 49 went over a phone that got checked. everything in it is void now, the piece and the code.

The manifests are zlib-compressed. Week 50 is too long for one page, so it continues on a freed overflow page. Joining the two parts makes it decompress fully, with a valid checksum:

```text
week 50 manifest, bay 7. checked twice.
piece one: fr33l1st_wh1sp3rs
new box code: the seal off the slip exactly as printed, dashes too, then kestrel straight after. re-lock the box with it tonight.
```

The week 49 manifest is also recoverable. Its piece, `c0ld_tr41l_g0n3`, is the void one.

## 3. The breakthrough: the journal kept the config

Disassembling the vault's `classes.dex` gives its key derivations (`||` means concatenation):

| Data | Cipher | Key |
|---|---|---|
| `vault.cfg` | AES-256-GCM | `SHA256("coldstore/vault.cfg/v2" \|\| SHA256(signing cert))` |
| Thumbnails | AES-128-CTR | first 16 bytes of `SHA256("coldstore/thumbs/v1" \|\| vault_id)`; IV is the first 16 bytes of `SHA256(cache name)` |
| Box | AES-256-GCM | `PBKDF2-SHA256(code \|\| android_id, SHA256(signing cert) \|\| kdf_salt, 600000)` |

The panic button only overwrites `vault.cfg`, dropping `kdf_salt`. Without that salt the box can't be opened, even with the right code.

The config is small enough for ext4 to store it inside its 512-byte inode (`inline_data`). Whenever an inode block was journalled, the whole config went with it. Checking every inode-sized slot in the image recovers all three generations:

![Config generations 1 and 2 recovered with their salts, generation 3 wiped](assets/Foren%20-%20Cold%20Storage/01-breakthrough.png)

Generation 2 is the last one before the wipe.

## 4. Piece two: the thumbnail of the shredded slip

The app overwrote the slip photo with zeros before deleting it, but only deleted its thumbnail. The cache journal still lists the thumbnail's name and size (31146 bytes).

With `vault_id` from the config, I computed what an encrypted JPEG header would look like and searched each 4 KiB block for it. The match at `0x8255000` decrypts to a complete JPEG:

![Recovered container release slip](../chal/Foren%20-%20Cold%20Storage/scripts/slip.jpg)

- **Seal:** `CS-XPTV-NW6F`
- **Piece two:** `thumbn41ls_n3v3r_f0rg3t` (it wraps over two lines)

## 5. Piece three: the box "as it is now"

The remaining inputs are:

- **Code:** `CS-XPTV-NW6Fkestrel`
- **android_id:** `dfacaf3bfeb41c17`, the app's entry in `settings_ssaid.xml`
- **kdf_salt:** `68118e2acf4a8ad3e9d8b35c6b48a009`, from generation 2

The current box decrypts and passes GCM authentication, which also confirms the seal was read correctly:

![Full solver run ending in the flag](assets/Foren%20-%20Cold%20Storage/02-flag.png)

An older box is in the journal too. It opens with the week 49 code (`HLDU501258osprey`) and the generation 1 salt, giving `b0x_r3m3mb3rs_3v3ryth1ng_1f9627`. This is the last decoy, since the instructions ask for the box as it is *now*.

## 6. Reproduce it

From `chal/Foren - Cold Storage/scripts/`:

```powershell
python -I solve.py
```

It needs Python 3.14+ (built-in zstd) and the `cryptography` package. The seal, piece two, thumbnail name and size, and `android_id` were read during the analysis and are constants in the script. Everything else is recovered from the original zip.

<details>
<summary>Full <code>solve.py</code></summary>

```python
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
```

</details>

## Takeaways

- Deleting SQLite rows without `secure_delete` leaves their content in the file.
- Shredding a photo is not enough if a thumbnail of it is only deleted.
- Overwriting a file in place does not remove copies in the filesystem journal, and `inline_data` puts small files directly into journalled inodes.
- When several versions of the evidence exist, check which one is current before trusting a result.

## AI assistance

An AI assistant (Claude) carried out the analysis, wrote the script and drafted this write-up. The player submitted the flag and confirmed it was accepted. The two terminal screenshots are real captures of `solve.py` running locally; the capture helper printed the `PS>` line showing the command it ran.
