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
