# Lighthouse Keeper: RAITCTF Writeup

**Category:** Forensics
**Status:** Solved. **Accepted by RAITCTF (confirmed by the challenge participant after submitting the flag).**

**Flag:** `RAITCTF{r0ll_f0rw4rd_p4st_th3_t0rn_ch3ckp01nt_6502e8}`

## Challenge

Police seized the disk of a Linux box used by the negotiator of an extortion crew called Tidewater. The crew kept its payment ledger on a home-made encrypted filesystem written by the negotiator, and the box crashed during the raid. The question: *what was the last deal, and why does nobody want it on record?*

The attachment is a 4 GiB raw disk image (`lighthouse.img.zst`, `zstd -d --long=31`; the SHA-256 of the decompressed image matches `SHA256SUMS.txt`).

**Answer:** The last deal was a payment of 31 BTC on 2026-12-20 from **St Brigid's Children's Hospital**. The crew rule is "no hospitals", and the negotiator routed the money through the Lisbon broker into their own wallet instead of the crew pot. So they deleted the ledger row. The crash hit before that change was checkpointed, and the row is still recoverable from the encrypted filesystem's log.

## Decisive observation

The SHFS filesystem is log-structured. Its mount tool reads **only the last checkpoint** (`ckpt only!`), and its roll-forward option `-R` is unimplemented: it exits with error 41, matching `TODO rollfwd (41)` in the negotiator's notes. The last valid checkpoint is gen 41 (segment id 54). Session 14, which created `st_brigid.txt` and synced `ledger.db` from tmpfs, sits in segments 55–57 *after* that checkpoint. Segment 58 is a half-written checkpoint from the crash. Replaying the log by hand recovers the synced ledger, and the deleted row is still in a SQLite freeblock plus an overflow page.

## 1. Disk layout

A GPT disk with three partitions:

| # | Sectors | Contents |
|---|---|---|
| 1 | 2048–616447 | EFI (FAT32) |
| 2 | 616448–6277119 | btrfs, label `lantern` (Linux root + `/home`) |
| 3 | 6277120–8388574 | magic `SHFS`, the custom encrypted filesystem |

There was no btrfs-progs and no root access, so `btr.py` parses btrfs by brute force: it reads the chunk map from the superblock, scans every 16 KiB node, and dumps all inode, xattr, dir-item and file-extent items from every leaf. Stale copy-on-write leaves are included, so older file versions show up too.

## 2. The negotiator's notes

