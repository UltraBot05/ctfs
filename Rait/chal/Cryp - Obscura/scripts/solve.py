"""Obscura - RAITCTF crypto solve.

Run:  python solve.py        (needs pycryptodome; pure stdlib otherwise)

Reads ../obscura.zip (or an already-extracted archive.bin beside it), cracks the
two VeraCrypt layers, decrypts the hidden volume and prints the flag.

archive.bin is a VeraCrypt container:
  * outer volume  - password deduced from the plaintext evidence/ memos
  * hidden volume - password reconstructed from the outer volume's decoy files

Crypto: PBKDF2-HMAC-SHA512, 500000 iters, AES-256 in XTS mode (VeraCrypt default).
Everything below is implemented by hand so no VeraCrypt install is required.
"""
import hashlib, os, re, struct, sys, tempfile, zipfile
from Crypto.Cipher import AES

HERE = os.path.dirname(os.path.abspath(__file__))
SEC = 512
MASK = (1 << 128) - 1
OUTER_PW = "Nexora@2019"          # evidence: credential = owner identity @ migration year
HIDDEN_PW = "Project_Silent_47!"  # decoy files: Project_<id>  + trailing '!'


def locate_archive():
    """Return a path to archive.bin, extracting it from obscura.zip if needed."""
    for p in (os.path.join(HERE, "archive.bin"),
              os.path.join(HERE, "..", "obscura3", "archive.bin")):
        if os.path.isfile(p):
            return p
    zp = os.path.join(HERE, "..", "obscura.zip")
    tmp = os.path.join(tempfile.gettempdir(), "obscura_archive.bin")
    if not os.path.isfile(tmp):
        print(f"[*] extracting archive.bin from {os.path.relpath(zp, HERE)} ...")
        with zipfile.ZipFile(zp) as z:
            name = next(n for n in z.namelist() if n.endswith("archive.bin"))
            with z.open(name) as src, open(tmp, "wb") as dst:
                while chunk := src.read(1 << 20):
                    dst.write(chunk)
    return tmp


# ---- VeraCrypt / XTS-AES primitives -----------------------------------------
def gf2(t):
    x = int.from_bytes(t, "little") << 1
    if x >> 128:
        x ^= (1 << 128) | 0x87
    return (x & MASK).to_bytes(16, "little")


