
  
**Challenge:** Redacted  
**Category:** Forensics  
**Archive:** `CTF/redacted.zip`  
**File:** `Redacted/IA-2026-114_public_release.pdf`
  
## Flag
  
```text
RAITCTF{t3xtm4p_s4v3s_4nn3x2173}
```
  
---
  
## Overview
  
The PDF was “redacted” in a hurry. It contains **five incremental saves** (`%%EOF` markers), so older versions of objects remain in the raw file even though the latest version appears redacted.
  
There are also several deliberate decoys:
  
- XMP metadata token: `RAITCTF{m3t4d4t4_1s_n0t_3v1d3nc3}`
- Earlier/later evaluator notes: `dr4ft`, `f1n4l`
- Earlier seal words: `mudflats`, `slipways`
  
The correct pieces come from the **v1.0 revision dated 19 November 2026** and the decrypted embedded ANNEX-C PDF.
  
---
  
## 1. Unzip and verify the archive
  
```bash
mkdir -p /tmp/redacted
unzip -o /mnt/d/Abhii/hermes/CTF/redacted.zip -d /tmp/redacted
cd /tmp/redacted/Redacted
ls -la
cat README.txt
cat SHA256SUMS
sha256sum IA-2026-114_public_release.pdf
```
  
Expected SHA-256:
  
```text
a1306a852d4e64f8100c9fe3401b2b5de176f9129d0e81b7b9a45c8bf131faa0  IA-2026-114_public_release.pdf
```
  
`README.txt`:
  
```text
Redacted  [forensics]
  
The Brackwater Harbour Board has published its internal audit report on a
disputed dredging contract, with the sensitive parts blacked out. A source
inside the Board says the redaction was done in a hurry, and that what the
Board tried to bury is still in the file.
  
Recover the three pieces the auditor left in the report.
  
File:  IA-2026-114_public_release.pdf
Flag:  RAITCTF{piece1_piece2_piece3}
```
  
---
  
## 2. Inspect the PDF structure and revisions
  
Install/check PyMuPDF:
  
```bash
python3 -c "import pymupdf; print(pymupdf.__doc__)"
```
  
Basic inspection:
  
```bash
python3 - <<'PY'
import pymupdf, re
  
path = 'IA-2026-114_public_release.pdf'
doc = pymupdf.open(path)
print('pages:', doc.page_count)
print('metadata:', doc.metadata)
print('embedded files:', doc.embfile_names())
for name in doc.embfile_names():
    print('---', name)
    print(doc.embfile_get(name).decode('utf-8', 'replace'))
print('--- XMP ---')
print(doc.get_xml_metadata())
PY
```
  
Important observations:
  
- 3 pages.
- Embedded file `release_note.txt`.
- XMP metadata contains the decoy token:
  
```text
RAITCTF{m3t4d4t4_1s_n0t_3v1d3nc3}
```
  
Do **not** submit that. It says metadata is not evidence.
  
Count the incremental saves:
  
```bash
python3 - <<'PY'
import re
data = open('IA-2026-114_public_release.pdf', 'rb').read()
for m in re.finditer(rb'%%EOF', data):
    print('EOF at', m.start())
PY
```
  
Output:
  
```text
EOF at 10995
EOF at 13760
EOF at 19137
EOF at 23069
EOF at 28110
```
  
Five `%%EOF` markers means the file was saved five times. Old object revisions remain append-only in the raw PDF.
  
---
  
## 3. Piece one — remove the black redaction annotation
  
The redaction on page 3 is a black **Square annotation** placed over text, not flattened redaction. Removing the annotation makes the underlying text visible.
  
```bash
python3 - <<'PY'
import pymupdf
  
doc = pymupdf.open('IA-2026-114_public_release.pdf')
p = doc[2]
  
print('annotations on page 3:')
for a in p.annots():
    print(a)
  
# Remove the black redaction box and render the previously covered area.
for a in list(p.annots()):
    p.delete_annot(a)
  
clip = pymupdf.Rect(50, 130, 550, 290)
pix = p.get_pixmap(matrix=pymupdf.Matrix(3, 3), clip=clip)
pix.save('/tmp/redacted/page3_noredact.png')
print('saved page3_noredact.png')
PY
```
  
After rendering, the uncovered text reads:
  
```text
ANNEX-C key: PXVM-GKKU-49RP
piece one:   t3xtm4p
```
  
