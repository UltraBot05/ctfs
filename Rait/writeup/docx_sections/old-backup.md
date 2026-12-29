# Old Backup
category: Cryptography
board: Crypto
points:
author:
file: old-backup.zip
flag: RAITCTF{kn0wn_pl41nt3xt_br34ks_z1pcrypt0}

## Description
A legacy backup archive. The handout old-backup.zip holds an inner ZIP whose entries are encrypted with the old PKZIP ZipCrypto scheme. Recover the contents and read the flag.

## Solution
### Overview
The outer old-backup.zip is not encrypted: it holds an inner `Crypto-old_backup/challenge.zip` and a README. The inner archive has ten entries encrypted with legacy PKZIP ZipCrypto, all stored without compression. ZipCrypto has a known-plaintext weakness, so we do not need the password. One entry, `attachment_0417.dat`, is a PNG, which gives us a fixed run of known bytes to drive the attack.

### 1. Spot the known plaintext
`attachment_0417.dat` is a PNG despite its `.dat` name, so its first 16 bytes are the fixed PNG signature and IHDR header:

```text
89504e470d0a1a0a0000000d49484452
```

bkcrack's attack needs at least 12 known plaintext bytes including a contiguous run of at least 8. These 16 bytes cover that.

![The archive layout and the 16 known PNG header bytes used for the attack. | A stored ZipCrypto entry with known plaintext is all bkcrack needs, no password.](../assets/Cryp - Old Backup/01_known_plaintext.png)

### 2. Recover the internal keys
We extracted the inner ZIP from the outer one and wrote the 16 header bytes to a file, then ran bkcrack against that entry:

```bash
bkcrack -C inner.zip -c attachment_0417.dat -p png-header.bin
```

It recovered the three ZipCrypto internal keys:

```text
beb2fba5 ac90d3ba 011117e1
```

### 3. Decrypt and read the flag
The keys decrypt the whole archive without the original password:

```bash
bkcrack -C inner.zip -k beb2fba5 ac90d3ba 011117e1 -D old-backup-unlocked.zip
```

The decrypted `flag.txt` holds the flag. We confirmed the result: Python's `testzip()` returned `None` (CRC check passed) and `attachment_0417.dat` begins with the same PNG header used for the attack.

![The key recovery, the decrypt command, and the CRC verification of the unlocked archive. | The recovered keys open every entry, and the CRC check confirms the decrypt is correct.](../assets/Cryp - Old Backup/02_keys_flag.png)

### Traps
- The `.dat` extension hides that `attachment_0417.dat` is a PNG. Without spotting the PNG header there is no obvious known plaintext.
- The entries are stored, not deflated. A known-plaintext attack on ZipCrypto needs the plaintext to line up with the stored bytes, which only holds when the entry is uncompressed.
