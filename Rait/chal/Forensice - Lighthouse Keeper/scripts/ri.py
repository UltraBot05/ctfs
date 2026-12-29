import struct, sys
exec(open(sys.argv[4]).read().split("names = {}")[0])
for owner, gen, oid, t, off, d in items:
    if t == 84 and owner == 257 and b'.tools' in d: print('diritem loc', struct.unpack_from('<QBQ', d, 0))
    if t == 132 and oid in (257,258,259) or (t==132 and oid>=256 and oid < 2**63):
        if len(d) >= 375:
            ct = struct.unpack_from('<QI', d, 327); ot = struct.unpack_from('<QI', d, 339)
            print('root', gen, oid, off, 'ctime', ct, 'otime', ot, 'uuid', d[247:263].hex(), 'parent', d[263:279].hex())