### Why text extraction gives the wrong value
  
These two values use the custom `BHB Ledger` Type3 font (`/F3`). Its `ToUnicode` map is intentionally misleading.
  
Raw extracted text shows something like:
  
```text
PHYN-DWAH-T4CG
bl4ckb0x
```
  
But the actual **rendered glyph outlines** spell:
  
```text
PXVM-GKKU-49RP
t3xtm4p
```
  
Always trust the rendered page image for these fields.
  
So:
  
```text
ANNEX-C key = PXVM-GKKU-49RP
piece one   = t3xtm4p
```
  
---
  
## 4. Piece two — recover the v1.0 page 2 stream
  
The report's document-control table lists:
  
| Version | Date | Status |
|---|---|---|
| v0.3 | 03 Nov 2026 | Draft for Audit Committee |
| v0.9 | 12 Nov 2026 | Withdrawn |
| **v1.0** | **19 Nov 2026** | **Final draft, tabled at Board meeting** |
| v1.1 | 26 Nov 2026 | Approved by the Board |
| v1.1-P | 02 Dec 2026 | Public release, redacted |
  
All decompressed PDF streams can be scanned from the raw file, including old object revisions:
  
```bash
python3 - <<'PY'
import re, zlib
  
data = open('IA-2026-114_public_release.pdf', 'rb').read()
  
for m in re.finditer(rb'(\d+)\s+(\d+)\s+obj\b', data):
    start = m.start()
    num = int(m.group(1))
    end = data.find(b'endobj', start)
    body = data[start:end]
    si = body.find(b'stream')
    if si == -1:
        continue
  
    # Stream begins after the newline following 'stream'.
    s = body.find(b'\n', si) + 1
    if body[s:s+1] == b'\n':
        s += 1
    e = body.rfind(b'endstream')
    raw = body[s:e]
  
    try:
        dec = zlib.decompress(raw)
    except Exception:
        continue
  
    text = dec.decode('latin1', 'replace')
    if "Evaluator's note" in text or 'BHB/T/26/0417' in text:
        print('=' * 30, 'obj', num, 'at', start, '=' * 30)
        for line in text.splitlines():
            if "Evaluator's note" in line or 'BHB/T/26/0417' in line:
                print(line)
PY
```
  
Key results from the three candidate versions:
  
```text
obj 8 at 11895  -> Evaluator's note (piece two): dr4ft
obj 8 at 14833  -> Evaluator's note (piece two): s4v3s
                    BHB/T/26/0417-OD
obj 8 at 20104  -> Evaluator's note (piece two): f1n4l
```
  
The correct v1.0 revision is the one dated **19 November 2026**:
  
```text
piece two = s4v3s
tender reference = BHB/T/26/0417-OD
```
  
The earlier value `dr4ft` and later value `f1n4l` are decoys.
  
---
  
## 5. Decode the seal word from indentation
  
The v1.0 revision encodes a word in the leading whitespace of lines beginning with `obj` or `xref`.
  
Mapping:
  
- space = `0`
- tab = `1`
- 8 bits per character, MSB first
  
Script:
  
```bash
python3 - <<'PY'
import re
  
data = open('IA-2026-114_public_release.pdf', 'rb').read()
lines = data.splitlines(keepends=True)
  
# Boundaries of the five incremental saves.
bounds = [0]
for m in re.finditer(rb'%%EOF', data):
    e = m.end()
    if data[e:e+2] == b'\r\n':
        e += 2
    elif data[e:e+1] in (b'\r', b'\n'):
        e += 1
    bounds.append(e)
bounds[-1] = len(data)
  
for si, (a, b) in enumerate(zip(bounds, bounds[1:])):
    bits = ''
    pos = 0
    for line in lines:
        l = line.rstrip(b'\r\n')
        if a <= pos < b and re.match(rb'^[ \t]*(\d+\s+\d+\s+obj\b|xref\b)', l):
            ws = l[:len(l) - len(l.lstrip(b' \t'))]
            bits += ''.join('1' if c == 9 else '0' for c in ws)
        pos += len(line)
  
    out = ''
    for i in range(0, len(bits) // 8 * 8, 8):
        v = int(bits[i:i+8], 2)
        out += chr(v) if 32 <= v < 127 else '.'
  
    print(f'save {si}: range {a}-{b}, decoded = {out!r}')
PY
```
  
