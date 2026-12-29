# crosstalk
category: Forensics
points: 200
author: devjr
file: capture.pcap, dump.bin
flag: BYPASS_CTF{dns_txid_br34dcrumb_n0_s1gn4tur3_cr0ss_4rt1f4ct}
full: writeup/crosstalk_writeup.txt

## Description
An endpoint was beaconing out while an encrypted blob sat on disk. We captured the traffic and grabbed the blob. Work out what actually left the network — that traffic carries a 16-byte key — then open the blob with it.

dump.bin is a raw keystream XOR (no header). The keystream is SHA-256 in counter mode: for each 32-byte block i = 0,1,2,…, block_i = SHA-256(key + b"CTR" + i.to_bytes(4, "big")), concatenated.

Files: capture.pcap and dump.bin. Flag format: BYPASS_CTF{...}

## Solution
### Overview
The capture is 16 DNS queries to 10.0.0.53, one per second, all for the same hostname. The hex label in that hostname is a decoy. The 16-byte key travels one byte per packet in the low byte of the DNS transaction ID, while the high bytes spell an instruction. With the key, `dump.bin` decrypts with the SHA-256 counter-mode keystream given in the description.

### 1. Check the obvious channel
Every query asks for:

```
6e6f745f7468655f7265616c5f6368616e6e656c.example.com
```

The hex label decodes to `not_the_real_channel`. The hostname never changes between packets, so it carries no data.

### 2. Diff the packets byte by byte
We parsed the PCAP records (24-byte global header, 16-byte record headers) and printed every byte position whose value differs across the 16 packets. Only five positions change:

| Field | Values across packets | Verdict |
|---|---|---|
| IP identification | 0x1000, 0x1001, ... 0x100f | counter |
| IP header checksum | follows the IP ID | derived |
| UDP source port | 40000, 40001, ... 40015 | counter |
| DNS transaction ID, high byte | 0x55, 0x53, 0x45, 0x5f, ... | data |
| DNS transaction ID, low byte | 0x32, 0x85, 0xe6, 0x42, ... | data |

The transaction ID is the only field with non-sequential values.

### 3. Split the transaction IDs
The transaction ID is the first two bytes of the DNS message, after the 14-byte Ethernet header, the IP header and the 8-byte UDP header.

```python
hi  = bytes(t >> 8   for t in txids)   # b'USE_THE_LOW_IDS!'
key = bytes(t & 0xff for t in txids)   # 3285e642a1affbbb46ffa9749cebe34a
```

The high bytes say to use the low bytes, and the 16 low bytes are the key.

### 4. Decrypt dump.bin
```python
ks = b"".join(hashlib.sha256(key + b"CTR" + i.to_bytes(4, "big")).digest()
              for i in range((len(blob) + 31) // 32))
pt = bytes(a ^ b for a, b in zip(blob, ks))
```

The plaintext is mostly filler with the flag in the middle, so we pulled it out with the regex `BYPASS_CTF\{[^}]+\}`. The full script is in `writeup/crosstalk_writeup.txt`.

### Traps
- The hex hostname looks like the payload but decodes to a message saying it is not.
- The IP ID and source port also change, but only as counters.
