import struct, sys
src = open(sys.argv[4]).read().split("names = {}")[0]
exec(src)
T = []
for i in range(256):
    c = i
    for _ in range(8): c = (c >> 1) ^ (0x82F63B78 if c & 1 else 0)
    T.append(c)
def crc32c(b):
    c = 0xFFFFFFFF
    for x in b: c = T[(c ^ x) & 0xFF] ^ (c >> 8)
    return c ^ 0xFFFFFFFF
want = {}  # logical sector -> (owner, ino, fileoff, gen)
for owner, gen, oid, t, off, d in items:
    if t == 108 and owner in (257, 259) and d[20] != 0:
        bn, dnb = struct.unpack_from('<QQ', d, 21)
        for s in range(0, dnb, 4096): want[bn + s] = (owner, oid, off, d[20], bn)
cs = {}
for owner, gen, oid, t, off, d in items:
    if t == 128 and oid == 2**64 - 10:
        for k in range(len(d) // 4): cs.setdefault(off + 4096 * k, set()).add(struct.unpack_from('<I', d, 4 * k)[0])
print('sectors', len(want), 'with csum', sum(1 for s in want if s in cs))
for s, info in sorted(want.items()):
    if s not in cs: continue
    c = crc32c(rd(l2p(s), 4096))
    if c not in cs[s]: print('BAD', hex(s), info, hex(c), [hex(x) for x in cs[s]])
