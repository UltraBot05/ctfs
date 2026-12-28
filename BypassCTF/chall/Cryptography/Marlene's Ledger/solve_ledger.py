import json, sys, os, hashlib, hmac, base64, zlib, struct, zlib as _z
from itertools import combinations

SCRATCH = os.path.dirname(os.path.abspath(__file__))
CHALL = sys.argv[1]
d = json.load(open(CHALL, 'rb'))
nb = d['notebook']
salt = bytes.fromhex(nb['salt'])
PAGES = {p['number']: p for p in nb['pages']}
NPAGES = len(nb['pages'])

ANSFILE = os.path.join(SCRATCH, 'chain_answers.json')
answers = json.load(open(ANSFILE)) if os.path.exists(ANSFILE) else []  # answers[i] = canonical answer string for note i+1

# ---- native token from calibration answers ----
calans = json.load(open(os.path.join(SCRATCH, 'answers.json')))
TOKEN = hashlib.sha256(json.dumps(calans, separators=(',', ':')).encode('ascii')).hexdigest()

def keystream(key, n, length):
    out = b''; c = 0
    while len(out) < length:
        out += hmac.new(key, struct.pack('>H', n) + struct.pack('>I', c), hashlib.sha256).digest(); c += 1
    return out[:length]

def decrypt(n, prev_bytes):
    pg = PAGES[n]
    key = hashlib.sha256(prev_bytes + salt).digest()
    body = base64.b64decode(pg['body'])
    ks = keystream(key, n, len(body))
    comp = bytes(a ^ b for a, b in zip(body, ks))
    try:
        pt = zlib.decompress(comp)
    except Exception:
        return None
    if hashlib.sha256(pt).hexdigest() != pg['sha256']:
        return None
    return pt

def prev_for(n):
    if n == 1:
        return TOKEN.encode('ascii')
    return answers[n - 2].encode('utf-8')

def get_note(n):
    pt = decrypt(n, prev_for(n))
    if pt is None:
        raise SystemExit(f'cannot decrypt note {n}; prior answer wrong')
    return json.loads(pt)

def try_answer(n, candidate):
    """candidate = canonical answer string for note n. Returns next note plaintext or None."""
    if n + 1 > NPAGES:
        # last note: candidate is the flag content itself? No—flag is plaintext of last page.
        return 'LAST'
    pt = decrypt(n + 1, candidate.encode('utf-8'))
    return pt

def commit(n, candidate):
    nxt = try_answer(n, candidate)
    if nxt is None:
        return False
    # store
    while len(answers) < n:
        answers.append(None)
    answers[n - 1] = candidate
    json.dump(answers, open(ANSFILE, 'w'))
    if nxt != 'LAST' and n + 1 < NPAGES:
        note = json.loads(nxt)
        json.dump(note, open(os.path.join(SCRATCH, f'note_{n+1}.json'), 'w'), indent=1)
    elif n + 1 == NPAGES:
        open(os.path.join(SCRATCH, 'FLAG.txt'), 'wb').write(nxt)
        print('>>> FLAG PAGE PLAINTEXT:', nxt.decode('utf-8', 'replace'))
    return True

# =================== mod linear algebra ===================
def mat_inv(M, p):
    n = len(M)
    A = [row[:] + [1 if i == j else 0 for j in range(n)] for i, row in enumerate(M)]
    for c in range(n):
        piv = next((i for i in range(c, n) if A[i][c] % p), None)
        if piv is None:
            return None
        A[c], A[piv] = A[piv], A[c]
        inv = pow(A[c][c], -1, p)
        A[c] = [(x * inv) % p for x in A[c]]
        for i in range(n):
            if i != c and A[i][c] % p:
                f = A[i][c]
                A[i] = [(A[i][k] - f * A[c][k]) % p for k in range(2 * n)]
    return [row[n:] for row in A]

def matvec(M, v, p):
    return [sum(M[i][j] * v[j] for j in range(len(v))) % p for i in range(len(M))]

# =================== NOTE 1 ===================
def solve_note1(note):
    ev = {e['name']: e['json'] for e in note['evidence']}
    cal = ev['calibration.json']; cap = ev['capture.json']
    p = cal['modulus']
    # 1. permutation via majority vote
    from collections import Counter
    cnt = Counter()
    for lab in cal['channel_labels']:
        can = lab['canonical']; exp = lab['exported']
        try:
            perm = tuple(can.index(exp[i]) for i in range(6))
            if sorted(perm) == list(range(6)):
                cnt[perm] += 1
        except ValueError:
            pass
    perm = cnt.most_common(1)[0][0]
    assert cnt.most_common(1)[0][1] == 12 - cal['label_faults'], (cnt,)
    def unperm(E):  # C[perm[i]] = E[i]
        C = [0]*6
        for i in range(6): C[perm[i]] = E[i]
        return C
    # 2. affine map via RANSAC
    samples = cal['samples']
    S = [(s['id'], s['stimulus'], unperm(s['exported'])) for s in samples]
    import random
    random.seed(0)
    n = len(S)
    best = None
    for _ in range(20000):
        pick = random.sample(range(n), 7)
        Smat = [S[i][1] + [1] for i in pick]   # 7x7
        Minv = mat_inv(Smat, p)
        if Minv is None:
            continue
        Ymat = [S[i][2] for i in pick]          # 7x6
        # Aaug (7x6) = Minv (7x7) * Ymat (7x6)
        Aaug = [[sum(Minv[r][k]*Ymat[k][c] for k in range(7)) % p for c in range(6)] for r in range(7)]
        A = Aaug[:6]            # rows indexed by input coord -> but careful orientation
        b = Aaug[6]
        # y[c] = sum_j x[j]*A[j][c] + b[c]
        inliers = []
        for i in range(n):
            x = S[i][1]; y = S[i][2]
            pred = [(sum(x[j]*A[j][c] for j in range(6)) + b[c]) % p for c in range(6)]
            if pred == y:
                inliers.append(i)
        if len(inliers) == n - cal['sample_faults']:
            best = (A, b, inliers); break
    assert best, 'RANSAC failed'
    A, b, inliers = best
    corrupt_ids = sorted(S[i][0] for i in range(n) if i not in inliers)
    assert len(corrupt_ids) == cal['sample_faults']
    # 3. decrypt capture
    # y[c] = sum_j xin[j]*A[j][c] + b[c]  => in matrix form y = Amat * xin + b where Amat[c][j]=A[j][c]
    Amat = [[A[j][c] for j in range(6)] for c in range(6)]
    Ainv = mat_inv(Amat, p)
    alpha = cap['alphabet']
    f = cap['initial_feedback'][:]
    out = []
    for blk in cap['blocks']:
        y = unperm(blk)
        ymb = [(y[c] - b[c]) % p for c in range(6)]
        xin = matvec(Ainv, ymb, p)
        pt = [(xin[k] - f[k]) % p for k in range(6)]
        out.extend(pt)
        f = y  # previous canonical output
    text = ''.join(alpha[i] for i in out)
    assert (_z.crc32(text.encode('ascii')) & 0xffffffff) == cap['crc32'], 'crc mismatch'
    return text + '|' + ','.join(corrupt_ids)

