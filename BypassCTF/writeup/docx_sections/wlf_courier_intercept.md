# WLF Courier Intercept
category: Forensics
points: 100
author: jasuskixd
file: WLF_Courier_Intercept.pcap
flag: BYPASS_CTF{7h3_3mp7y_ch4nn3l_r3m41n5}
full: writeup/teammate/WLF Courier Intercept.txt

## Description
A field unit near a Seattle roadblock recorded fragments of a WLF courier's last communication. Several copies of the transmissions survived, including messages from earlier sessions and material that arrived out of sequence. Follow the genuine exchange until the courier's concealed dispatch can be reconstructed.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The capture holds fragmented UDP traffic. A control record describes nine masked data streams; together they give a token. A notebook carried in `NOTE` packets has 17 encrypted pages, each keyed by the previous answer. Pages 1 to 16 are puzzles and page 17 is the flag. Our solver is the write-up file itself, `WLF Courier Intercept.txt`, which runs as a Python script (standard library only).

### 1. Reassemble the datagrams
Parse the little-endian PCAP and rebuild IPv4 fragments grouped by source, destination, protocol and IP ID, ordered by fragment offset. This gives 221 complete UDP datagrams. One of them starts with `WLCCTRL\0` followed by JSON.

### 2. Rebuild the token
Every data packet ends in a CRC32 (big-endian) over the rest; drop any that fail. The control JSON lists nine streams with an ID, epoch, start sequence, byte count, SHA-256 and calibration pairs. For each stream:

- keep `WLC4` packets with that stream ID and the right epoch (stale epochs are earlier sessions),
- order them by `(seq - start_sequence) mod 65536`,
- XOR with the stream's 4-byte mask, which is `a XOR b` for every calibration pair.

```
mask = bytes(x ^ y for x, y in zip(a, b))    # same for all pairs
chunk[j] = bytes(v ^ mask[(2*j + i) % 4] for i, v in enumerate(body))
```

Each 20-byte stream matched its SHA-256. Joined by ID and hex-encoded, they form the token.

### 3. Read the notebook
The 58 `NOTE` fragments are ordered by their 32-bit index and joined; the result matches `notebook_sha256` and is JSON with a salt and pages. Each page decrypts as:

```
key = sha256(answer + salt)
pad = HMAC-SHA256(key, u16be(n) + u32be(block))  # per 32-byte block
page = zlib.decompress(body XOR pad)             # checked against its SHA-256
```

Page 1 uses the token. Later pages use the exact previous answer with no trailing newline.

### 4. Solve pages 1 to 16
Each page is JSON with evidence and an answer format. The solver has one route per page:

| Page | Puzzle | Method |
|---|---|---|
| 1 | Two polynomials from unordered pairs | Berlekamp-Welch on the pair sums, then split f and g |
| 2 | Huffman telegraph | 4 interleaved lanes, burst repairs, unknown lengths, CRC32 |
| 3 | Shard rack | Reed-Solomon per group, drop bad shards, frame CRC |
| 4 | BWT weaves | MTF table from witnesses, inverse BWT, parent CRC chain |
| 5 | Drifting clocks | Fit gain, bias and step period per device, sort events |
| 6 | Convolutional code | Learn masks, Viterbi over 16 states, CRC32 |
| 7 | Hidden channel | Minimum-cost state path |
| 8 | Damaged copies | Edit-distance search with CRC32 |
| 9 | Alignment | Weighted edit-distance DP |
| 10 | Circular convolution | Invert the kernel mod p from probes |
| 11 | Numbered shares | x from `(x^2+17x+9, x^3+3x)`, Berlekamp-Welch |
| 12 | Adjacent probes | Invert the probe table |
| 13 | Permuted base32 | Alphabet from examples, CRC-valid records |
| 14 | Bit planes | Plane order and polarity from samples, RLE |
| 15 | Image scan | Marker scan, digest chain |
| 16 | Frames | CRC-valid pages, BLAKE2s digest chain |

On pages 15 and 16, follow parent links backwards from the given terminal digest, then reverse the payload order. Page 17 is the literal flag.

### Traps
- The capture contains earlier sessions and corrupted copies. Filter by CRC32 and by epoch before ordering.
- Sequence numbers wrap at 65536; subtract the start sequence modulo 65536.
