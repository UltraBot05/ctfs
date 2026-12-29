import struct, hashlib, re
from shfs import rd, xdec, segsz, nseg, dstart
mk = bytes.fromhex(open('mk.hex').read())
for o in (0x10000, 0x20000):
    print('ckpt', hex(o), rd(o, 64).hex(' ', 8))
out = {}
for i in range(nseg):
    h = rd(dstart + i * segsz, 64)
    if h[:4] != b'SHSG': continue
    sid, idx, ln = struct.unpack_from('<QII', h, 8)
    k = hashlib.blake2b(b'shfs/seg' + h[8:16], digest_size=32, key=mk).digest()
    try: pt = xdec(k, h[0x28:0x40], rd(dstart + i * segsz + 64, ln + 16), h)
    except Exception as e: print('seg', i, 'DECRYPT FAIL', sid, ln); continue
    out[i] = pt
    open(f'seg_{i:04d}.bin', 'wb').write(pt)
    print('seg idx', i, 'id', sid, 'len', ln)