Subvolume 259 is mounted at `/home/keeper/.tools` (a dir item in keeper's home points to `(259, ROOT_ITEM)`). It holds `shfsd` (a static, stripped ELF that uses libsodium), `notes.md` and four versions of `shfs.conf`:

```
pass = harbour word . what the bad sector says . nanos when tools were born
  harbour word  -> pinned to the lighthouse photo
  bad sector    -> the one scrub keeps moaning about. read past the end, not the text
  nanos         -> all nine digits, from when ~/.tools itself came to be
rekey only rolls the salt, pass stays the same. conf must match the header (wrap epoch).
TODO rollfwd (41). until then never pull the plug mid sync.
```

| Part | Where | Value |
|---|---|---|
| harbour word | xattr `user.pin` on `Pictures/lighthouse_point_dusk.jpg` | `kittiwake` |
| bad sector | `csum.py` recomputes crc32c for every data sector of keeper's files and compares it with the csum tree. Exactly one fails: block 3 of `tide_tables_lantern_point.txt`. The file is 8997 bytes, so EOF is at byte 805 of that block; the bytes after EOF are the slack | `u0yE72b4Vs9Z` |
| nanos | `ri.py`: otime of subvolume 259 (its ROOT_ITEM, and the otime of its root inode 256) is `1797860218.676597305` | `676597305` |

Password: `kittiwake.u0yE72b4Vs9Z.676597305`.

**Salt:** each rekey left a different `shfs.conf`. The SHFS header stores the wrap time at offset 0x44: `0x6b292c45` = 1797860421. The conf written at exactly that time (inode 261, mtime 1797860421) has salt `b6c064ea1033c42a6dd14532132d3222`. That is the only salt that unlocks the key.

## 3. Reversing SHFS

Running `shfsd` itself was not an option in this session, so the format comes from static disassembly (`objdump -d`) alone:

- **Header** (0x98 bytes): `SHFS`, v1, segment size 0x100000, 1024 segments, data at 0x100000, two checkpoint slots (0x10000 and 0x20000), scrypt `N=2^17, r=8, p=1`, and the wrap epoch at 0x44. The 32-byte master key is sealed with **XChaCha20-Poly1305**. The nonce is at 0x4c, ciphertext+tag at 0x64–0x94, the AD is header bytes 0x00–0x4c, and the KEK is `scrypt(pass, salt)`. A crc32 of the header sits at 0x94.
- **Segment:** a 64-byte `SHSG` header (u64 seg id at +8, u32 index at +0x10, u32 length at +0x14, 24-byte nonce at +0x28). The payload is XChaCha20-Poly1305 with key `BLAKE2b-256(key=master, "shfs/seg" ‖ le64(seg id))`, using the whole 64-byte header as AD.
- **Checkpoint slot** (64 bytes, `SHCP`, crc32 at +0x3c): gen, seg id, seg index, offset and length of a snapshot. The snapshot is `u32 count`, then for each inode `u32 ino, u32 mode, u64 size, u64 mtime, u32 parent, u16 namelen, name, u32 n_ext`, followed by 28-byte extents `(u64 file_off, u32 len, u32 seg_idx, u64 seg_id, u32 payload_off)`.
- **Log record:** `u8 type, u8 flag, u16 pad, u32 ino, u32 len, payload`. Type 1 is an inode (`u32 mode, u32 parent, u64 size, u64 mtime`), type 2 a dirent (`u32 parent, u16 namelen, name`), type 3 a write (`u64 offset, data`), and type 5 a checkpoint snapshot.

Slot A is gen 41 and points to segment id 54, which checks out. Slot B (gen 42) points to segment id 58 at index 240, but index 240 holds id 53, so slot B is not a usable checkpoint. Segment 58 (index 881) fails AEAD authentication: it is the torn checkpoint write. Decrypting it as a plain ChaCha20 stream (`torn.py`) shows a valid snapshot header with garbage after the first few inodes.

## 4. Roll forward and carve

1. `ckpt.py` rebuilds every file as of checkpoint 41: `ops.log` (sessions 1–13), `ledger.db`, `note.txt`, and the victim notes in `comms/`.
2. `replay.py` applies the records from segments 55–57 on top of that state. That is the roll-forward the tool never implemented. Session 14 creates `st_brigid.txt` ("St Brigid: second call done. paid. wipe this file after sweep."), appends `session 14: syncing ledger from tmpfs` / `ledger synced, closing` to `ops.log`, and rewrites `ledger.db` (24 576 bytes) and `note.txt`.
3. The `payments` table of the rolled-forward `ledger.db` has live ids 1–56, with **42 and 55 missing**. `carve.py` locates the deleted cell. The freeblock header overwrote its first four bytes (payload-size varint, rowid, header-size byte), but the serial types survive. The script rebuilds the payload size from them, computes SQLite's local/overflow split (page size 1024, so 104 bytes minimum local), and follows the overflow pointer to page 24. The memo is split across the two: `…so it comes off th` + `RAITCTF{r0ll_f` in the cell, and `0rw4rd_p4st_th3_t0rn_ch3ckp01nt_6502e8}` on page 24.

The same database also holds two `FLAG{…}` strings: "keeper's note to self" in a live row, and a "Mirefield redo… test run" memo that is probably deleted row 42. Neither uses the `RAITCTF{…}` format, and the Mirefield one calls itself `f1rst_c4rv3d_r0w_1s_th3_d3c0y`. Both are decoys.

## Evidence

**01: breakthrough.** The master key unlocks with the epoch-matched salt, and the roll-forward replays session 14 (segment ids 55–57), which no checkpoint contains:

![Master key unlock and roll-forward of session 14](assets/Forensice%20-%20Lighthouse%20Keeper/01-breakthrough.png)

**02: flag.** The deleted payments row carved from the rolled-forward ledger, with the overflow page followed:

![Carved St Brigid's row with the flag](assets/Forensice%20-%20Lighthouse%20Keeper/02-flag.png)

Both are real `PrintWindow` captures of console windows running the scripts below on this machine. The only edit is cropping off the empty area below the prompt.

## Reproduce it

Scripts are in `chal/Forensice - Lighthouse Keeper/scripts/`. They need Python 3.14 (stdlib `compression.zstd`, `hashlib.scrypt`, `hashlib.blake2b`, `sqlite3`) and `cryptography` for ChaCha20-Poly1305. The image is expected at `chal/Forensice - Lighthouse Keeper/extracted/Forensic-Lighthouse/lighthouse.img` (or set `SHFS_IMG`). Run them from an empty working directory, because they write `mk.hex`, `seg_*.bin` and `files/` into the current directory.

```powershell
# decompress (stdlib, no zstd binary needed)
python -c "from compression import zstd; d=zstd.ZstdDecompressor(options={zstd.DecompressionParameter.window_log_max:31}); i=open('lighthouse.image.zst','rb'); o=open('lighthouse.img','wb'); [o.write(d.decompress(c)) for c in iter(lambda: i.read(1<<24), b'')]"
```

| Step | Command | Gives |
|---|---|---|
| password parts | `python btr.py <img> 315621376 p2` (then grep the output for `user.pin` and `.tools`) | btrfs files, xattrs, inode times |
| | `python csum.py <img> 315621376 x <scripts>/btr.py` | the one sector with a bad crc32c |
| | `python ri.py <img> 315621376 x <scripts>/btr.py` | subvolume 259 otime |
| unlock | `python shfs.py mk.hex` | master key |
| decrypt | `python segs.py` | `seg_<idx>.bin` per segment |
| torn ckpt | `python torn.py` | `seg_0881_torn.bin` (unauthenticated decrypt) |
| checkpoint 41 | `python ckpt.py` | `files/ck41_*` |
| roll forward | `python replay.py` | `files/rf_*` |
| flag | `python carve.py files/rf_09_ledger.db` | the deleted row and the flag |

`315621376` is partition 2's byte offset (616448 × 512). `shotwin.ps1 <title> <out.png> [-W w -H h]` is the PrintWindow helper used for the screenshots.

### `shfs.py`: key unwrap and segment crypto

```python
import struct, hashlib, sys, os
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305

# decompressed image (zstd -d --long=31 lighthouse.img.zst); override with SHFS_IMG
IMG = os.environ.get('SHFS_IMG') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'extracted', 'Forensic-Lighthouse', 'lighthouse.img')
P3 = 6277120 * 512
f = open(IMG, 'rb')
def rd(off, n): f.seek(P3 + off); return f.read(n)

def hchacha20(k, n16):
    s = list(struct.unpack('<4I', b'expand 32-byte k') + struct.unpack('<8I', k) + struct.unpack('<4I', n16))
    R = lambda v, c: ((v << c) | (v >> (32 - c))) & 0xffffffff
    def qr(a, b, c, d):
        s[a] = (s[a] + s[b]) & 0xffffffff; s[d] = R(s[d] ^ s[a], 16)
        s[c] = (s[c] + s[d]) & 0xffffffff; s[b] = R(s[b] ^ s[c], 12)
        s[a] = (s[a] + s[b]) & 0xffffffff; s[d] = R(s[d] ^ s[a], 8)
        s[c] = (s[c] + s[d]) & 0xffffffff; s[b] = R(s[b] ^ s[c], 7)
    for _ in range(10):
        qr(0, 4, 8, 12); qr(1, 5, 9, 13); qr(2, 6, 10, 14); qr(3, 7, 11, 15)
        qr(0, 5, 10, 15); qr(1, 6, 11, 12); qr(2, 7, 8, 13); qr(3, 4, 9, 14)
    return struct.pack('<8I', *(s[0:4] + s[12:16]))

def xdec(key, nonce24, ct, ad):
    return ChaCha20Poly1305(hchacha20(key, nonce24[:16])).decrypt(b'\0' * 4 + nonce24[16:], ct, ad)

hdr = rd(0, 0x98)
magic, ver = hdr[:4], struct.unpack_from('<H', hdr, 4)[0]
segsz, nseg, dstart = struct.unpack_from('<IIQ', hdr, 8)
ck = struct.unpack_from('<QQ', hdr, 0x18)
n, r, p = struct.unpack_from('<III', hdr, 0x28)
epoch = struct.unpack_from('<Q', hdr, 0x44)[0]

PASS = b'kittiwake.u0yE72b4Vs9Z.676597305'
SALTS = ['b6c064ea1033c42a6dd14532132d3222', '03d719c911163b8433957195b1b08d56',
         '88c82285109eefa48fc5d612408a9f5e', 'b9a5e1cb56492d050a788a87d1037a73']

def master():
    for s in SALTS:
        kek = hashlib.scrypt(PASS, salt=bytes.fromhex(s), n=1 << n, r=r, p=p, dklen=32, maxmem=1 << 30)
        try:
            mk = xdec(kek, hdr[0x4c:0x64], hdr[0x64:0x94], hdr[:0x4c]); print('salt ok', s); return mk
        except Exception: print('salt fail', s)
    sys.exit('no key')

if __name__ == '__main__':
    print(magic.decode(), 'v%d' % ver, 'seg', hex(segsz), 'x', nseg, 'scrypt N=2^%d r=%d p=%d' % (n, r, p), 'wrap epoch', epoch)
    mk = master()
    print('master', mk.hex())
    open(sys.argv[1], 'w').write(mk.hex())
```

### `replay.py`: roll-forward

```python
# Roll-forward: start from ck41 files, then replay log records of segments after it (id > 54).
# Record: u8 type, u8 flag, u16 pad, u32 ino, u32 len, payload[len]
#   1 inode: u32 mode, u64 size, u32 parent, u64 mtime   2 dirent: u32 parent, u16 nl, name   3 write: u64 off, data
import struct, glob, os
from shfs import rd, dstart, segsz
segs = []
for fn in glob.glob('seg_*.bin'):
    if 'torn' in fn: continue
    i = int(fn[4:8]); h = rd(dstart + i * segsz, 64)
    segs.append((struct.unpack_from('<Q', h, 8)[0], i, open(fn, 'rb').read()))
segs.sort()
names, data, sizes = {}, {}, {}
for f in glob.glob('files/ck41_*'):
    ino = int(f.split('_')[1]); names[ino] = f.split('_', 2)[2]; data[ino] = bytearray(open(f, 'rb').read())
for sid, i, d in segs:
    if sid <= 54: continue
    o = 0
    while o + 12 <= len(d):
        t, fl, ino, ln = struct.unpack_from('<BBxxII', d, o); p = d[o+12:o+12+ln]
        if t == 1:
            mode, parent, size, mt = struct.unpack_from('<IIQQ', p); sizes[ino] = size
            print(sid, 'inode', ino, oct(mode), size, 'parent', parent, 'flag', fl)
        elif t == 2:
            parent, nl = struct.unpack_from('<IH', p); names[ino] = p[6:6+nl].decode(); print(sid, 'dirent', ino, parent, names[ino], 'flag', fl)
        elif t == 3:
            off, = struct.unpack_from('<Q', p); buf = data.setdefault(ino, bytearray())
            if len(buf) < off + ln - 8: buf.extend(b'\0' * (off + ln - 8 - len(buf)))
            buf[off:off+ln-8] = p[8:]; print(sid, 'write', ino, off, ln - 8)
        else:
            print(sid, 'type', t, 'ino', ino, 'len', ln, p[:40])
        o += 12 + ln
for ino, buf in data.items():
    if ino in sizes: del buf[sizes[ino]:]
    open(f'files/rf_{ino:02d}_{names.get(ino, "ino")}', 'wb').write(buf)
```

### `carve.py`: deleted SQLite row

```python
# Carve the deleted payments row out of the rolled-forward ledger.db (freeblock), following its overflow chain.
# The freeblock header overwrote the cell's first 4 bytes (payload-size varint, rowid, header-size byte);
# the remaining record header (serial types) survives, so the payload layout can be rebuilt from it.
import struct, sqlite3, sys, textwrap
db = sys.argv[1] if len(sys.argv) > 1 else 'files/rf_09_ledger.db'
d = open(db, 'rb').read()
U = struct.unpack('>H', d[16:18])[0] - d[20]          # usable page size

def varint(b, o):
    v = 0
    for i in range(9):
        v = (v << 7) | (b[o] & 0x7f)
        if b[o] < 0x80: return v, o + 1
        o += 1

live = {r[0] for r in sqlite3.connect(f'file:{db}?mode=ro', uri=True).execute('select id from payments')}
print('live payment ids:', min(live), '..', max(live), 'missing:', sorted(set(range(min(live), max(live) + 1)) - live))

# serial types of payments(id, ts, counterparty, amount_btc, wallet, memo) after the lost header-size byte
pg = d.find(b"St Brigid")
hs = d.rfind(b'\x00', pg - 40, pg - 19 - 6)            # first serial type = 0 (rowid alias id)
types, o = [], hs
while len(types) < 6: t, o = varint(d, o); types.append(t)
hdr_len = 1 + (o - hs)
size = lambda t: (t - 12) // 2 if t >= 12 else {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 6, 6: 8, 7: 8, 8: 0, 9: 0}[t]
P = hdr_len + sum(map(size, types))
M = (U - 12) * 32 // 255 - 23; X = U - 35
K = M + (P - M) % (U - 4); local = K if K <= X else M
start = hs - 1                                        # payload starts at the (overwritten) header-size byte
payload = bytearray(d[start:start + local])
nxt = struct.unpack('>I', d[start + local:start + local + 4])[0]
while nxt:
    po = (nxt - 1) * (U + d[20]); print('overflow page', nxt)
    nxt = struct.unpack('>I', d[po:po + 4])[0]
    payload += d[po + 4:po + U]
payload = payload[:P]
vals, o = [], hdr_len
for t in types:
    n = size(t); raw = payload[o:o + n]; o += n
    vals.append(raw.decode() if t >= 13 and t % 2 else int.from_bytes(raw, 'big', signed=True) if 1 <= t <= 6 else None)
vals[5] = vals[5][:520] + ' ...'                     # memo continues with filler text
for k, v in zip(['id', 'ts', 'counterparty', 'amount_btc', 'wallet'], vals): print(f'{k:13}', v)
print('memo         ', textwrap.fill(vals[5], 96, subsequent_indent=' ' * 14))
```

## Takeaways

- With a log-structured filesystem, "mounted cleanly" only shows the last checkpoint. Everything logged after it is still on disk and can be replayed.
- A torn AEAD segment is not lost: the authentication fails, but a stream cipher still decrypts every byte that was actually written.
- `DELETE` in SQLite does not erase anything. The cell becomes a freeblock (only the first 4 bytes get overwritten), and the overflow pages stay where they were.
- btrfs keeps per-sector checksums, so a "bad sector" hint points straight at the one block whose crc32c does not match.

## AI assistance

An AI assistant (Claude) did the analysis, reverse-engineered `shfsd` from its disassembly, wrote the scripts in `chal/Forensice - Lighthouse Keeper/scripts/` (`shotwin.ps1` is reused from an earlier write-up) and drafted this write-up. Both screenshots are real window captures of the scripts running locally.
