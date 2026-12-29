import struct, hashlib, re
from shfs import rd, hchacha20, dstart, segsz
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms
mk = bytes.fromhex(open('mk.hex').read())
i = 881
h = rd(dstart + i * segsz, 64)
sid, idx, ln = struct.unpack_from('<QII', h, 8)
k = hashlib.blake2b(b'shfs/seg' + h[8:16], digest_size=32, key=mk).digest()
ct = rd(dstart + i * segsz + 64, ln + 16)
sub = hchacha20(k, h[0x28:0x38])
pt = Cipher(algorithms.ChaCha20(sub, struct.pack('<I', 1) + b'\0' * 4 + h[0x38:0x40]), None).decryptor().update(ct[:ln])
open('seg_0881_torn.bin', 'wb').write(pt)
print(sid, idx, ln); print(re.findall(rb'[ -~]{4,}', pt))
