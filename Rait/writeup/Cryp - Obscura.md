# Obscura: RAITCTF Writeup

**Category:** Crypto · 200 pts
**Status:** Solved (flag recovered)

**Flag:** `RAITCTF{obscura-OuC0HMF3cjWlR5WZtQvk1DjCyzcHl7IkFpnIJBvERMEzfEbFo8}`

## Challenge

A 500 MiB `archive.bin` "recovered from the archived systems of Nexora Technologies", plus an `evidence/` folder of corporate emails and a maintenance memo. No key, no cipher named — the task is to *"regain access to the archive"* and find what the company hid.

## 1. What the container is

`archive.bin` is exactly 500 MiB (`524288000` = 500 × 1024 × 1024), the first MiB measures **7.9998 bits/byte** of entropy, and there is no header magic anywhere. A fixed round size, full entropy and an encrypted (i.e. invisible) header is the fingerprint of a **VeraCrypt volume**. The whole challenge is therefore: find the password.

## 2. Outer password — read the memos, not the noise

The evidence is one long misdirection. Six companies appear — Nexora, Aether, Veyron, Obsidian, Helix, Orion — each emailing about the "migration". The memo spells out the credential rule and the trap:

> The legacy credential convention used the company identity followed by the at-sign symbol and the migration year. … The original formatting included a separator symbol and retained the capitalization style used in the corresponding administrative records.

> No organization should be considered the original owner solely because its name appears in a maintenance report or migration correspondence.

So the credential is `Identity@year`, and the only thing that matters is **who actually owns the archive**. Aether/Veyron/Obsidian/Helix/Orion are only inspection, support, documentation and archival *providers*. The archive is Nexora's own system, record period 2018–2019, migration year **2019**:

```
Nexora@2019
```

Decrypting the 512-byte header with `PBKDF2-HMAC-SHA512` (500000 iters, VeraCrypt default) and AES-256-XTS yields the plaintext magic **`VERA`**. Password confirmed.

![Container fingerprint and both VeraCrypt headers cracked](assets/Cryp%20-%20Obscura/01-recon.png)

## 3. The outer volume is a decoy

The outer volume decrypts to a FAT32 filesystem (`MSDOS5.0`, boot signature `55AA`). It carries a believable but empty "company_backup" / "employee_records" / "investigation" tree. `backup_report.txt` gives the game away:

> All confidential records have been **transferred to the secured storage system**. The visible archive contains only the approved backup records.

That is a **VeraCrypt hidden volume**. The outer filesystem's job is only to hand you the rules for the second password:

| File | Clue |
|---|---|
| `investigation/incident_notes.txt` | project name written **in English, followed by its identifier**; title case |
| `investigation/recovery_log.txt` | project identifier **47**; convention `PROJECT_IDENTIFIER`; phrase ends with punctuation |
| `investigation/access_policy.txt` | project & identifier separated by **underscore**; identifier numeric; ends with **`!`**; title case |
| `final_report.txt` (project ref) | **Project: SILENT** |

Assembling the rules — `Project` + `_` + identifier `47` + `!` — gives:

```
Project_Silent_47!
```

## 4. Hidden volume → flag

A VeraCrypt hidden volume keeps its own header in the **second 64 KiB** of the container, at byte offset **65536**. Decrypting that header with `Project_Silent_47!` (same KDF/cipher) also returns `VERA`, and its layout points at a second FAT32 filesystem starting at offset `419299328`. Inside it is `/flag.txt`:

![Full solver run ending in the flag](assets/Cryp%20-%20Obscura/02-solve.png)

![flag.txt recovered from the hidden volume](assets/Cryp%20-%20Obscura/03-flag.png)

```
RAITCTF{obscura-OuC0HMF3cjWlR5WZtQvk1DjCyzcHl7IkFpnIJBvERMEzfEbFo8}
```

There is also a decoy string `RAITCTF{THE_SILENCE_WAS_THE_SECRET}` loose in the image; `flag.txt` is the real one.

## 5. Reproduce it

From `chal/Cryp - Obscura/scripts/`:

```powershell
python solve.py
```

Needs only `pycryptodome` (the XTS/AES and whole VeraCrypt header + hidden-volume decode are implemented by hand, so no VeraCrypt install is required). It reads `../obscura.zip`, cracks both layers, decrypts the hidden volume, writes `flag.txt` and prints the flag. The two passwords are constants in the script, with a comment on how each was deduced from the evidence. `recon.py` (the first screenshot) just fingerprints the container and confirms both headers decrypt to `VERA`.

<details>
<summary>Full <code>solve.py</code></summary>

