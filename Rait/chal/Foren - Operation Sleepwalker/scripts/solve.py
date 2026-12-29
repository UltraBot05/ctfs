"""Operation Sleepwalker - run: python -I solve.py   (needs `cryptography`)
Reads ../operation-sleepwalker.zip only. Nothing from the evidence is executed."""
import collections, hashlib, hmac, io, pathlib, re, struct, zipfile, zlib
from datetime import UTC, datetime, timedelta
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305

un = struct.unpack_from
sha = lambda b: hashlib.sha256(b).hexdigest()
outer = zipfile.ZipFile(pathlib.Path(__file__).resolve().parent.parent / "operation-sleepwalker.zip")
ev = zipfile.ZipFile(io.BytesIO(outer.read("Sleepwalker/Operation_Sleepwalker.zip")))
read = lambda p: ev.read("Operation_Sleepwalker/" + p)

# --- E01 -> raw NTFS volume ---------------------------------------------------
def ewf(f):
    o, out = 13, []
    while True:
        kind = f[o:o + 16].rstrip(b"\0"); nxt, size = un("<QQ", f, o + 16); b = o + 76
        if kind == b"volume": spc, bps, total = un("<IIQ", f, b + 8)
        if kind == b"sectors": end = o + size
        if kind == b"table":
            n, = un("<I", f, b); base, = un("<Q", f, b + 8); e = un(f"<{n}I", f, b + 24)
            pos = [base + (x & 0x7FFFFFFF) for x in e] + [end]
            out += [zlib.decompress(f[pos[i]:pos[i + 1]]) if e[i] >> 31
                    else f[pos[i]:pos[i] + spc * bps] for i in range(n)]
        if kind == b"hash": md5 = f[b:b + 16]
        if nxt == o: break
        o = nxt
    raw = b"".join(out)[:total * bps]
    assert hashlib.md5(raw).digest() == md5, "E01 hash mismatch"
    return raw
disk = ewf(read("endpoint/LGX-CR-LT03.E01"))

