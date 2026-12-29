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
