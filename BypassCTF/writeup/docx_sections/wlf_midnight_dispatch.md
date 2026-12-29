# WLF Midnight Dispatch
category: Forensics
points: 150
author: jasuskixd
file: WLF_Midnight_Dispatch.pcap
flag: BYPASS_CTF{4_fr3qu3ncy_c4rr13d_h0p3}
full: writeup/teammate/WLF_Midnight_Dispatch.txt
solver: writeup/midnight_solver

## Description
A WLF field recorder recovered from an abandoned Seattle outpost captured the final exchange between two isolated stations. The transmissions arrived in fragments, and the record contains traces of earlier exchanges mixed with the last conversation. Everything stopped shortly after midnight. The surviving capture may reveal what the stations were trying to communicate before contact was lost.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The capture holds fragmented UDP traffic. A control message describes 7 XOR-masked streams; filtered, unmasked and interleaved, they inflate to a second pcap. That pcap has its own control record, a dispatch key and 18 encrypted records. Records 1 to 17 hold two puzzles each and record 18 is the flag.

Run it all with `python solve.py WLF_Midnight_Dispatch.pcap` from `writeup/midnight_solver/`. It needs numpy and takes about 30 seconds. `run1.py` to `run3.py` and `s4.py` cover steps 1 to 4, and `pN.py` solves the two puzzles of record N.

### 1. Reassemble IPv4 fragments
Wireshark shows thousands of UDP packets with odd port numbers. Many are IPv4 fragments, so the "ports" in later pieces are only data. Join fragments with the same source, destination, protocol and IP ID, ordered by fragment offset. A useful filter is `ip.flags.mf == 1 || ip.frag_offset > 0`.

### 2. Read SRCTRL9
One joined message starts with `SRCTRL9` and is JSON describing 7 data streams on source ports 42000 to 42006. Data packets have this layout:

```
"SR9" | stream (1) | sequence (2) | epoch (1) | length (2) | data | CRC32 (4)
```

Keep a packet only if its CRC32 is correct and its epoch matches SRCTRL9; the rest are corrupt or old traffic. Sort by `(sequence - first_seq) mod 65536`, because the counter wraps.

### 3. Unmask and interleave
SRCTRL9 gives 9 calibration pairs per stream, and `pair[0] XOR pair[1]` is the same 8 bytes every time. That is the stream key; for packet i the key starts at byte `i mod 8`. Each unmasked stream matched its SHA-256. Taking one byte from streams 0 to 6 in turn and zlib-decompressing gives a second pcap.

### 4. Get the dispatch from the second pcap
After fragment reassembly the second pcap has `LDC3` (instructions), `LDP3` (dispatch pieces) and `LDA3` (18 locked records). Two dispatch pieces have a fake twin with a valid CRC, so join the pieces in every combination and keep the one whose SHA-256 equals `anchor_sha256`. The hash is of the joined, still compressed bytes. Zlib-inflating them gives:

```
DISPATCH-E5B241C50A25B46745FF3982A11009449B701063650A22E0
```

### 5. Unlock the records
```
key  = shake_256(b"SR" + u32be(n) + previous).digest(len(record))
text = zlib.decompress(record XOR key)
```

For record 1, `previous` is the dispatch. After that it is the previous record's answers in printed order, joined by a newline. One wrong answer and the next record will not open.

### 6. Solve the 34 puzzles
Each puzzle's text states its answer format. The same few ideas cover most of them:

- Noisy samples: try all small parameter sets (clocks, bit swaps, masks, affine maps) and keep the one that fits the most samples.
- Damaged or fake copies: pick the real one by CRC32 or SHA-256, then follow parent links back from the trusted last hash.
- Wrong points on a polynomial: Berlekamp-Welch error correction.
- Cheapest path puzzles: dynamic programming or Viterbi.
- Audio puzzles: subtract the two stereo channels when stereo, calibrate on the pilot or training tones, then detect symbol by symbol.
- Missing data: XOR parity or polynomial interpolation.

Record 18 decompresses to the flag.

### Traps
- Fragment payloads look like real UDP ports in Wireshark. Reassemble before reading ports.
- Two dispatch pieces have decoy twins that pass CRC. Only the SHA-256 anchor separates them.
