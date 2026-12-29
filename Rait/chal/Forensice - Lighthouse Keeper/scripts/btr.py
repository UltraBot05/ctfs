# Minimal btrfs leaf scanner: dumps every file extent version found in any leaf.
# ponytail: brute-force scans all 16K blocks instead of walking trees; catches stale CoW copies too.
import struct, sys, os, zlib
from compression import zstd

img, part_off, outdir = sys.argv[1], int(sys.argv[2]), sys.argv[3]
f = open(img, 'rb')
def rd(phys, n):
    f.seek(part_off + phys); return f.read(n)

sb = rd(0x10000, 4096)
assert sb[0x40:0x48] == b'_BHRfS_M'
fsid = sb[0x20:0x30]
total = struct.unpack_from('<Q', sb, 0x70)[0]
nodesize = struct.unpack_from('<I', sb, 0x94)[0]
chunks = []  # (logical, length, physical)
def parse_chunk(logical, d, o):
    length = struct.unpack_from('<Q', d, o)[0]
    nst = struct.unpack_from('<H', d, o + 44)[0]
    phys = struct.unpack_from('<Q', d, o + 48 + 8)[0]
    chunks.append((logical, length, phys))
    return 48 + 32 * nst
arr = sb[0x32b:0x32b + struct.unpack_from('<I', sb, 0xa0)[0]]
o = 0
while o < len(arr):
    oid, t, off = struct.unpack_from('<QBQ', arr, o); o += 17
    o += parse_chunk(off, arr, o)

def leaves():
    for p in range(0, total, nodesize):
        h = rd(p, nodesize)
        if h[0x20:0x30] != fsid: continue
        yield p, h

items = []
for p, h in leaves():
    gen, owner, nr, lvl = struct.unpack_from('<QQIB', h, 0x50)
    if lvl != 0: continue
    for i in range(nr):
        oid, t, off, doff, dsz = struct.unpack_from('<QBQII', h, 101 + 25 * i)
        d = h[101 + doff:101 + doff + dsz]
        if t == 228: parse_chunk(off, d, 0)
        items.append((owner, gen, oid, t, off, d))
chunks = sorted(set(chunks))
def l2p(lg):
    for l, n, ph in chunks:
        if l <= lg < l + n: return lg - l + ph
    raise KeyError(hex(lg))

names = {}
for owner, gen, oid, t, off, d in items:
    if t == 12:  # INODE_REF
        j = 0
        while j < len(d):
            nl = struct.unpack_from('<H', d, j + 8)[0]
            names.setdefault((owner, oid), set()).add((d[j+10:j+10+nl].decode(errors='replace'), off))
            j += 10 + nl
for k, v in sorted(names.items()): print('name', k, v)

def decomp(c, data, ram):
    if c == 0: return data
    if c == 1: return zlib.decompress(data)
    if c == 3: return zstd.decompress(data)[:ram] if True else None
    return b'[LZO:' + data[:0] + b'unsupported]'

os.makedirs(outdir, exist_ok=True)
seen = set()
for owner, gen, oid, t, off, d in items:
    if t != 108: continue
    egen, ram, comp, enc, oe, typ = struct.unpack_from('<QQBBHB', d, 0)
    if typ == 0:
        data = decomp(comp, d[21:], ram)
    else:
        bn, dnb, eoff, nb = struct.unpack_from('<QQQQ', d, 21)
        if bn == 0: continue
        raw = rd(l2p(bn), dnb)
        try: data = decomp(comp, raw, ram)[eoff:eoff + nb] if comp else raw[eoff:eoff + nb]
        except Exception as e: data = b'[decomp err %r]' % e
    key = (owner, oid, off, egen, len(data), hash(data))
    if key in seen: continue
    seen.add(key)
    nm = '_'.join(sorted(n for n, _ in names.get((owner, oid), {('ino%d' % oid, 0)})))
    nm = ''.join(c if c.isalnum() or c in '._-' else '_' for c in nm)[:60]
    fn = f'{outdir}/t{owner}_i{oid}_{nm}_off{off}_g{egen}'
    open(fn, 'wb').write(data)
    print('extent', owner, oid, nm, 'off', off, 'gen', egen, 'comp', comp, 'len', len(data))

print('=== XATTR / DIR names')
for owner, gen, oid, t, off, d in items:
    if t in (24, 84, 96) and owner not in (256, 2, 3, 4, 7, 10):
        j = 0
        while j + 30 <= len(d):
            dl, nl = struct.unpack_from('<HH', d, j + 25)
            nm = d[j+30:j+30+nl]; val = d[j+30+nl:j+30+nl+dl]
            print('item', t, owner, gen, oid, nm, val[:200])
            j += 30 + nl + dl
print('=== INODES')
for owner, gen, oid, t, off, d in items:
    if t == 1 and owner in (257, 258, 259):
        size, = struct.unpack_from('<Q', d, 16); mode, = struct.unpack_from('<I', d, 52)
        ts = [struct.unpack_from('<QI', d, 112 + 12*k) for k in range(4)]
        print('inode', owner, gen, oid, oct(mode), size, 'a/c/m/o', ts)
