# Redacted
category: Forensics
board: Forensics
points:
author:
file: redacted.zip
flag: RAITCTF{t3xtm4p_s4v3s_4nn3x2173}

## Description
The handout is a published internal audit report PDF, `IA-2026-114_public_release.pdf`, with the sensitive parts blacked out, and a README asking us to recover the three pieces the auditor left in the report.

## Solution
### Overview
The redaction was rushed. The PDF was saved five times, so older object revisions stay append-only in the raw file. The three pieces come from a hidden page, an old revision, and a decrypted embedded annex. A custom Type3 font has a misleading `ToUnicode` map, so the rendered glyphs must be trusted over extracted text.

### 1. Count the saves
Counting `%%EOF` markers shows five incremental saves. Every earlier version of an object is still present, which is where the real pieces live.

### 2. Piece one: under the black box
The redaction on page 3 is a black Square annotation placed over text, not a flattened redaction. Deleting the annotation and rendering the area reveals the ANNEX-C key `PXVM-GKKU-49RP` and piece one `t3xtm4p`. Plain text extraction of these fields returns `PHYN-DWAH-T4CG` and `bl4ckb0x` because of the font map, so the rendered image is the source of truth.

### 3. Piece two: the v1.0 revision
The document-control table lists several versions. Scanning every decompressed object stream, including old revisions, finds three evaluator notes: `dr4ft`, `s4v3s` and `f1n4l`. The correct one is the v1.0 revision dated 19 November 2026, which gives piece two `s4v3s` and the tender reference `BHB/T/26/0417-OD`.

### 4. The seal word
The v1.0 save encodes a word in the leading whitespace of lines beginning with `obj` or `xref`, with space as 0 and tab as 1, eight bits per character. Decoding each save gives `mudflats`, `slipways` and `saltmarsh`. The v1.0 save decodes to `saltmarsh`.

### 5. Piece three: the embedded annex
Earlier object streams include an encrypted embedded `ANNEX-C.pdf`. The password is built from the three recovered words:

```text
PXVM-GKKU-49RP/BHB/T/26/0417-OD/saltmarsh
```

That decrypts the annex, whose text gives piece three `4nn3x2173`.

![solve.py recovers the three pieces from the PDF revisions and the decrypted annex. | --flag then assembles them, showing the rendered glyphs beat the misleading font map.](../assets/Forensice - Redacted/01-flag.jpeg)

### Traps
- The XMP metadata holds `RAITCTF{m3t4d4t4_1s_n0t_3v1d3nc3}`, a decoy that says so itself.
- The Type3 `ToUnicode` tokens `PHYN-DWAH-T4CG` and `bl4ckb0x` are decoys from the misleading font map.
- The `dr4ft` and `f1n4l` evaluator notes, and the `mudflats` and `slipways` seal words, come from the wrong revisions.