Output:
  
```text
save 0: range 0-11001, decoded = 'mudflats'
save 1: range 11001-13766, decoded = 'slipways'
save 2: range 13766-19143, decoded = 'saltmarsh'
save 3: range 19143-23075, decoded = ''
save 4: range 23075-28116, decoded = ''
```
  
The v1.0 save is `save 2`, so the seal word is:
  
```text
saltmarsh
```
  
---
  
## 6. Extract and decrypt the embedded ANNEX-C PDF
  
Earlier object streams include the embedded encrypted `ANNEX-C.pdf` as object `36`. There are two occurrences in the raw file. Extract both to files and try the password constructed from the three recovered words:
  
```text
<ANNEX-C key>/<tender reference>/<seal word>
PXVM-GKKU-49RP/BHB/T/26/0417-OD/saltmarsh
```
  
Extraction script:
  
```bash
python3 - <<'PY'
import re, zlib
  
data = open('IA-2026-114_public_release.pdf', 'rb').read()
  
for m in re.finditer(rb'(\d+)\s+(\d+)\s+obj\b', data):
    if int(m.group(1)) != 36:
        continue
    start = m.start()
    end = data.find(b'endobj', start)
    body = data[start:end]
    si = body.find(b'stream')
    s = body.find(b'\n', si) + 1
    if body[s:s+1] == b'\n':
        s += 1
    e = body.rfind(b'endstream')
    dec = zlib.decompress(body[s:e])
    fn = f'ANNEX-C_{start}.pdf'
    open(fn, 'wb').write(dec)
    print('saved', fn, len(dec), 'bytes')
PY
```
  
Decrypt and print the PDF:
  
```bash
python3 - <<'PY'
import glob, pymupdf
  
password = 'PXVM-GKKU-49RP/BHB/T/26/0417-OD/saltmarsh'
  
for fn in sorted(glob.glob('ANNEX-C_*.pdf')):
    print('=' * 20, fn)
    doc = pymupdf.open(fn)
    print('encrypted:', doc.is_encrypted)
    if doc.authenticate(password):
        for page in doc:
            print(page.get_text())
    else:
        print('password did not work')
PY
```
  
The successful output includes:
  
```text
ANNEX-C  Sealed evaluation working
Internal Audit Report IA-2026-114, v1.0, 19 November 2026
...
piece three: 4nn3x2173
```
  
So:
  
```text
piece three = 4nn3x2173
```
  
---
  
## 7. Combine the pieces
  
| Piece | Source | Value |
|---|---|---|
| Piece one | Page 3, rendered custom Type3 glyphs under black annotation | `t3xtm4p` |
| Piece two | v1.0 page 2 stream, 19 Nov 2026 | `s4v3s` |
| Piece three | Decrypted embedded ANNEX-C PDF | `4nn3x2173` |
  
Flag format:
  
```text
RAITCTF{piece1_piece2_piece3}
```
  
Final flag:
  
```text
RAITCTF{t3xtm4p_s4v3s_4nn3x2173}
```
  
---
  
## Decoys and pitfalls
  
| Decoy | Where found | Why it is wrong |
|---|---|---|
| `RAITCTF{m3t4d4t4_1s_n0t_3v1d3nc3}` | XMP metadata | Explicit metadata decoy |
| `PHYN-DWAH-T4CG` | Raw ToUnicode text extraction | Misleading custom Type3 font map |
| `bl4ckb0x` | Raw ToUnicode text extraction | Misleading custom Type3 font map |
| `dr4ft` | v0.9 / earlier evaluator note | Wrong revision |
| `f1n4l` | v1.1 / later evaluator note | Wrong revision |
| `mudflats` | Save 0 indentation | Wrong revision |
| `slipways` | Save 1 indentation | Wrong revision |
| `ANNEX-C_21061.pdf` | Other embedded copy | Does not decrypt with the v1.0 password |
  
## Files created during the solve
  
| Path | Purpose |
|---|---|
| `/tmp/redacted/Redacted/` | Extracted challenge files |
| `/tmp/redacted/page3_noredact.png` | Page 3 rendered after deleting black annotation |
| `/tmp/redacted/ANNEX-C_16800.pdf` | Encrypted ANNEX-C copy that decrypts |
| `/tmp/redacted/ANNEX-C_21061.pdf` | Other embedded copy/decoy |