# --- minimal NTFS: name -> content of every unnamed $DATA stream -----------------
def ntfs(d, C=4096):
    def attrs(r):
        r = bytearray(r); uo, cnt = un("<HH", r, 4)
        for i in range(1, cnt): r[i * 512 - 2:i * 512] = r[uo + 2 * i:uo + 2 * i + 2]
        o, = un("<H", r, 20)
        while o < 1016:
            t, l = un("<II", r, o)
            if t == 0xFFFFFFFF or not l: return
            if not r[o + 8]:
                n, v = un("<IH", r, o + 16); yield t, r[o + 9], bytes(r[o + v:o + v + n])
            elif t == 0x80 and not r[o + 9]:
                size, = un("<Q", r, o + 48); p = o + un("<H", r, o + 32)[0]; lcn, data = 0, b""
                while r[p]:
                    n, m = r[p] & 15, r[p] >> 4; cnt = int.from_bytes(r[p + 1:p + 1 + n], "little")
                    lcn += int.from_bytes(r[p + 1 + n:p + 1 + n + m], "little", signed=True)
                    data += d[lcn * C:(lcn + cnt) * C]; p += 1 + n + m
                yield t, 0, data[:size]
            o += l
    mft = next(v for t, _, v in attrs(d[4 * C:4 * C + 1024]) if t == 0x80)
    files = {}
    for i in range(24, len(mft) // 1024):
        r = mft[i * 1024:i * 1024 + 1024]
        if r[:4] != b"FILE": continue
        a = list(attrs(r)); names = [v[66:66 + 2 * v[64]].decode("utf-16le") for t, _, v in a if t == 0x30]
        for t, named, v in a:
            if t == 0x80 and not named and names: files[max(names, key=len)] = v
    return files
fs = ntfs(disk)

# --- keys (from version.dll) ----------------------------------------------------
def hkdf(ikm, salt, info):
    prk = hmac.digest(salt, ikm, "sha256"); return hmac.digest(prk, info + b"\1", "sha256")
dll = fs["version.dll"]
guid = re.search(rb"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", dll)[0].decode()
assert guid.encode("utf-16le") in fs["SOFTWARE"]        # same value as the live MachineGuid
salt = bytes(b ^ 0x5A for b in dll[0x8C40:0x8C50])      # .data+0x40, XOR 0x5A
k_journal = hkdf(guid.encode("utf-16le") + disk[0x48:0x4C], salt, b"jrnl")  # + 32-bit volume serial
print("K_journal ", k_journal.hex())

def journal(name, key):
    b, o, seq = fs[name], 16, 0
    while o < len(b):
        n, = un("<I", b, o)
        p = ChaCha20Poly1305(key).decrypt(b[:4] + struct.pack("<Q", seq), b[o + 4:o + 4 + n], None)
        yield *un("<QH", p), p[16:]
        o += 4 + n; seq += 1
real = list(journal("f_00a3c1", k_journal))
decoy = list(journal("f_00b2d4", dll[0x8C20:0x8C40]))   # hardcoded 32-byte key = bait
print("decoy journal f_00b2d4 ends with", decoy[-1][2])

# --- clock model: ticks exclude sleep, so add every sleep already passed ----------
rows = [l.split(",") for l in read("endpoint/triage/System_power_events.csv").decode().splitlines()[1:]]
boot = datetime.fromisoformat(next(r[0] for r in rows if r[2] == "12"))
sleeps = [[datetime.fromisoformat(x) for x in re.findall(r"(?:Sleep|Wake)Time=(\S+)", r[3])]
          for r in rows if "Troubleshooter" in r[1]]
def utc(tick):
    t = boot + timedelta(microseconds=tick / 10)
    for a, b in sleeps:
        if t >= a: t += b - a
    return t

# --- pcap -> C2 posts -------------------------------------------------------------
pc, o, flows, last = read("network/pcap/LT03_c2_2026-10-26_to_30.pcap"), 24, [], {}
while o < len(pc):
    s, us, cap = un("<3I", pc, o); p = pc[o + 16:o + 16 + cap]; o += 16 + cap
    if p[23] != 6: continue
    t = 14 + (p[14] & 15) * 4; sp, dp, seq = un(">HHI", p, t); up = dp == 80
    if up and p[t + 13] & 2: last[sp] = [s + us / 1e6, {}, {}]; flows.append(last[sp])
    body = p[t + (p[t + 12] >> 4) * 4:14 + un(">H", p, 16)[0]]
    if body: last[sp if up else dp][1 if up else 2][seq] = body
posts = []
for t, req, rsp in flows:
    req, rsp = (b"".join(x[k] for k in sorted(x)) for x in (req, rsp))
    if m := re.search(rb"X-Edge-Ref: (\w{32})", rsp):
        key = hkdf(k_journal, bytes.fromhex(m[1].decode()), b"sess")
        print("session   ", datetime.fromtimestamp(t, UTC), m[1].decode(), key.hex()); continue
    b = req.split(b"\r\n\r\n", 1)[1]
    p = ChaCha20Poly1305(key).decrypt(b[:12], b[12:], None)
    seq, tick, typ, n = un("<IQBI", p); posts.append((t, tick, typ, p[17:17 + n]))
skew = max(abs(t - utc(k).timestamp()) for t, k, _, _ in posts)
print(f"{len(posts)} posts decrypted; worst clock-model error vs sensor {skew:.6f}s")
assert skew < 0.001

# --- timeline ----------------------------------------------------------------------
names = {1: "INIT", 2: "TASK", 3: "DIRLIST", 4: "FILE_STAGED", 5: "CHUNK_SENT", 6: "WIPE"}
sent = [(k, un("<I", v)[0], v[6:].decode()) for k, t, v in real if t == 5]
prev = None
for k, t, v in real:
    if t in (1, 2, 6): print(f"{utc(k):%F %T.%f} {names[t]:11} {v.decode()}")
    if t == 4: print(f"{utc(k):%F %T.%f} {names[t]:11} {v.decode().split('|')[0]}")
for i, (k, n, ip) in enumerate(sent):
    if i in (0, len(sent) - 1) or ip != sent[i - 1][2] or ip != sent[i + 1][2]:
        print(f"{utc(k):%F %T.%f} CHUNK_SENT  #{n} from {ip}")

# --- rebuild the stolen zip ---------------------------------------------------------
num = {k: n for k, n, _ in sent}
have = {num[k]: v for _, k, t, v in posts if t == 2}
miss = [n for n in num.values() if n not in have]
print(f"chunks sent {len(sent)}, captured {len(have)}, missing #{miss[0]}-#{miss[-1]} ({len(miss)}, {len(miss) * 65536} bytes)")
blob = b"".join(have.get(i, bytes(65536)) for i in range(len(sent)))
z = blob.rfind(b"PK\5\6"); count, _, o = un("<HII", blob, z + 10)
print("archive   ", z + 22, "bytes,", count, "files")
staged = {a: h for a, _, h in (v.decode().split("|") for _, t, v in real if t == 4)}
for _ in range(count):
    size, nl, xl, cl = un("<I3H", blob, o + 24); lo, = un("<I", blob, o + 42)
    name = blob[o + 46:o + 46 + nl].decode(); o += 46 + nl + xl + cl
    st = lo + 30 + sum(un("<HH", blob, lo + 26)) if blob[lo:lo + 4] == b"PK\3\4" else lo + 30 + nl
    net = sha(blob[st:st + size]) == staged[name]; dsk = sha(fs[name]) == staged[name]
    print(f"  {name:27}{size:9}  from capture: {'YES' if net else 'no ':3}  original on disk: {'YES' if dsk else 'no'}  {staged[name]}")