# =================== NOTE 2 ===================
def solve_note2(note):
    import random
    j = note['evidence'][0]['json']
    p = j['modulus']; order = j['order']
    traces = j['traces']
    # equation at first post-seed position uses only exact seeds on RHS (newest-first)
    rows = []  # (coeff_row, target, trace_idx)
    for ti, t in enumerate(traces):
        seeds = t[:order]
        y = t[order]  # first post-seed recorded value
        rows.append(([seeds[order-1-k] for k in range(order)], y % p, ti))
    n = len(rows)
    random.seed(1)
    best = None
    for _ in range(50000):
        pick = random.sample(range(n), order)
        M = [rows[i][0] for i in pick]
        Minv = mat_inv(M, p)
        if Minv is None:
            continue
        yv = [rows[i][1] for i in pick]
        c = matvec(Minv, yv, p)
        inl = sum(1 for i in range(n) if sum(rows[i][0][k]*c[k] for k in range(order)) % p == rows[i][1])
        if best is None or inl > best[1]:
            best = (c, inl)
        if inl >= n - 12:
            break
    assert best and best[1] >= n - 15, ('note2 RANSAC', best[1] if best else None)
    c = best[0]
    # sanity: each trace should have exactly one altered post-seed value
    for t in traces:
        seq = t[:order][:]
        bad = 0
        for pos in range(order, len(t)):
            pred = sum(c[k]*seq[-1-k] for k in range(order)) % p
            if pred != t[pos]:
                bad += 1
            seq.append(t[pos] if False else pred)  # evolve with TRUE value (=pred)
        assert bad == 1, f'trace bad count {bad}'
    # forecast from terminal seed
    seq = j['terminal_seed'][:]  # oldest first, 11 values
    fc = []
    for _ in range(j['forecast_count']):
        nxt = sum(c[k]*seq[-1-k] for k in range(order)) % p
        fc.append(nxt); seq.append(nxt)
    return ','.join(map(str, c)) + '|' + ','.join(map(str, fc))

# =================== GF(2) helpers ===================
def parity(x):
    return bin(x).count('1') & 1

def gf2_solve_square(rows, rhs, nvars):
    """rows: list of int coeff-masks (bit b = coeff of var b), rhs list 0/1. Solve. None if singular/inconsistent."""
    aug = [(rows[i] | ((rhs[i] & 1) << nvars)) for i in range(len(rows))]
    m = len(aug)
    r = 0
    pivcol = []
    for col in range(nvars):
        piv = next((i for i in range(r, m) if (aug[i] >> col) & 1), None)
        if piv is None:
            continue
        aug[r], aug[piv] = aug[piv], aug[r]
        for i in range(m):
            if i != r and (aug[i] >> col) & 1:
                aug[i] ^= aug[r]
        pivcol.append(col); r += 1
    for i in range(r, m):
        if aug[i] & ((1 << nvars) - 1) == 0 and (aug[i] >> nvars) & 1:
            return None
    if r < nvars:
        return None  # underdetermined; need unique
    x = 0
    for idx, col in enumerate(pivcol):
        if (aug[idx] >> nvars) & 1:
            x |= (1 << col)
    return x

def gf2_inv(A, n):
    """A list of n row-ints (bit b = entry col b). Return inverse rows list or None."""
    aug = [A[i] | (1 << (n + i)) for i in range(n)]
    for col in range(n):
        pr = None
        for i in range(col, n):
            if (aug[i] >> col) & 1:
                pr = i; break
        if pr is None:
            return None
        aug[col], aug[pr] = aug[pr], aug[col]
        for i in range(n):
            if i != col and (aug[i] >> col) & 1:
                aug[i] ^= aug[col]
    return [aug[i] >> n for i in range(n)]

# =================== NOTE 3 ===================
def solve_note3(note):
    import random
    j = note['evidence'][0]['json']
    w = j['width']; traces = j['traces']; cap = j['capture']; maxf = j['max_faults_per_output_bit']
    random.seed(3)
    nvars = w + 1  # 20 input bits + const
    masks = [0]*w   # mask_j over input bits
    consts = 0      # bit j = const_j
    ninp = len(traces)
    for bit in range(w):
        # rows: coeff mask = input | (const bit at position w); rhs = output bit `bit`
        eqs = [(inp | (1 << w), (out >> bit) & 1) for inp, out in traces]
        sol = None
        for _ in range(4000):
            pick = random.sample(range(ninp), nvars)
            x = gf2_solve_square([eqs[i][0] for i in pick], [eqs[i][1] for i in pick], nvars)
            if x is None:
                continue
            inl = sum(1 for a, r in eqs if parity(a & x) == r)
            if inl >= ninp - maxf:
                sol = x; break
        assert sol is not None, f'note3 bit {bit} failed'
        masks[bit] = sol & ((1 << w) - 1)
        if (sol >> w) & 1:
            consts |= (1 << bit)
    # invert: out_j = parity(mask_j & input) xor const_j  => A input = (out xor const)
    Ainv = gf2_inv(masks, w)
    assert Ainv is not None, 'affine not invertible'
    res = []
    for out in cap:
        t = out ^ consts
        x = 0
        for b in range(w):
            if parity(Ainv[b] & t):
                x |= (1 << b)
        res.append('%05x' % x)
    return ','.join(res)

# =================== number theory / poly helpers ===================
def is_prime(m):
    if m < 2: return False
    for q in (2,3,5,7,11,13,17,19,23,29,31,37):
        if m % q == 0:
            return m == q
    d = m-1; r=0
    while d % 2 == 0: d//=2; r+=1
    for a in (2,3,5,7,11,13,17,19,23,29,31,37):
        x = pow(a,d,m)
        if x in (1,m-1): continue
        for _ in range(r-1):
            x = x*x % m
            if x == m-1: break
        else:
            return False
    return True

