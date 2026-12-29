# FEDRA Blackout Logs
category: Forensics
points: 150
author: jasuskixd
file: FEDRA_Blackout_Logs.img
flag: BYPASS_CTF{7h3_c17y_n3v3r_w0k3}
solver: writeup/fedra_solver

## Description
When Boston's quarantine zone lost power, FEDRA personnel abandoned a storage device containing their final operational records. Parts of the device are unreadable, while other sections contain overlapping copies of the same information. A surviving record of the last completed operation may still exist among the damaged blocks. The challenge is to piece together what the personnel intended to preserve.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The image is a damaged block device with scrambled addresses and parity. Repairing it gives a second blob holding a hash-chained history, and the history spells a `DISPATCH-...` key. The key opens a chain of 17 SHAKE256-encrypted blocks: blocks 1 to 16 hold two puzzles each, and block 17 is the flag.

Run it all with `python solve.py FEDRA_Blackout_Logs.img` from `writeup/fedra_solver/`. It uses only the standard library and takes about 20 seconds. In that folder `s1.py` is step 1, `s2.py` is step 2, `s3.py` is step 3 and `qN.py` solves puzzle N (some files solve N and N+1).

### 1. Repair the drive
The file starts with `BLKCAP7` and a JSON note that states the rules. Block addresses are scrambled by a bit shuffle plus an XOR. The note's calibration pairs give both, so we unscrambled the addresses and followed the `root` index to 205 extents. A lost part is rebuilt by XORing the other four parts with the parity part. We joined the extents, trimmed, decompressed and checked the result against its SHA-256.

### 2. Walk the real history
The repaired blob starts with `BLKT2`. Bytes 6 to 37 are the SHA-256 of the last genuine history entry. Each entry is stored as two 16-byte fragments XOR the previous hash, with decoy candidates mixed in. For each step we kept the fragment pair whose SHA-256 matched the expected hash, then walked backwards to the start (24 entries). The entries tagged `D` decompress to the `DISPATCH-...` string, the first key.

### 3. Open the 17 blocks
```
key  = shake_256(b"BA" + n as 4 bytes, big endian + previous).digest(len(block))
data = zlib.decompress(block XOR key)
```

For block 1, `previous` is the dispatch. For block n, it is block n-1's two answers joined by a newline. A wrong answer means the next block fails to decompress, so every answer is checked by the next step.

### 4. Solve the 32 puzzles
Each puzzle has a JSON header with its exact rules and answer format. In order, the pairs were:

| Block | Puzzles |
|---|---|
| 1 | record chain, fragment timeline |
| 2 | crew scheduling, archive blocks |
| 3 | record matching, damaged strings |
| 4 | job shop, clock fitting |
| 5 | custom base32, image-hidden data |
| 6 | event ordering, BWT codec |
| 7 | bit shuffle, parity rows |
| 8 | motion tracking, XOR stripes |
| 9 | subset sum, station ordering |
| 10 | made-up language, ring overlap |
| 11 | page chain, seating logic |
| 12 | erasure code, image tiles |
| 13 | clock recovery, noisy log |
| 14 | DNA assembly, budget selection |
| 15 | code dictionary, polynomial code |
| 16 | affine cipher, chained frames |

With block 16's answers as `previous`, block 17 decompresses to the flag.

### Traps
- The history holds overlapping copies. Only the pair whose hash matches is genuine; walk back from the hash in the header, not forward from the first entry.
