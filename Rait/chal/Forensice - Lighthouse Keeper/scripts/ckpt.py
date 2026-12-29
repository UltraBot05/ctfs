import struct, sys, os, glob
def seg(i):
    g = glob.glob(f'seg_{i:04d}*.bin'); return open(g[0], 'rb').read() if g else None

def parse(body, tag):
    n = struct.unpack_from('<I', body, 0)[0]; o = 4; out = []
    try:
        for _ in range(n):
            ino, mode, size, mt, parent, nl = struct.unpack_from('<IIQQIH', body, o); o += 30
            name = body[o:o+nl].decode(errors='replace'); o += nl
            ne = struct.unpack_from('<I', body, o)[0]; o += 4
            ext = [struct.unpack_from('<QIIQI', body, o + 28 * k) for k in range(ne)]; o += 28 * ne
            out.append((ino, oct(mode), size, mt, parent, name, ext))
    except struct.error: print(tag, 'TRUNCATED after', len(out))
    return out

os.makedirs('files', exist_ok=True)
for tag, s, off, ln in [('ck41', 181, 0x0c, None), ('ck43torn', 881, 0x0c, None)]:
    d = seg(s); body = d[off:] if ln is None else d[off:off+ln]
    for ino, mode, size, mt, parent, name, ext in parse(body, tag):
        print(tag, ino, mode, size, mt, 'parent', parent, repr(name), [(e[0], e[1], e[2], e[3]) for e in ext])
        if mode.startswith('0o10'):
            buf = bytearray(size)
            for fo, l, si, sid, so in ext:
                sd = seg(si)
                if sd is None: print('   missing seg', si); continue
                buf[fo:fo+l] = sd[so:so+l]
            open(f'files/{tag}_{ino:02d}_{name}', 'wb').write(buf)