def modsqrt(a, p):
    a %= p
    if a == 0: return 0
    if pow(a,(p-1)//2,p) != 1: return None
    if p % 4 == 3:
        return pow(a,(p+1)//4,p)
    # Tonelli-Shanks
    q = p-1; s=0
    while q % 2 == 0: q//=2; s+=1
    z = 2
    while pow(z,(p-1)//2,p) != p-1: z+=1
    m=s; c=pow(z,q,p); t=pow(a,q,p); r=pow(a,(q+1)//2,p)
    while t != 1:
        i=0; tt=t
        while tt != 1:
            tt=tt*tt%p; i+=1
        b=pow(c, 1<<(m-i-1), p)
        m=i; c=b*b%p; t=t*c%p; r=r*b%p
    return r

def poly_eval(coef, x, p):
    r = 0
    for c in reversed(coef):
        r = (r*x + c) % p
    return r

def poly_mul(a, b, p):
    res = [0]*(len(a)+len(b)-1)
    for i,ai in enumerate(a):
        if ai:
            for jx,bj in enumerate(b):
                res[i+jx] = (res[i+jx] + ai*bj) % p
    return res

def poly_sqrt(D, deg, p):
    """D degree 2*deg, perfect square R^2. Return R (deg..0) list length deg+1 or None."""
    nd = 2*deg
    assert len(D) == nd+1
    r = [0]*(deg+1)
    lead = modsqrt(D[nd], p)
    if lead is None: return None
    r[deg] = lead
    inv2l = pow(2*lead % p, -1, p)
    for m in range(1, deg+1):
        # coefficient of x^(nd-m): 2*r[deg]*r[deg-m] + sum_{i=1}^{m-1} r[deg-i]*r[deg-(m-i)]
        s = 0
        for i in range(1, m):
            s = (s + r[deg-i]*r[deg-(m-i)]) % p
        r[deg-m] = ((D[nd-m] - s) * inv2l) % p
    return r

def robust_poly_fit(points, deg, nfaults, p, iters=8000, seed=7):
    import random
    rnd = random.Random(seed)
    n = len(points)
    need = deg+1
    best = None
    for _ in range(iters):
        pick = rnd.sample(range(n), need)
        xs = [points[i][0] for i in pick]
        if len(set(xs)) != need:
            continue
        V = [[pow(points[i][0], k, p) for k in range(need)] for i in pick]
        Vi = mat_inv(V, p)
        if Vi is None:
            continue
        yv = [points[i][1] for i in pick]
        coef = matvec(Vi, yv, p)
        inl = [i for i in range(n) if poly_eval(coef, points[i][0], p) == points[i][1] % p]
        if len(inl) >= n - nfaults:
            return coef, inl
        if best is None or len(inl) > len(best[1]):
            best = (coef, inl)
    raise AssertionError(('poly fit failed', len(best[1]) if best else None, n, nfaults))

# =================== NOTE 4 ===================
def solve_note4(note):
    ev = {e['name']: e['json'] for e in note['evidence']}
    bench = ev['bench.json']; mir = ev['mirrors.json']
    lo, hi = bench['prime_interval']
    # 1. prime
    tests = bench['register_tests']; rf = bench['register_faults']
    P = None
    for m in range(lo, hi+1):
        if not is_prime(m): continue
        good = sum(1 for a,b,c,res in tests if (a*b+c) % m == res % m)
        if good == len(tests) - rf:
            P = m; break
    assert P, 'prime not found'
    # 2. affine tag=gain*x+bias, robust over 15 pairs with tag_faults bad
    tc = bench['tag_calibration']; tf = bench['tag_faults']
    from collections import Counter
    votes = Counter()
    nt = len(tc)
    for i in range(nt):
        for jx in range(i+1, nt):
            x1,t1 = tc[i]; x2,t2 = tc[jx]
            if (x1-x2) % P == 0: continue
            gain = ((t1-t2) * pow((x1-x2) % P, -1, P)) % P
            bias = (t1 - gain*x1) % P
            votes[(gain,bias)] += 1
    (gain, bias), _ = votes.most_common(1)[0]
    ginv = pow(gain, -1, P)
    # 3. mirrors
    rows = mir['rows']; deg = mir['degree']; cp = mir['corrupted_pairs']
    pts_sum = []; pts_prod = []; xs = []
    for row in rows:
        x = ((row['tag'] - bias) * ginv) % P
        xs.append(x)
        v1, v2 = row['pair']
        pts_sum.append((x, (v1+v2) % P))
        pts_prod.append((x, (v1*v2) % P))
    S, inl_s = robust_poly_fit(pts_sum, deg, cp, P)
    bad_idx = sorted(set(range(len(rows))) - set(inl_s))
    assert len(bad_idx) == cp, ('bad count', len(bad_idx))
    # fit product (deg 2*deg) on clean rows
    clean = [i for i in range(len(rows)) if i not in bad_idx]
    pts_prod_clean = [pts_prod[i] for i in clean]
    Q, inl_q = robust_poly_fit(pts_prod_clean, 2*deg, 0, P)
    # D = S^2 - 4Q
    S2 = poly_mul(S, S, P)
    D = [0]*(2*deg+1)
    for i in range(len(S2)): D[i] = (D[i] + S2[i]) % P
    for i in range(len(Q)): D[i] = (D[i] - 4*Q[i]) % P
    R = poly_sqrt(D, deg, P)
    assert R is not None, 'poly sqrt failed'
    inv2 = pow(2, -1, P)
    f = [ (S[k] + R[k]) * inv2 % P for k in range(deg+1) ]
    g = [ (S[k] - R[k]) * inv2 % P for k in range(deg+1) ]
    # verify f,g reproduce pairs on clean rows
    for i in clean:
        x = xs[i]; v1,v2 = rows[i]['pair']
        fv = poly_eval(f, x, P); gv = poly_eval(g, x, P)
        assert {fv, gv} == {v1 % P, v2 % P}, ('mismatch', i)
    small, large = sorted([f, g])  # lexicographic constant-first
    bad_x = sorted(xs[i] for i in bad_idx)
    parts = [f'{P},{gain},{bias}',
             ','.join(map(str, small)),
             ','.join(map(str, large)),
             ','.join(map(str, bad_x))]
    return '|'.join(parts)

# =================== NOTE 5 ===================
def solve_note5(note):
    from collections import Counter
    j = note['evidence'][0]['json']
    p = j['modulus']; nodes = j['nodes']; readings = j['readings']
    anchor, aval = j['anchor']; faults = j['faults']
    idx = {nm: i for i, nm in enumerate(nodes)}
    N = len(nodes)
    # delta[u][v] = x[v]-x[u]
    adj = [dict() for _ in range(N)]
    for r in readings:
        a = idx[r['a']]; b = idx[r['b']]; dv = r['delta'] % p
        adj[a][b] = dv
        adj[b][a] = (-dv) % p
    A = idx[anchor]
    x = [None]*N
    x[A] = aval % p
    # init: 2-hop vote from anchor
    for v in range(N):
        if v == A: continue
        votes = Counter()
        if v in adj[A]:
            votes[(aval + adj[A][v]) % p] += 1
        for w in adj[A]:
            if w != v and v in adj[w]:
                votes[(aval + adj[A][w] + adj[w][v]) % p] += 1
        x[v] = votes.most_common(1)[0][0]
    bad = [r['id'] for r in readings
           if (x[idx[r['b']]] - x[idx[r['a']]]) % p != r['delta'] % p]
    assert len(bad) == faults, ('fault count', len(bad))
    phases = ','.join(str(x[i]) for i in range(N))
    return phases + '|' + ','.join(sorted(bad))

# =================== NOTE 6 ===================
def solve_note6(note):
    from collections import Counter
    ev = {e['name']: e['json'] for e in note['evidence']}
    cal = ev['channel-calibration.json']; cap = ev['captures.json']
    fpc = cal['faults_per_channel']
    calib = {}
    for ch in cal['channels']:
        p = ch['modulus']; tv = ch['test_vectors']
        votes = Counter()
        m = len(tv)
        for i in range(m):
            for jx in range(i+1, m):
                x1,y1 = tv[i]; x2,y2 = tv[jx]
                if (x1-x2) % p == 0: continue
                g = ((y1-y2) * pow((x1-x2) % p, -1, p)) % p
                b = (y1 - g*x1) % p
                votes[(g,b)] += 1
        (g,b), cntv = votes.most_common(1)[0]
        calib[ch['channel']] = (p, g, b)
    # residues from capture
    chans = []  # (name, p, residue)
    for rec in cap['records']:
        nm = rec['channel']; p,g,b = calib[nm]
        r = ((rec['captured'] - b) * pow(g, -1, p)) % p
        chans.append((nm, p, r))
    import hashlib as _h
    bit = cap['bit_limit']; limit = 1 << bit
    target = cap['sha256']; nf = cap['faults']
    n = len(chans)
    def crt(idxs):
        M = 1; X = 0
        for i in idxs:
            _, p, r = chans[i]
            # combine X mod M with r mod p
            g = pow(M % p, -1, p)
            t = ((r - X) * g) % p
            X = X + M * t
            M *= p
        return X, M
    answer = None
    for F in combinations(range(n), nf):
        good = [i for i in range(n) if i not in F]
        X, M = crt(good)
        if X < limit and _h.sha256(X.to_bytes(bit//8 + (1 if bit%8 else 0), 'big')).hexdigest() == target:
            answer = (X, sorted(chans[i][0] for i in F)); break
    assert answer, 'note6 CRT search failed'
    X, bad = answer
    return f'{X}|' + ','.join(bad)

# =================== NOTE 7 ===================
def solve_note7(note, leaf_literal_zero=False):
    j = note['evidence'][0]['json']
    syms = j['symbols']; terms = j['terminals']; leaf = j['leaf_costs']
    rules = j['rules']; root = j['root']
    by_parent = {}
    for parent, L, R, c in rules:
        by_parent.setdefault(parent, []).append((L, R, c))
    n = len(terms)
    INF = float('inf')
    # best[(i,j)][X] = (cost, serialization)
    best = {}
    for i in range(n):
        t = terms[i]
        cell = {}
        for X in syms:
            arg = '0' if leaf_literal_zero else str(t)
            cell[X] = (leaf[X][t], f'{X}({arg})')
        best[(i, i+1)] = cell
    for length in range(2, n+1):
        for i in range(0, n-length+1):
            jj = i+length
            cell = {}
            for X in syms:
                bc = INF; bs = None
                for (L, R, c) in by_parent.get(X, []):
                    for k in range(i+1, jj):
                        lc = best[(i, k)].get(L); rc = best[(k, jj)].get(R)
                        if lc is None or rc is None:
                            continue
                        tot = c + lc[0] + rc[0]
                        if tot > bc:
                            continue
                        ser = f'{X}({lc[1]},{rc[1]})'
                        if tot < bc or ser < bs:
                            bc = tot; bs = ser
                if bs is not None:
                    cell[X] = (bc, bs)
            best[(i, jj)] = cell
    res = best[(0, n)].get(root)
    assert res is not None, 'no parse'
    return f'{res[0]}|{res[1]}'

# =================== NOTE 8 ===================
def gf2_particular(rows, F):
    """rows: ints, bits 0..F-1 = features, bit F = rhs. Return solution int (free vars=0) or None."""
    aug = rows[:]
    m = len(aug); r = 0; pivcol = []
    for col in range(F):
        piv = next((i for i in range(r, m) if (aug[i] >> col) & 1), None)
        if piv is None:
            continue
        aug[r], aug[piv] = aug[piv], aug[r]
        for i in range(m):
            if i != r and (aug[i] >> col) & 1:
                aug[i] ^= aug[r]
        pivcol.append(col); r += 1
    for i in range(r, m):
        if (aug[i] & ((1 << F) - 1)) == 0 and (aug[i] >> F) & 1:
            return None
    x = 0
    for idx, col in enumerate(pivcol):
        if (aug[idx] >> F) & 1:
            x |= (1 << col)
    return x

def solve_note8(note):
    import hashlib as _h
    j = note['evidence'][0]['json']
    w = j['width']; probes = j['probes']; targets = j['target']
    # learn ANF of g_i(lower bits) where x_i = y_i XOR g_i
    anf = [[] for _ in range(w)]  # anf[i] = list of monomials (tuples of var indices)
    for i in range(w):
        monos = [()] + [(a,) for a in range(i)] + [(a, b) for a in range(i) for b in range(a+1, i)]
        F = len(monos)
        rows = []
        for inp, out in probes:
            xb = [(inp >> t) & 1 for t in range(w)]
            z = ((out >> i) & 1) ^ xb[i]
            row = 0
            for idx, mm in enumerate(monos):
                v = 1
                for var in mm:
                    v &= xb[var]
                if v:
                    row |= (1 << idx)
            row |= (z << F)
            rows.append(row)
        sol = gf2_particular(rows, F)
        assert sol is not None, f'note8 bit {i} unsolvable'
        anf[i] = [monos[idx] for idx in range(F) if (sol >> idx) & 1]
        # verify against all probes
        for inp, out in probes:
            xb = [(inp >> t) & 1 for t in range(w)]
            g = 0
            for mm in anf[i]:
                v = 1
                for var in mm: v &= xb[var]
                g ^= v
            assert (out >> i) & 1 == (xb[i] ^ g)
    def invert(y):
        x = [0]*w
        for i in range(w):
            g = 0
            for mm in anf[i]:
                v = 1
                for var in mm: v &= x[var]
                g ^= v
            x[i] = ((y >> i) & 1) ^ g
        return sum(x[t] << t for t in range(w))
    ints = [invert(y) for y in targets]
    raw = b''.join(v.to_bytes(3, 'little') for v in ints)
    for cand in (raw, raw.rstrip(b'\x00')):
        if _h.sha256(cand).hexdigest() == j['answer_sha256']:
            return cand.decode('ascii')
    raise AssertionError('note8 sha mismatch')

# =================== NOTE 9 ===================
def solve_note9(note):
    import hashlib as _h
    j = note['evidence'][0]['json']
    w = j['weights']; W = j['sum']; C = j['check']; k = 15
    N = len(w)
    cube = [(i+1)**3 for i in range(N)]
    half = N // 2  # 17
    A = list(range(half)); B = list(range(half, N))
    def enum(idxs):
        res = []
        m = len(idxs)
        for mask in range(1 << m):
            cnt = 0; ws = 0; cs = 0; bits = 0
            for b in range(m):
                if (mask >> b) & 1:
                    i = idxs[b]; cnt += 1; ws += w[i]; cs += cube[i]; bits |= (1 << i)
            res.append((cnt, cs, ws, bits))
        return res
    Bmap = {}
    for cnt, cs, ws, bits in enum(B):
        Bmap.setdefault((cnt, cs, ws), bits)
    sol = None
    for cnt, cs, ws, bits in enum(A):
        key = (k - cnt, C - cs, W - ws)
        if key[0] < 0: continue
        bb = Bmap.get(key)
        if bb is not None:
            sol = bits | bb; break
    assert sol is not None, 'note9 not found'
    idxs = [i for i in range(N) if (sol >> i) & 1]
    assert len(idxs) == k
    ans = ','.join(map(str, idxs))
    assert _h.sha256(ans.encode()).hexdigest() == j['answer_sha256'], 'note9 sha'
    return ans

# =================== NOTE 10 ===================
def solve_note10(note):
    import hashlib as _h
    from collections import Counter
    j = note['evidence'][0]['json']
    MOD = 251
    probes = j['probes']; target = j['target']; sha = j['answer_sha256']
    D = []  # per probe: (m, c, d)
    for m, c in probes:
        d = [(c[i]-m[i]) % MOD for i in range(len(c))]
        D.append((m, c, d))
    cands = []
    for period in range(5, 11):
        for a in range(MOD):
            classes = [Counter() for _ in range(period)]
            for m, c, d in D:
                for i in range(1, len(c)):
                    kv = (d[i] - a*c[i-1]) % MOD
                    classes[i % period][kv] += 1
            if any(len(cl) == 0 for cl in classes):
                continue
            k = [cl.most_common(1)[0][0] for cl in classes]
            outliers = sum(cl.total() - cl.most_common(1)[0][1] for cl in classes)
            cands.append((outliers, period, a, k))
    cands.sort(key=lambda t: t[0])
    for outliers, period, a, k in cands:
        if outliers > 3:
            break
        # IV from i=0 equations: d0 = k0 + a*IV
        if a == 0:
            iv = 0
        else:
            ainv = pow(a, -1, MOD)
            ivc = Counter()
            for m, c, d in D:
                ivc[((d[0]-k[0]) * ainv) % MOD] += 1
            iv = ivc.most_common(1)[0][0]
        # decrypt target
        msg = []
        prev = iv
        for i in range(len(target)):
            mi = (target[i] - k[i % period] - a*prev) % MOD
            msg.append(mi); prev = target[i]
        raw = bytes(msg)
        for cand in (raw, raw.rstrip(b'\x00')):
            try:
                s = cand.decode('ascii')
            except Exception:
                continue
            if _h.sha256(cand).hexdigest() == sha:
                return s
    raise AssertionError('note10 failed')

# =================== NOTE 11 ===================
def solve_note11(note):
    import hashlib as _h
    j = note['evidence'][0]['json']
    probes = j['probes']; target = j['target']; sha = j['answer_sha256']
    for hi_is_L in (True, False):
        def split(x):
            return (x >> 4, x & 15) if hi_is_L else (x & 15, x >> 4)
        def join(L, R):
            return (L << 4) | R if hi_is_L else (R << 4) | L
        F = {}; G = {}; ok = True
        for inp, out in probes:
            L, R = split(inp); L2, R2 = split(out)
            fr = L ^ L2; gl = R ^ R2
            if F.get(R, fr) != fr or G.get(L2, gl) != gl:
                ok = False; break
            F[R] = fr; G[L2] = gl
        if not ok:
            continue
        try:
            msg = []
            for x in target:
                L2, R2 = split(x)
                R = R2 ^ G[L2]
                L = L2 ^ F[R]
                msg.append(join(L, R))
            raw = bytes(msg)
        except KeyError:
            continue
        for cand in (raw, raw.rstrip(b'\x00')):
            try:
                s = cand.decode('ascii')
            except Exception:
                continue
            if _h.sha256(cand).hexdigest() == sha:
                return s
    raise AssertionError('note11 failed')

# =================== NOTE 12 ===================
def solve_note12(note):
    import hashlib as _h, random
    j = note['evidence'][0]['json']
    tables = j['tables']; sha = j['answer_sha256']
    nvar = 5
    per_prime = []  # (p, [x0..x4])
    for tbl in tables:
        p = tbl['p']; rows = tbl['rows']
        rnd = random.Random(12)
        n = len(rows)
        sol = None
        faults = 3
        for _ in range(20000):
            pick = rnd.sample(range(n), nvar)
            A = [rows[i][:nvar] for i in pick]
            Ai = mat_inv(A, p)
            if Ai is None:
                continue
            bvec = [rows[i][nvar] for i in pick]
            x = matvec(Ai, bvec, p)
            inl = sum(1 for r in rows if sum(r[c]*x[c] for c in range(nvar)) % p == r[nvar] % p)
            if inl >= n - faults:
                sol = x; break
        assert sol is not None, f'note12 table p={p} failed'
        per_prime.append((p, sol))
    # CRT per component
    res = []
    for c in range(nvar):
        X = 0; M = 1
        for p, x in per_prime:
            g = pow(M % p, -1, p)
            t = ((x[c] - X) * g) % p
            X += M * t; M *= p
        res.append(X)
    ans = ','.join(map(str, res))
    assert _h.sha256(ans.encode()).hexdigest() == sha, 'note12 sha'
    return ans

# =================== NOTE 13 ===================
def solve_note13(note):
    import hashlib as _h
    j = note['evidence'][0]['json']
    p = j['p']; probes = j['probes']; target = j['target']; sha = j['answer_sha256']
    # build linear eqs: a*x[i] + b + 3^i*S0 = y[i]-sp_i   (unknown a,b,S0)
    def eqs_from(probe):
        xs, ys = probe
        rows = []
        sp = 0
        for i in range(len(xs)):
            rows.append(([xs[i] % p, 1, pow(3, i, p)], (ys[i] - sp) % p))
            sp = (3*sp + 5*xs[i] + ys[i]) % p
        return rows
    rows = eqs_from(probes[0])
    A = [r[0] for r in rows[:3]]; bvec = [r[1] for r in rows[:3]]
    Ai = mat_inv(A, p)
    assert Ai is not None
    a, b, S0 = matvec(Ai, bvec, p)
    # verify
    for pr in probes:
        for coef, rhs in eqs_from(pr):
            assert (coef[0]*a + coef[1]*b + coef[2]*S0) % p == rhs
    ainv = pow(a, -1, p)
    S = S0; msg = []
    for y in target:
        x = ((y - b - S) * ainv) % p
        msg.append(x)
        S = (3*S + 5*x + y) % p
    raw = bytes(msg)
    for cand in (raw, raw.rstrip(b'\x00')):
        if _h.sha256(cand).hexdigest() == sha:
            return cand.decode('ascii')
    raise AssertionError('note13 sha')

# =================== NOTE 14 ===================
def solve_note14(note):
    import hashlib as _h
    j = note['evidence'][0]['json']
    p = j['p']; obs = j['observations']; sha = j['answer_sha256']
    deg = 9
    pts = [(x % p, (y - pow(x, deg, p)) % p) for x, y in obs]
    coef, inl = robust_poly_fit(pts, deg-1, 5, p)
    fcoef = coef + [1]
    roots = sorted(r for r in range(p) if poly_eval(fcoef, r, p) == 0)
    assert len(roots) == deg, ('roots', roots)
    ans = ','.join(map(str, roots))
    assert _h.sha256(ans.encode()).hexdigest() == sha, 'note14 sha'
    return ans

# =================== NOTE 15 ===================
def gf_mul(a, b, poly=0x11b):
    r = 0
    while b:
        if b & 1: r ^= a
        b >>= 1
        a <<= 1
        if a & 0x100: a ^= poly
    return r

def gf_inv(a):
    for x in range(1, 256):
        if gf_mul(a, x) == 1:
            return x
    return None

def gf256_mat_inv(M):
    n = len(M)
    A = [row[:] + [1 if i == jj else 0 for jj in range(n)] for i, row in enumerate(M)]
    for c in range(n):
        piv = next((i for i in range(c, n) if A[i][c]), None)
        if piv is None:
            return None
        A[c], A[piv] = A[piv], A[c]
        inv = gf_inv(A[c][c])
        A[c] = [gf_mul(x, inv) for x in A[c]]
        for i in range(n):
            if i != c and A[i][c]:
                f = A[i][c]
                A[i] = [A[i][k] ^ gf_mul(f, A[c][k]) for k in range(2*n)]
    return [row[n:] for row in A]

def gf256_matvec(M, v):
    out = []
    for row in M:
        s = 0
        for a, b in zip(row, v):
            s ^= gf_mul(a, b)
        out.append(s)
    return out

def solve_note15(note):
    import hashlib as _h, random
    j = note['evidence'][0]['json']
    probes = j['probes']; target = j['target']; sha = j['answer_sha256']
    dim = len(probes[0][0])  # 7
    nvar = dim + 1
    rnd = random.Random(15)
    np_ = len(probes)
    Mrows = []; crow = []
    for coord in range(dim):
        rows = [(x + [1], y[coord]) for x, y in probes]
        sol = None
        for _ in range(8000):
            pick = rnd.sample(range(np_), nvar)
            A = [rows[i][0] for i in pick]
            Ai = gf256_mat_inv(A)
            if Ai is None:
                continue
            bvec = [rows[i][1] for i in pick]
            coef = gf256_matvec(Ai, bvec)
            inl = sum(1 for cr, rv in rows if gf256_matvec([cr], coef)[0] == rv)
            if inl >= np_ - 11:
                sol = coef; break
        assert sol is not None, f'note15 coord {coord} failed'
        Mrows.append(sol[:dim]); crow.append(sol[dim])
    Minv = gf256_mat_inv(Mrows)
    assert Minv is not None
    msg = bytearray()
    for row in target:
        diff = [row[k] ^ crow[k] for k in range(dim)]
        x = gf256_matvec(Minv, diff)
        msg.extend(x)
    raw = bytes(msg)
    for cand in (raw.rstrip(b'\x00'), raw):
        if _h.sha256(cand).hexdigest() == sha:
            return cand.decode('ascii')
    raise AssertionError('note15 sha')

def _unused_note15(note):
    pairs = []
    npairs = len(pairs); maxf = 11
    import random
    rnd = random.Random(15)
    W = 8; nvars = W + 1
    masks = [0]*W; consts = 0
    for bit in range(W):
        eqs = [(x | (1 << W), (y >> bit) & 1) for x, y in pairs]
        sol = None
        for _ in range(8000):
            pick = rnd.sample(range(npairs), nvars)
            xs = gf2_solve_square([eqs[i][0] for i in pick], [eqs[i][1] for i in pick], nvars)
            if xs is None:
                continue
            if sum(1 for a, r in eqs if parity(a & xs) == r) >= npairs - maxf:
                sol = xs; break
        assert sol is not None, f'note15 bit {bit} failed'
        masks[bit] = sol & ((1 << W) - 1)
        if (sol >> W) & 1:
            consts |= (1 << bit)
    Ainv = gf2_inv(masks, W)
    assert Ainv is not None
    msg = bytearray()
    for row in target:
        for y in row:
            t = y ^ consts
            x = 0
            for b in range(W):
                if parity(Ainv[b] & t):
                    x |= (1 << b)
            msg.append(x)
    raw = bytes(msg)
    for cand in (raw.rstrip(b'\x00'), raw):
        if _h.sha256(cand).hexdigest() == sha:
            return cand.decode('ascii')
    raise AssertionError('note15 sha')

# =================== NOTE 16 ===================
def solve_note16(note):
    import hashlib as _h, random
    j = note['evidence'][0]['json']
    p = j['p']; streams = j['probes']; terminal = j['terminal']; sha = j['answer_sha256']
    order = 9
    eqs = []  # (row[9], target)
    for s in streams:
        for i in range(order, len(s)):
            eqs.append(([s[i-1-k] for k in range(order)], s[i]))
    rnd = random.Random(16)
    ne = len(eqs)
    best = None
    for _ in range(40000):
        pick = rnd.sample(range(ne), order)
        A = [eqs[i][0] for i in pick]
        Ai = mat_inv(A, p)
        if Ai is None:
            continue
        c = matvec(Ai, [eqs[i][1] for i in pick], p)
        inl = sum(1 for row, t in eqs if sum(row[k]*c[k] for k in range(order)) % p == t % p)
        if best is None or inl > best[1]:
            best = (c, inl)
        if inl >= ne - 4*25 - 5:
            break
    c = best[0]
    assert c[order-1] % p != 0, 'oldest coef zero'
    inv_old = pow(c[order-1], -1, p)
    # back-compute length-120 stream from terminal (last 24)
    L = 120
    A = [None]*L
    for idx in range(24):
        A[L-24+idx] = terminal[idx] % p
    for jpos in range(L-24-1, -1, -1):
        i = jpos + order
        s = sum(c[k-1]*A[i-k] for k in range(1, order)) % p  # c1..c8 * v[i-1..i-8]
        A[jpos] = ((A[i] - s) * inv_old) % p
    ans = ','.join(str(A[k]) for k in range(order))
    assert _h.sha256(ans.encode()).hexdigest() == sha, 'note16 sha'
    return ans

# =================== NOTE 17 ===================
def solve_note17(note):
    ev = {e['name']: e['json'] for e in note['evidence']}
    lex = ev['compound-lexicon.json']; ins = ev['long-inscription.json']
    examples = lex['examples']; symbols = lex['symbols']
    lo = lex['minimum_lexeme_length']; hi = lex['maximum_lexeme_length']
    exs = []  # (a,b,c, encoded)
    for e in examples:
        g = e['gloss']; enc = e['encoded']
        exs.append((g[0], g[1], g[2], enc))
    def propagate(dom):
        changed = True
        while changed:
            changed = False
            for a, b, c, enc in exs:
                n = len(enc)
                fa = set(); fb = set(); fc = set()
                for la in dom[a]:
                    for lb in dom[b]:
                        if b == a and lb != la: continue
                        lc = n - la - lb
                        if lc < lo or lc > hi or lc not in dom[c]: continue
                        if c == a and lc != la: continue
                        if c == b and lc != lb: continue
                        fa.add(la); fb.add(lb); fc.add(lc)
                for v, f in ((a, fa), (b, fb), (c, fc)):
                    nd = dom[v] & f
                    if nd != dom[v]:
                        if not nd: return False
                        dom[v] = nd; changed = True
        return True
    def derive(dom):
        lens = {s: next(iter(dom[s])) for s in dom}
        lexeme = {}
        for a, b, c, enc in exs:
            la, lb, lc = lens[a], lens[b], lens[c]
            if la+lb+lc != len(enc): return None
            parts = {a: enc[:la], b: enc[la:la+lb], c: enc[la+lb:]}
            for s, st in parts.items():
                if s in lexeme and lexeme[s] != st: return None
                lexeme[s] = st
        # verify all
        for a, b, c, enc in exs:
            if lexeme.get(a,'')+lexeme.get(b,'')+lexeme.get(c,'') != enc: return None
        if len(lexeme) != len(symbols): return None
        return lexeme
    import copy
    dom0 = {s: set(range(lo, hi+1)) for s in symbols}
    if not propagate(dom0):
        raise AssertionError('note17 infeasible')
    result = {}
    def search(dom):
        unsolved = [s for s in symbols if len(dom[s]) > 1]
        if not unsolved:
            return derive(dom)
        v = min(unsolved, key=lambda s: len(dom[s]))
        for val in sorted(dom[v]):
            nd = copy.deepcopy(dom)
            nd[v] = {val}
            if propagate(nd):
                r = search(nd)
                if r: return r
        return None
    lexeme = search(dom0)
    assert lexeme, 'note17 no dictionary'
    # decode long inscription (prefix-free -> unique greedy)
    bystr = {v: k for k, v in lexeme.items()}
    enc = ins['encoded']; i = 0; decoded = []
    while i < len(enc):
        matched = None
        for L in range(lo, hi+1):
            seg = enc[i:i+L]
            if seg in bystr:
                matched = (seg, L); break
        assert matched, f'decode stuck at {i}'
        decoded.append(bystr[matched[0]]); i += matched[1]
    msg = ''.join(decoded)
    assert len(msg) == ins['symbol_count'], ('count', len(msg))
    assert (_z.crc32(msg.encode()) & 0xffffffff) == ins['crc32'], 'crc'
    lexemes_in_order = ','.join(lexeme[s] for s in symbols)
    return msg + '|' + lexemes_in_order

# =================== NOTE 18 ===================
def solve_rational(A, b):
    from fractions import Fraction
    n = len(A)
    M = [[Fraction(A[i][j]) for j in range(n)] + [Fraction(b[i])] for i in range(n)]
    for c in range(n):
        piv = next((i for i in range(c, n) if M[i][c] != 0), None)
        if piv is None:
            return None
        M[c], M[piv] = M[piv], M[c]
        pv = M[c][c]
        M[c] = [v / pv for v in M[c]]
        for i in range(n):
            if i != c and M[i][c] != 0:
                f = M[i][c]
                M[i] = [M[i][k] - f*M[c][k] for k in range(n+1)]
    return [M[i][n] for i in range(n)]

def solve_note18(note):
    import random
    j = note['evidence'][0]['json']
    nf = j['features']; bound = j['bound']; corrupt = j['corrupt_rows']; rows = j['rows']
    n = len(rows); need_in = n - corrupt
    pairs = [(i, k) for i in range(nf) for k in range(i+1, nf)]
    rnd = random.Random(18)
    for (pi, pj) in pairs:
        def feat(r):
            f = r['features']
            return [1] + f[:] + [f[pi]*f[pj]]
        design = [(feat(r), r['output'], r['id']) for r in rows]
        found = None
        for _ in range(6000):
            pick = rnd.sample(range(n), nf+2)
            A = [design[i][0] for i in pick]
            b = [design[i][1] for i in pick]
            sol = solve_rational(A, b)
            if sol is None:
                continue
            if any(x.denominator != 1 for x in sol):
                continue
            coef = [int(x) for x in sol]
            if any(abs(c) > bound for c in coef):
                continue
            inl = [d for d in design if sum(coef[t]*d[0][t] for t in range(nf+2)) == d[1]]
            if len(inl) == need_in:
                found = coef; break
        if found:
            bad = sorted(d[2] for d in design if sum(found[t]*d[0][t] for t in range(nf+2)) != d[1])
            parts = [f'{pi},{pj}', ','.join(map(str, found)), ','.join(bad)]
            return '|'.join(parts)
    raise AssertionError('note18 no model')

# =================== NOTE 19 ===================
def solve_note19(note):
    j = note['evidence'][0]['json']
    width = j['width']; known = {int(k): v for k, v in j['known'].items()}
    parities = j['parities']; checksum = j['checksum']
    total = width*width  # 169
    allcells = set(known)
    for par in parities:
        allcells |= set(par['cells'])
    mn, mx = min(allcells), max(allcells)
    universe = list(range(mn, mn+total))
    assert allcells <= set(universe), 'index range'
    unknown = [c for c in universe if c not in known]
    vidx = {c: i for i, c in enumerate(unknown)}
    F = len(unknown)
    rows = []
    for par in parities:
        mask = 0; rhs = par['parity'] & 1
        for c in par['cells']:
            if c in known:
                rhs ^= known[c]
            else:
                mask ^= (1 << vidx[c])
        rows.append(mask | (rhs << F))
    sol = gf2_particular(rows, F)
    assert sol is not None, 'note19 unsolvable'
    full = dict(known)
    for c in unknown:
        full[c] = (sol >> vidx[c]) & 1
    bits = ''.join(str(full[c]) for c in universe)
    assert len(bits) == total
    assert (_z.crc32(bits.encode()) & 0xffffffff) == checksum, 'note19 crc'
    return bits

# =================== NOTE 20 ===================
def solve_note20(note):
    import hashlib as _h, math
    j = note['evidence'][0]['json']
    p = j['p']; cal = j['calibration']; target = j['target']; sha = j['answer_sha256']
    order = p - 1  # 65536
    g = cal[0][0]
    m = int(math.isqrt(order)) + 1
    baby = {}
    cur = 1
    for i in range(m):
        baby.setdefault(cur, i); cur = cur * g % p
    factor = pow(g, (p-1-m) % (p-1), p)  # g^{-m}
    def dlog(h):
        gamma = h % p
        for i in range(m):
            if gamma in baby:
                return (i*m + baby[gamma]) % order
            gamma = gamma * factor % p
        return None
    e = [dlog(v) % order for b, v in cal]  # channel exponents
    def decode(model):
        msg = bytearray()
        for jx, t in enumerate(target):
            ec = e[jx % 8]
            dinv = pow(ec % order, -1, order)
            if model == 'rsa':
                mj = pow(t, dinv, p)
            else:  # g^(m*e)
                mj = (dlog(t) * dinv) % order
            if mj > 255:
                return None
            msg.append(mj)
        return bytes(msg)
    for model in ('rsa', 'glog'):
        raw = decode(model)
        if raw is None:
            continue
        for cand in (raw, raw.rstrip(b'\x00')):
            if _h.sha256(cand).hexdigest() == sha:
                return cand.decode('ascii')
    raise AssertionError('note20 failed')

# =================== NOTE 21 ===================
def solve_note21(note):
    import hashlib as _h
    j = note['evidence'][0]['json']
    rows = j['rows']; sha = j['answer_sha256']
    residues = []
    for p, S, P, a, b, qtag, ctag in rows:
        disc = (S*S - 4*P) % p
        r = modsqrt(disc, p)
        assert r is not None, ('no sqrt', p)
        inv2 = pow(2, -1, p)
        cands = [((S + r) * inv2) % p, ((S - r) * inv2) % p]
        match = [v for v in cands
                 if (a*v*v + b*v) % p == qtag % p and (v*v*v + 3*v + 5) % p == ctag % p]
        assert len(match) >= 1, ('no match', p)
        residues.append((p, match[0]))
    X = 0; M = 1
    for p, v in residues:
        g = pow(M % p, -1, p)
        t = ((v - X) * g) % p
        X += M * t; M *= p
    ans = str(X)
    assert _h.sha256(ans.encode()).hexdigest() == sha, 'note21 sha'
    return ans

# =================== NOTE 22 ===================
def poly_roots_bruteforce(coef, p):
    # coef constant-first; evaluate via Horner on reversed (high->low)
    hi = coef[::-1]
    roots = []
    for r in range(p):
        acc = 0
        for c in hi:
            acc = (acc * r + c) % p
        if acc == 0:
            roots.append(r)
    return roots

def solve_note22(note):
    import hashlib as _h
    j = note['evidence'][0]['json']
    p = j['p']; coef = j['coefficients']; sha = j['answer_sha256']
    for variant in (coef, coef[::-1]):
        roots = poly_roots_bruteforce(variant, p)
        if len(roots) == 9:
            ans = ','.join(map(str, sorted(roots)))
            if _h.sha256(ans.encode()).hexdigest() == sha:
                return ans
    raise AssertionError('note22 failed')

# =================== NOTE 23 ===================
def solve_note23(note):
    import hashlib as _h, random
    j = note['evidence'][0]['json']
    probes = j['probes']; target = j['target']; sha = j['answer_sha256']
    W = 32; nvars = W + 1; maxf = 17
    n = len(probes)
    rnd = random.Random(23)
    masks = [0]*W; consts = 0
    for bit in range(W):
        eqs = [(inp | (1 << W), (out >> bit) & 1) for inp, out in probes]
        sol = None
        for _ in range(20000):
            pick = rnd.sample(range(n), nvars)
            xs = gf2_solve_square([eqs[i][0] for i in pick], [eqs[i][1] for i in pick], nvars)
            if xs is None:
                continue
            if sum(1 for a, r in eqs if parity(a & xs) == r) >= n - maxf:
                sol = xs; break
        assert sol is not None, f'note23 bit {bit} failed'
        masks[bit] = sol & ((1 << W) - 1)
        if (sol >> W) & 1:
            consts |= (1 << bit)
    Ainv = gf2_inv(masks, W)
    assert Ainv is not None
    msg = bytearray()
    for y in target:
        t = y ^ consts
        x = 0
        for b in range(W):
            if parity(Ainv[b] & t):
                x |= (1 << b)
        msg += x.to_bytes(4, 'little')
    raw = bytes(msg)
    for cand in (raw.rstrip(b'\x00'), raw):
        if _h.sha256(cand).hexdigest() == sha:
            return cand.decode('ascii')
    raise AssertionError('note23 sha')

SOLVERS = {1: solve_note1, 2: solve_note2, 3: solve_note3, 4: solve_note4, 5: solve_note5, 6: solve_note6, 7: solve_note7, 8: solve_note8, 9: solve_note9, 10: solve_note10, 11: solve_note11, 12: solve_note12, 13: solve_note13, 14: solve_note14, 15: solve_note15, 16: solve_note16, 17: solve_note17, 18: solve_note18, 19: solve_note19, 20: solve_note20, 21: solve_note21, 22: solve_note22, 23: solve_note23}

# =================== driver ===================
if __name__ == '__main__':
    n = 1
    while n <= NPAGES:
        if len(answers) >= n and answers[n-1] is not None:
            n += 1; continue
        if n == NPAGES:
            flag = decrypt(n, prev_for(n)).decode('utf-8', 'replace')
            print('FLAG PAGE', n, ':', flag); break
        note = get_note(n)
        if n not in SOLVERS:
            print(f'=== NOTE {n} (no solver yet) ===')
            print('description:', note.get('description', '')[:1500])
            print('keys:', list(note.keys()))
            break
        ans = SOLVERS[n](note)
        print(f'note {n} answer: {ans[:120]}{"..." if len(ans)>120 else ""}')
        if commit(n, ans):
            print(f'  committed, page {n+1} decrypts')
            n += 1
        else:
            print(f'  REJECTED by oracle'); break
    print('answers so far:', len(answers))