def xts_dec(key, ct, unit):
    """Decrypt one XTS region (used both for 512-byte headers and data sectors)."""
    enc = AES.new(key[32:64], AES.MODE_ECB)
    dec = AES.new(key[:32], AES.MODE_ECB)
    t = int.from_bytes(enc.encrypt(unit.to_bytes(16, "little")), "little")
    tw = bytearray()
    for _ in range(len(ct) // 16):
        tw += t.to_bytes(16, "little")
        t = ((t << 1) ^ (0x87 if t >> 127 else 0)) & MASK
    twi = int.from_bytes(tw, "little")
    pp = (int.from_bytes(ct, "little") ^ twi).to_bytes(len(ct), "little")
    return (int.from_bytes(dec.decrypt(pp), "little") ^ twi).to_bytes(len(ct), "little")


def open_header(fh, off, password):
    """Decrypt a VeraCrypt header at byte offset `off`. Returns layout dict or None."""
    fh.seek(off)
    hdr = fh.read(512)
    salt, enc = hdr[:64], hdr[64:512]
    key = hashlib.pbkdf2_hmac("sha512", password.encode(), salt, 500000, 64)
    d = xts_dec(key, enc, 0)
    if d[:4] != b"VERA":
        return None
    return {
        "vol_size":  struct.unpack(">Q", d[36:44])[0],
        "enc_start": struct.unpack(">Q", d[44:52])[0],
        "enc_len":   struct.unpack(">Q", d[52:60])[0],
        "master":    d[192:256],
    }


def decrypt_volume(fh, layout):
    """Decrypt a volume's data area to an in-memory image (XTS unit = absolute offset/512)."""
    mk = layout["master"]
    enc = AES.new(mk[32:64], AES.MODE_ECB)
    dec = AES.new(mk[:32], AES.MODE_ECB)
    start, length = layout["enc_start"], layout["enc_len"]
    fh.seek(start)
    out = bytearray()
    unit = start // SEC
    remaining = length
    while remaining > 0:
        data = fh.read(min(SEC * 4096, remaining))
        if not data:
            break
        for o in range(0, len(data), SEC):
            sec = data[o:o + SEC]
            t = int.from_bytes(enc.encrypt(unit.to_bytes(16, "little")), "little")
            tw = bytearray()
            for _ in range(SEC // 16):
                tw += t.to_bytes(16, "little")
                t = ((t << 1) ^ (0x87 if t >> 127 else 0)) & MASK
            twi = int.from_bytes(tw, "little")
            pp = (int.from_bytes(sec, "little") ^ twi).to_bytes(SEC, "little")
            out += (int.from_bytes(dec.decrypt(pp), "little") ^ twi).to_bytes(SEC, "little")
            unit += 1
        remaining -= len(data)
    return bytes(out)


# ---- minimal FAT32 reader ----------------------------------------------------
def fat_read_file(img, target):
    bps = struct.unpack("<H", img[11:13])[0]
    spc = img[13]
    rsvd = struct.unpack("<H", img[14:16])[0]
    nfat = img[16]
    spf = struct.unpack("<I", img[36:40])[0]
    root = struct.unpack("<I", img[44:48])[0]
    fat = img[rsvd * bps: (rsvd + spf) * bps]
    data_off = (rsvd + nfat * spf) * bps

    def chain(c):
        out, seen = [], set()
        while 2 <= c < 0x0FFFFFF8 and c not in seen:
            seen.add(c); out.append(c)
            c = struct.unpack("<I", fat[c * 4:c * 4 + 4])[0] & 0x0FFFFFFF
        return out

    def read(c):
        return b"".join(img[data_off + (x - 2) * spc * bps: data_off + (x - 1) * spc * bps]
                        for x in chain(c))

    found, visited = {}, set()

    def walk(clus):
        if clus in visited:
            return
        visited.add(clus)
        d, i, lfn = read(clus), 0, ""
        while i < len(d):
            e = d[i:i + 32]; i += 32
            if len(e) < 32 or e[0] == 0x00:
                break
            if e[0] == 0xE5:
                lfn = ""; continue
            if e[11] == 0x0F:
                lfn = (e[1:11] + e[14:26] + e[28:32]).decode("utf-16-le", "ignore").split("\x00")[0] + lfn
                continue
            base = e[0:8].decode("ascii", "ignore").rstrip()
            ext = e[8:11].decode("ascii", "ignore").rstrip()
            sname = base + ("." + ext if ext else "")
            name = lfn or sname; lfn = ""
            if sname in (".", ".."):
                continue
            clus2 = (struct.unpack("<H", e[20:22])[0] << 16) | struct.unpack("<H", e[26:28])[0]
            size = struct.unpack("<I", e[28:32])[0]
            if e[11] & 0x10:
                walk(clus2)
            else:
                found[name] = read(clus2)[:size]
    walk(root)
    return found.get(target)


def main():
    print("=" * 64)
    print(" OBSCURA  -  nested VeraCrypt volume solve")
    print("=" * 64)
    path = locate_archive()
    size = os.path.getsize(path)
    print(f"[*] container : {os.path.basename(path)}  ({size/1048576:.0f} MiB, full entropy, no magic)")
    fh = open(path, "rb")

    # Layer 1 - outer volume -------------------------------------------------
    outer = open_header(fh, 0, OUTER_PW)
    assert outer, "outer password failed"
    print(f"[1] OUTER password accepted : {OUTER_PW!r}  -> header magic 'VERA'")
    print(f"    AES-256 XTS, data @ {outer['enc_start']}, {outer['enc_len']/1048576:.0f} MiB FAT32 (decoy)")

    # Layer 2 - hidden volume ------------------------------------------------
    hidden = open_header(fh, 65536, HIDDEN_PW)
    assert hidden, "hidden password failed"
    print(f"[2] HIDDEN password accepted: {HIDDEN_PW!r}  -> header @ offset 65536")
    print(f"    hidden data @ {hidden['enc_start']}, {hidden['enc_len']/1048576:.0f} MiB FAT32")

    print("[3] decrypting hidden volume ...")
    img = decrypt_volume(fh, hidden)
    flag_file = fat_read_file(img, "flag.txt")
    flag = re.search(rb"RAITCTF\{[^}]*\}", flag_file or b"").group().decode()
    with open(os.path.join(HERE, "flag.txt"), "wb") as f:
        f.write(flag_file)
    print(f"[4] /flag.txt recovered from hidden FAT32  (saved beside solve.py)")
    print()
    print("    " + flag)
    print()
    return flag


if __name__ == "__main__":
    main()