```python
"""Obscura - RAITCTF crypto solve.

Run:  python solve.py        (needs pycryptodome; pure stdlib otherwise)

archive.bin is a VeraCrypt container:
  * outer volume  - password deduced from the plaintext evidence/ memos
  * hidden volume - password reconstructed from the outer volume's decoy files
Crypto: PBKDF2-HMAC-SHA512, 500000 iters, AES-256 in XTS mode (VeraCrypt default).
"""
import hashlib, os, re, struct, tempfile, zipfile
from Crypto.Cipher import AES

HERE = os.path.dirname(os.path.abspath(__file__))
SEC = 512
MASK = (1 << 128) - 1
OUTER_PW = "Nexora@2019"           # evidence: credential = owner identity @ migration year
HIDDEN_PW = "Project_Silent_47!"   # decoy files: Project_<id> + trailing '!'

def locate_archive():
    for p in (os.path.join(HERE, "archive.bin"),
              os.path.join(HERE, "..", "obscura3", "archive.bin")):
        if os.path.isfile(p):
            return p
    zp = os.path.join(HERE, "..", "obscura.zip")
    tmp = os.path.join(tempfile.gettempdir(), "obscura_archive.bin")
    if not os.path.isfile(tmp):
        with zipfile.ZipFile(zp) as z:
            name = next(n for n in z.namelist() if n.endswith("archive.bin"))
            with z.open(name) as src, open(tmp, "wb") as dst:
                while chunk := src.read(1 << 20):
                    dst.write(chunk)
    return tmp

def gf2(t):
    x = int.from_bytes(t, "little") << 1
    if x >> 128:
        x ^= (1 << 128) | 0x87
    return (x & MASK).to_bytes(16, "little")

def xts_dec(key, ct, unit):
    enc = AES.new(key[32:64], AES.MODE_ECB); dec = AES.new(key[:32], AES.MODE_ECB)
    t = int.from_bytes(enc.encrypt(unit.to_bytes(16, "little")), "little")
    tw = bytearray()
    for _ in range(len(ct) // 16):
        tw += t.to_bytes(16, "little")
        t = ((t << 1) ^ (0x87 if t >> 127 else 0)) & MASK
    twi = int.from_bytes(tw, "little")
    pp = (int.from_bytes(ct, "little") ^ twi).to_bytes(len(ct), "little")
    return (int.from_bytes(dec.decrypt(pp), "little") ^ twi).to_bytes(len(ct), "little")

def open_header(fh, off, password):
    fh.seek(off); hdr = fh.read(512); salt, enc = hdr[:64], hdr[64:512]
    key = hashlib.pbkdf2_hmac("sha512", password.encode(), salt, 500000, 64)
    d = xts_dec(key, enc, 0)
    if d[:4] != b"VERA":
        return None
    return {"enc_start": struct.unpack(">Q", d[44:52])[0],
            "enc_len":   struct.unpack(">Q", d[52:60])[0],
            "master":    d[192:256]}

def decrypt_volume(fh, layout):
    mk = layout["master"]
    enc = AES.new(mk[32:64], AES.MODE_ECB); dec = AES.new(mk[:32], AES.MODE_ECB)
    start, length = layout["enc_start"], layout["enc_len"]
    fh.seek(start); out = bytearray(); unit = start // SEC; remaining = length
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

def fat_read_file(img, target):
    bps = struct.unpack("<H", img[11:13])[0]; spc = img[13]
    rsvd = struct.unpack("<H", img[14:16])[0]; nfat = img[16]
    spf = struct.unpack("<I", img[36:40])[0]; root = struct.unpack("<I", img[44:48])[0]
    fat = img[rsvd * bps: (rsvd + spf) * bps]; data_off = (rsvd + nfat * spf) * bps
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
        visited.add(clus); d, i, lfn = read(clus), 0, ""
        while i < len(d):
            e = d[i:i + 32]; i += 32
            if len(e) < 32 or e[0] == 0x00:
                break
            if e[0] == 0xE5:
                lfn = ""; continue
            if e[11] == 0x0F:
                lfn = (e[1:11] + e[14:26] + e[28:32]).decode("utf-16-le", "ignore").split("\x00")[0] + lfn
                continue
            base = e[0:8].decode("ascii", "ignore").rstrip(); ext = e[8:11].decode("ascii", "ignore").rstrip()
            sname = base + ("." + ext if ext else ""); name = lfn or sname; lfn = ""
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
    fh = open(locate_archive(), "rb")
    outer = open_header(fh, 0, OUTER_PW);      assert outer,  "outer password failed"
    hidden = open_header(fh, 65536, HIDDEN_PW); assert hidden, "hidden password failed"
    img = decrypt_volume(fh, hidden)
    flag = re.search(rb"RAITCTF\{[^}]*\}", fat_read_file(img, "flag.txt")).group().decode()
    print(flag)

if __name__ == "__main__":
    main()
```

</details>

## Takeaways

- A round-sized, headerless, maximum-entropy blob is a VeraCrypt/TrueCrypt volume; the whole game is the password.
- The "crypto" here is OSINT-in-a-can: the flag hinges on separating the *owner* from the *maintenance providers*, exactly the trap the memos set.
- VeraCrypt hidden volumes live at offset `65536`; decrypting that header with a second password proves one exists.
- You don't need VeraCrypt installed — the header is PBKDF2-SHA512 + AES-XTS, small enough to decode by hand.

## AI assistance

An AI assistant (Claude) carried out the analysis, wrote `recon.py` / `solve.py` and drafted this write-up. The three screenshots are real `PrintWindow` captures of actual console windows running the scripts locally (`recon.py`, `solve.py`, and `Get-Content flag.txt`).
