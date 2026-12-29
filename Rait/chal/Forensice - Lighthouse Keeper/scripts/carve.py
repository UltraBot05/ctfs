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
