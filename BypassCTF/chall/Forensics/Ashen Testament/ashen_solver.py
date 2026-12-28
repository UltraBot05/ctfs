"""Recover the Ashen Testament archive from the supplied sector image."""
from pathlib import Path
import collections
import hashlib
import json
import struct
import zlib

ROOT = Path(__file__).resolve().parent

def sectors(data):
    assert len(data) % 512 == 0
    return [data[i:i+512] for i in range(0, len(data), 512)]

def transport(ss):
    groups = collections.defaultdict(dict)
    counts = {}
    for s in ss:
        if s[:4] != b'PLX4':
            continue
        seq, part, count, size = struct.unpack_from('>HHHH', s, 4)
        if size > 496 or part >= count:
            continue
        if zlib.crc32(s[:12+size]) != int.from_bytes(s[12+size:16+size], 'big'):
            continue
        if part in groups[seq] and groups[seq][part] != s[12:12+size]:
            raise ValueError('Conflicting valid parts')
        groups[seq][part] = s[12:12+size]
        counts[seq] = count
    for seq, parts in sorted(groups.items()):
        if len(parts) == counts[seq]:
            yield seq, b''.join(parts[i] for i in range(counts[seq]))

def unpack(raw):
    data = zlib.decompress(raw)
    if data[:4] != b'PLR4':
        raise ValueError('Not PLR4')
    pos = 4
    records = []
    while pos < len(data):
        length, count = struct.unpack_from('>II', data, pos)
        pos += 8
        head = json.loads(data[pos:pos+length])
        pos += length
        files = {}
        for _ in range(count):
            n, size = struct.unpack_from('>HI', data, pos)
            pos += 6
            name = data[pos:pos+n].decode()
            pos += n
            files[name] = data[pos:pos+size]
            pos += size
        records.append((head, files))
    assert pos == len(data)
    return records

def decrypt(sequence, previous, raw):
    pad = hashlib.shake_256(b'AT'+struct.pack('>I', sequence)+previous.encode()).digest(len(raw))
    return unpack(bytes(a^b for a,b in zip(raw,pad)))

def dispatch(ss):
    chain = recover_history(ss)
    d = {p[1]: p[3:3+p[2]] for _,p in chain if p[0] == ord('D')}
    return zlib.decompress(b''.join(d[k] for k in sorted(d))).decode()

def audio_receiver(head, files):
    import io
    import wave
    import numpy as np
    card = json.loads(files['receiver-card.json'])
    def differential(name):
        with wave.open(io.BytesIO(files[name])) as w:
            a = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').reshape(-1,2).astype(float)
            return (a[:,0]-a[:,1])/2, w.getframerate()
    pilot, rate = differential('pilot.wav')
    # The pilot's dominant AC component is 541 Hz on the nominal clock.
    # Estimate the stretch from the receiver's strongest candidate frequency.
    seg = pilot[150:700]
    fft = abs(np.fft.rfft((seg-seg.mean())*np.hanning(len(seg)), n=131072))
    peak = np.argmax(fft[round(450*131072/rate):round(600*131072/rate)])+round(450*131072/rate)
    factor = 541/(peak*rate/131072)
    factor = round(factor, 3)
    x, _ = differential('receiver.wav')
    alphabet = card['alphabet']
    freqs = card['low_nominal_hz']+card['high_nominal_hz']
    n = np.arange(len(x))
    accum = np.c_[np.zeros(len(freqs)), np.cumsum(
        x[None,:]*np.exp(-2j*np.pi*np.array(freqs)[:,None]*n[None,:]/(rate*factor)), axis=1)]
    durations = [v*factor for v in card['nominal_pilot_samples']]
    def energy(a,b):
        a, b = int(a)+60, int(b)-60
        return abs(accum[:,b]-accum[:,a])**2
    def symbol(a,b):
        e=energy(a,b)
        return alphabet[int(np.argmax(e[:4]))*8+int(np.argmax(e[4:]))]
    best = None
    for first in (0,1):
        for start in range(*card['start_interval']):
            t = float(start)
            score = 0
            for j,ch in enumerate(card['sync']):
                end = t+durations[(first+j)%2]
                e = energy(t,end)
                idx = alphabet.index(ch)
                score += e[idx//8]+e[4+idx%8]
                t = end
            if best is None or score > best[0]:
                best = score,start,first
    _, start, first = best
    t = float(start)
    decoded = ''
    for j in range(len(card['sync'])+card['payload_symbols']+7):
        end = t+durations[(first+j)%2]
        decoded += symbol(t,end)
        t = end
    sync = decoded[:len(card['sync'])]
    message = decoded[len(sync):len(sync)+card['payload_symbols']]
    check = decoded[-7:]
    checksum = 0
    for ch in check:
        checksum = checksum*32+alphabet.index(ch)
    assert sync == card['sync'] and checksum == zlib.crc32(message.encode())
    return message

def directory(head, files):
    card = json.loads(files['directory-card.json'])
    candidates = []
    for name, buf in files.items():
        if not name.startswith('fragments/') or len(buf) < 8:
            continue
        a = struct.unpack_from('<BBHI', buf)
        crc, ordinal, parent, size = struct.unpack_from('>IBBH', buf)
        for rev, (p, o, n, c) in enumerate((a, (parent,ordinal,size,crc))):
            if n != len(buf)-8 or n % 2 or o >= 8:
                continue
            coded = bytes(v ^ ((p ^ (o*29)) & 255) for v in buf[8:])
            delta = bytearray()
            for i in range(0,n,2):
                count, value = coded[i:i+2] if rev == 0 else coded[i:i+2][::-1]
                if count == 0:
                    break
                delta.extend([value]*count)
            else:
                plain = bytearray()
                previous = 0
                for v in delta:
                    previous ^= v
                    plain.append(previous)
                if zlib.crc32(plain) == c:
                    candidates.append((p,o,c,bytes(plain)))
    by_position = collections.defaultdict(list)
    for row in set(candidates):
        by_position[row[:2]].append(row)
    def search(index, parent, crc, data):
        if index == card['blocks']:
            if crc == card['terminal_crc32'] and hashlib.sha256(data).hexdigest() == card['archive_sha256']:
                return data
            return None
        for _, _, c, plain in by_position[parent,index%8]:
            result = search(index+1, c&255, c, data+plain)
            if result is not None:
                return result
        return None
    answer = search(0, 0, 0, b'')
    if answer is None:
        raise ValueError('No valid directory chain')
    return answer.decode()

def seating(head, files):
    import z3
    data = json.loads(files['seating.json'])
    names = data['names']
    pos = {name:z3.Int('slot_'+name) for name in names}
    solver = z3.Solver()
    solver.add(z3.Distinct(*pos.values()))
    for p in pos.values():
        solver.add(p>=0,p<len(names))
    for c in data['constraints']:
        a,b = pos[c['a']],pos[c['b']]
        d = z3.Abs(a-b)
        v = c['value']
        kind = c['kind']
        solver.add({'distance':d==v,'before':a<b,'parity':d%2==v,'gap':d>=v}[kind])
    assert solver.check() == z3.sat
    model = solver.model()
    values = {name:model.eval(p).as_long() for name,p in pos.items()}
    return ','.join(sorted(names,key=values.get))

def residue(head, files):
    data = json.loads(files['observations.json'])
    x, mod = 0, 1
    for p,s,q,a,b,tag,cubic in data['rows']:
        roots = [v for v in range(p) if (v*v-s*v+q)%p==0
                 and (a*v*v+b*v-tag)%p==0 and (v**3+3*v+5-cubic)%p==0]
        assert len(roots)==1
        x += mod*((roots[0]-x)*pow(mod,-1,p)%p)
        mod *= p
    assert x < 2**105
    assert hashlib.sha256(str(x).encode()).hexdigest()==data['answer_sha256']
    return str(x)

def phase_mesh(head, files):
    d = json.loads(files['phase-mesh.json'])
    p = d['modulus']
    edges = {}
    for e in d['readings']:
        a,b,v = e['a'],e['b'],e['delta']
        edges[a,b] = v
        edges[b,a] = -v % p
    anchor,phase = d['anchor']
    values = {anchor:phase}
    for node in d['nodes']:
        if node == anchor:
            continue
        votes = collections.Counter((phase+edges[anchor,k]+edges[k,node])%p
                                    for k in d['nodes'] if k not in (anchor,node))
        values[node] = votes.most_common(1)[0][0]
    bad = sorted(e['id'] for e in d['readings']
                 if (values[e['b']]-values[e['a']])%p != e['delta'])
    assert len(bad) == d['faults']
    return ','.join(str(values[n]) for n in d['nodes'])+'|'+','.join(bad)

def budget(head, files):
    import numpy as np
    from scipy.optimize import milp, Bounds, LinearConstraint
    d = json.loads(files['budgets.json'])
    items = sorted(d['items'],key=lambda i:i['id'])
    n = len(items)
    costs = np.array([i['costs'] for i in items]).T
    val = np.array([i['value'] for i in items])
    limits = np.array(d['budgets'])
    con = LinearConstraint(costs,0,limits)
    def optimum(lo,hi):
        res = milp(-val,integrality=np.ones(n),bounds=Bounds(lo,hi),constraints=con)
        return round(-res.fun) if res.success else -1
    lo,hi = np.zeros(n),np.ones(n)
    best = optimum(lo,hi)
    selected = []
    for i in range(n):
        if sum(items[j]['value'] for j in selected) == best:
            break
        lo[i] = 1
        if optimum(lo,hi) == best:
            selected.append(i)
        else:
            lo[i] = 0
            hi[i] = 0
    assert sum(items[j]['value'] for j in selected) == best
    return str(best)+'|'+','.join(items[j]['id'] for j in selected)

def overlap(head, files):
    d = json.loads(files['observations.json'])
    cells = [None]*101
    for start,rot,values in d['records']:
        values = values[-rot:]+values[:-rot] if rot else values
        for j,v in enumerate(values):
            k = (start+j)%101
            assert cells[k] in (None,v)
            cells[k] = v
    answer = ','.join(str(cells[i]) for i in d['indices'])
    assert hashlib.sha256(answer.encode()).hexdigest() == d['answer_sha256']
    return answer

def meridian(head, files):
    import itertools
    controls = json.loads(files['control-points.json'])
    surveys = json.loads(files['surveys.json'])
    frames = sorted({t['frame'] for t in controls['ties']})
    choices = []
    def apply(t,p):
        scale,swap,sx,sy,tx,ty = t
        x,y = p[::-1] if swap else p
        return scale*sx*x+tx,scale*sy*y+ty
    for frame in frames:
        ties = [t for t in controls['ties'] if t['frame']==frame]
        options = set()
        for scale,swap,sx,sy in itertools.product(controls['scales'],(False,True),(-1,1),(-1,1)):
            base = scale,swap,sx,sy,0,0
            for t in ties:
                x,y = apply(base,t['local'])
                options.add((scale,swap,sx,sy,t['global'][0]-x,t['global'][1]-y))
        choices.append([t for t in options if sum(apply(t,r['local'])==tuple(r['global'])
                        for r in ties)>=controls['valid_per_frame']])
    solutions = []
    for combo in itertools.product(*choices):
        transforms = dict(zip(frames,combo))
        stations = [(r['id'],*apply(transforms[r['frame']],r['local']),r['square_range'])
                    for r in surveys['stations']]
        votes = collections.Counter()
        for a,b,c in itertools.combinations(stations,3):
            _,x,y,ra = a
            _,u,v,rb = b
            _,w,z,rc = c
            aa,bb = 2*(u-x),2*(v-y)
            cc = u*u+v*v-x*x-y*y+ra-rb
            dd,ee = 2*(w-x),2*(z-y)
            ff = w*w+z*z-x*x-y*y+ra-rc
            det = aa*ee-bb*dd
            if not det:
                continue
            xn,yn = cc*ee-bb*ff,aa*ff-cc*dd
            if xn%det or yn%det:
                continue
            px,py = xn//det,yn//det
            if max(abs(px),abs(py))<=surveys['limit'] and (px-x)**2+(py-y)**2==ra:
                votes[px,py] += 1
        if not votes:
            continue
        for (x,y),_ in votes.most_common(4):
            good = [r for r in stations if (x-r[1])**2+(y-r[2])**2==r[3]]
            if len(good) == surveys['valid_ranges']:
                badc = sorted(t['id'] for t in controls['ties']
                              if apply(transforms[t['frame']],t['local'])!=tuple(t['global']))
                badr = sorted(set(r[0] for r in stations)-set(r[0] for r in good))
                solutions.append(f"{x},{y}|"+','.join(badc)+'|'+','.join(badr))
    assert len(set(solutions)) == 1, len(solutions)
    return solutions[0]

def reversible_loom(head, files):
    data = json.loads(files['loom.json'])
    width = data['width']
    mask = (1 << width) - 1
    def apply_rule(row, rule):
        out = 0
        for i in range(width):
            idx = ( ((row >> ((i-1) % width)) & 1) << 2
                  | ((row >> i) & 1) << 1
                  | ((row >> ((i+1) % width)) & 1))
            out |= ((rule >> idx) & 1) << i
        return out
    def step(pair, rule):
        a, b = pair
        return b, (a ^ apply_rule(b, rule)) & mask
    def rotate(row, amount):
        return sum(((row >> ((i+amount) % width)) & 1) << i for i in range(width))
    candidates = []
    for rule in range(256):
        for rotation in range(width):
            if all(tuple(rotate(v, rotation) for v in __import__('functools').reduce(
                    lambda pair, _: step(pair, rule), range(c['steps']), tuple(c['initial'])))
                    == tuple(c['exported']) for c in data['calibration']):
                candidates.append((rule, rotation))
    assert len(candidates) == 1, candidates
    rule, rotation = candidates[0]
    state = tuple(sum(((row >> ((i-rotation) % width)) & 1) << i for i in range(width))
                  for row in data['exported_terminal'])
    for _ in range(data['main_steps']):
        new_a, new_b = state
        old_b = new_a
        old_a = new_b ^ apply_rule(new_a, rule)
        state = old_a & mask, old_b
    return ','.join(map(str, (rule, (-rotation) % width, *state)))

def adjacent_powers(head, files):
    data = json.loads(files['observations.json'])
    p = [None] * 43
    for x, pk, pk1 in data['probes']:
        assert p[pk] in (None, pk1)
        p[pk] = pk1
    assert all(v is not None for v in p) and len(set(p)) == 43
    inverse = [None] * 43
    for x, y in enumerate(p):
        inverse[y] = x
    return ','.join(str(inverse[y]) for y in data['target'])

def feedback_alphabet(head, files):
    d = json.loads(files['observations.json'])
    for period in range(5, 11):
        for a in range(251):
            votes = [collections.Counter() for _ in range(period)]
            for m,c in d['probes']:
                for i in range(1,len(c)):
                    votes[i%period][(c[i]-m[i]-a*c[i-1])%251] += 1
            key = [v.most_common(1)[0][0] for v in votes]
            errors = sum(sum(v.values())-v[k] for v,k in zip(votes,key))
            if errors > 2 or a == 0:
                continue
            ivs = collections.Counter((c[0]-m[0]-key[0])*pow(a,-1,251)%251
                                      for m,c in d['probes'])
            iv = ivs.most_common(1)[0][0]
            prev = iv
            out = []
            for i,c in enumerate(d['target']):
                out.append((c-key[i%period]-a*prev)%251)
                prev = c
            try:
                answer = bytes(out).decode('ascii')
            except (ValueError,UnicodeDecodeError):
                continue
            if hashlib.sha256(answer.encode()).hexdigest() == d['answer_sha256']:
                return answer
    raise ValueError('No feedback key verified')

def frozen_recurrence(head, files):
    import random
    d = json.loads(files['recurrence.json'])
    p,n = d['modulus'],d['order']
    traces = d['traces']
    def solve(rows):
        mat = [list(r) for r in rows]
        for j in range(n):
            k = next((k for k in range(j,n) if mat[k][j]%p),None)
            if k is None: return None
            mat[j],mat[k] = mat[k],mat[j]
            inv = pow(mat[j][j],-1,p)
            mat[j] = [v*inv%p for v in mat[j]]
            for k in range(n):
                if k != j:
                    v=mat[k][j]
                    mat[k]=[(a-v*b)%p for a,b in zip(mat[k],mat[j])]
        return [mat[i][-1] for i in range(n)]
    def predict(seed,coef,count):
        seq=list(seed)
        for _ in range(count):
            seq.append(sum(x*y for x,y in zip(coef,reversed(seq[-n:])))%p)
        return seq[n:]
    rng=random.Random(12345)
    for _ in range(5000):
        sample=rng.sample(traces,n)
        coef=solve([list(reversed(t[:n]))+[t[n]] for t in sample])
        if coef is None: continue
        good=0
        for t in traces:
            predicted=predict(t[:n],coef,len(t)-n)
            if sum(x!=y for x,y in zip(predicted,t[n:])) == 1:
                good+=1
        if good == len(traces):
            forecast=predict(d['terminal_seed'],coef,d['forecast_count'])
            return ','.join(map(str,coef))+'|'+','.join(map(str,forecast))
    raise ValueError('No recurrence consistent with every trace')

def mutual_preference(head, files):
    import itertools
    d=json.loads(files['preferences.json'])
    l,r,c=d['left_preferences'],d['right_preferences'],d['costs']
    lr=[{v:i for i,v in enumerate(row)} for row in l]
    rr=[{v:i for i,v in enumerate(row)} for row in r]
    best=None
    for perm in itertools.permutations(range(len(l))):
        score=sum(c[i][v] for i,v in enumerate(perm))
        if best is not None and (score,perm)>=best: continue
        inv=[0]*len(l)
        for i,v in enumerate(perm): inv[v]=i
        if any(lr[i][j]<lr[i][perm[i]] and rr[j][i]<rr[j][inv[j]]
               for i in range(len(l)) for j in range(len(l))):
            continue
        best=score,perm
    assert best is not None
    return str(best[0])+'|'+','.join(map(str,best[1]))

def spectrum_card(head, files):
    import io, wave
    import numpy as np
    d=json.loads(files['terminal-card.json'])
    def read(name):
        with wave.open(io.BytesIO(files[name])) as w:
            return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float),w.getframerate()
    train,rate=read('training.wav')
    symbols=d['training_symbols']
    factor=len(train)/(len(symbols)*d['nominal_training_samples'])
    freqs=np.array(d['nominal_frequency_candidates'])
    code={}
    for i,ch in enumerate(symbols):
        seg=train[round(i*len(train)/len(symbols)):round((i+1)*len(train)/len(symbols))]
        spectrum=abs(np.fft.rfft(seg*np.hanning(len(seg)),n=65536))
        power=[max(spectrum[max(0,round(f/factor*65536/rate)-12):round(f/factor*65536/rate)+13]) for f in freqs]
        pair=tuple(sorted(int(freqs[j]) for j in np.argsort(power)[-2:]))
        code[ch]=pair
    assert len(set(code.values()))==32
    x,_=read('recording.wav')
    n=np.arange(len(x))
    accum=np.c_[np.zeros(len(freqs)),np.cumsum(x[None,:]*np.exp(-2j*np.pi*freqs[:,None]*n[None,:]/(rate*factor)),axis=1)]
    lookup={int(f):i for i,f in enumerate(freqs)}
    pairidx={ch:[lookup[f] for f in pair] for ch,pair in code.items()}
    def energy(a,b):
        return abs(accum[:,int(b)-25]-accum[:,int(a)+25])**2
    best=None
    for delta in d['actual_duration_delta_candidates']:
        for short in range(590,691):
            for first in (0,1):
                for start in range(*d['start_interval'],5):
                    total=len(d['sync'])+d['payload_symbols']+7
                    if start+total*short+delta*(total//2 + (total%2)*first)>len(x): continue
                    t=start; score=0
                    for j,ch in enumerate(d['sync']):
                        end=t+short+delta*((j+first)%2)
                        e=energy(t,end)
                        score+=sum(e[k] for k in pairidx[ch])/(end-t)**2
                        t=end
                    if best is None or score>best[0]: best=score,start,short,delta,first
    _,start,short,delta,first=best
    t=start; decoded=''
    for j in range(len(d['sync'])+d['payload_symbols']+7):
        end=t+short+delta*((j+first)%2)
        e=energy(t,end)
        decoded+=max(code,key=lambda ch:sum(e[k] for k in pairidx[ch]))
        t=end
    assert decoded.startswith(d['sync'])
    message=decoded[len(d['sync']):-7]
    crc=0
    for ch in decoded[-7:]: crc=crc*32+d['alphabet'].index(ch)
    assert crc==zlib.crc32(message.encode()), (best,decoded)
    return message+'|'+','.join('/'.join(map(str,code[ch])) for ch in d['alphabet'])

def scarred_inscription(head, files):
    d=json.loads(files['inscriptions.json'])
    alphabet=d['alphabet']; size=d['original_length']
    def distance(a,b):
        row=list(range(len(b)+1))
        for i,x in enumerate(a,1):
            nxt=[i]
            for j,y in enumerate(b,1):
                nxt.append(min(nxt[-1]+1,row[j]+1,row[j-1]+(x!=y)))
            row=nxt
        return row[-1]
    result=[]
    for record in sorted(d['records'],key=lambda r:r['index']):
        src=record['copies'][0]
        adjusted=set()
        if len(src)==size+1:
            adjusted={src[:i]+src[i+1:] for i in range(len(src))}
        elif len(src)==size-1:
            adjusted={src[:i]+c+src[i:] for i in range(len(src)+1) for c in alphabet}
        else: raise ValueError('Unexpected inscription length')
        found=set()
        for s in adjusted:
            for i in range(size):
                for c in alphabet:
                    candidate=s[:i]+c+s[i+1:]
                    if zlib.crc32(candidate.encode())==record['crc32']:
                        if all(distance(candidate,t)<=2 for t in record['copies']):
                            found.add(candidate)
        assert len(found)==1, (record['index'],len(found))
        result.append(found.pop())
    return ''.join(result)

def sequence_alignment(head, files):
    d=json.loads(files['alignment.json'])
    a,b=d['first'],d['second']; m,n=len(a),len(b)
    dp=[[0]*(n+1) for _ in range(m+1)]
    for i in range(m,-1,-1):
        for j in range(n,-1,-1):
            if i==m and j==n: continue
            opts=[]
            if i<m: opts.append(d['deletion'][a[i]]+dp[i+1][j])
            if j<n: opts.append(d['insertion'][b[j]]+dp[i][j+1])
            if i<m and j<n: opts.append(d['substitution'][a[i]][b[j]]+dp[i+1][j+1])
            dp[i][j]=min(opts)
    i=j=0; ops=''
    while i<m or j<n:
        if i<m and dp[i][j]==d['deletion'][a[i]]+dp[i+1][j]:
            ops+='D';i+=1
        elif j<n and dp[i][j]==d['insertion'][b[j]]+dp[i][j+1]:
            ops+='I';j+=1
        else: ops+='M';i+=1;j+=1
    return str(dp[0][0])+'|'+ops

def fractional_press(head, files):
    from fractions import Fraction
    d=json.loads(files['press.json'])
    tag=Fraction(int(d['tag_hex'],16),1<<d['denominator_power'])
    lo,hi=Fraction(0),Fraction(1)
    weights=d['weights']; total=sum(weights); out=''
    for _ in range(d['length']):
        start=lo
        for ch,w in zip(d['alphabet'],weights):
            end=start+(hi-lo)*w/total
            if start<=tag<end:
                out+=ch;lo,hi=start,end;break
            start=end
        else: raise ValueError('Tag outside interval')
    assert zlib.crc32(out.encode())==d['crc32']
    return out

def resonance_kernel(head, files):
    import itertools
    import numpy as np
    d=json.loads(files['impulse-calibration.json'])
    ring=json.loads(files['shuffled-ring.json'])
    trials=d['trials']
    X=np.array([x for x,y in trials],dtype=np.int64)
    Y=np.array([y for x,y in trials],dtype=np.int64)
    low,high=d['coefficient_range']; bl,bh=d['bias_range']
    tails=list(itertools.product(range(low,high+1),repeat=4))
    right=np.array(tails,dtype=np.int64)
    contrib=right@X[:,5:].T
    solutions=[]
    for left in tails:
        base=X[:,0]+X[:,1:5]@np.array(left)
        residual=Y[None,:]-base[None,:]-contrib
        # A correct kernel shares a single bias on all but the faulty readings.
        prefix=np.sort(residual[:,:12],axis=1)
        possible=np.flatnonzero(np.any((prefix[:,2:]==prefix[:,:-2]) &
                         (prefix[:,2:]>=bl) & (prefix[:,2:]<=bh),axis=1))
        for j in possible:
            counts=collections.Counter(int(v) for v in residual[j] if bl<=v<=bh)
            for bias,count in counts.items():
                if count>=len(trials)-d['faults']:
                    solutions.append(([1,*left,*tails[j]],bias))
    for coef,bias in solutions:
        y=ring['samples']; hist=ring['history_oldest_first']
        for shift in range(len(y)):
            ordered=y[shift:]+y[:shift]; seq=list(hist)
            for v in ordered:
                seq.append(v-bias-sum(coef[j]*seq[-j] for j in range(1,9)))
            try: msg=bytes(seq[8:]).decode('ascii')
            except (ValueError,UnicodeDecodeError): continue
            if zlib.crc32(msg.encode())==ring['message_crc32']:
                return msg+'|'+','.join(map(str,coef+[bias]))
    raise ValueError('No verified kernel')

def modsolve(rows, n, p):
    m=[[v%p for v in row] for row in rows]; pivot=[]; k=0
    for j in range(n):
        t=next((t for t in range(k,len(m)) if m[t][j]),None)
        if t is None: continue
        m[k],m[t]=m[t],m[k]
        inv=pow(m[k][j],-1,p);m[k]=[v*inv%p for v in m[k]]
        for t in range(len(m)):
            if t!=k and m[t][j]:
                v=m[t][j];m[t]=[(a-v*b)%p for a,b in zip(m[t],m[k])]
        pivot.append(j);k+=1
    if any(not any(row[:n]) and row[n] for row in m): return None
    x=[0]*n
    for i,j in enumerate(pivot): x[j]=m[i][n]
    return x

def packed_oracle(head, files):
    import itertools
    fixtures=json.loads(files['assembler-fixtures.json'])['fixtures']
    traces=json.loads(files['compound-traces.json'])['traces']
    logical=[t['logical'] for t in fixtures]
    packed=[bytes.fromhex(t['packed']) for t in fixtures]
    choices=[]
    for perm in itertools.permutations(range(3)):
        masks=[collections.Counter(b[j]^a[perm[j]] for a,b in zip(logical,packed)).most_common(1)[0][0] for j in range(3)]
        score=sum(all(b[j]==(a[perm[j]]^masks[j]) for j in range(3)) for a,b in zip(logical,packed))
        choices.append((score,perm,masks))
    _,perm,masks=max(choices)
    def unpack(buf):
        out=[]
        for i in range(0,len(buf),3):
            fields=[0]*3
            for j in range(3):fields[perm[j]]=buf[i+j]^masks[j]
            out.append(fields)
        return out
    opcodes=sorted({a[0] for a in logical})
    tests=[(list(bytes.fromhex(t['before'])),unpack(bytes.fromhex(t['packed_stream'])),list(bytes.fromhex(t['exported_after']))) for t in traces]
    names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
    def execute(reg,program,ops,reverse=False):
        r=reg[:]
        for op,a,b in (reversed(program) if reverse else program):
            name=ops[op]
            if name=='XOR':r[a]^=b
            elif name=='ADD':r[a]=(r[a]+(-b if reverse else b))&255
            elif name=='ROL':
                k=(-b if reverse else b)%8;r[a]=((r[a]<<k)|(r[a]>>(8-k)))&255
            elif name=='SWAP':r[a],r[b]=r[b],r[a]
            elif name=='MIX':r[a]=(r[a]+(-r[b] if reverse else r[b]))&255
            elif name=='MUL':r[a]=(r[a]*(pow(b|1,-1,256) if reverse else (b|1)))&255
            else:r[a]^=r[b]
        return r
    for names_order in itertools.permutations(names):
        ops=dict(zip(opcodes,names_order))
        try: states=[execute(before,prog,ops) for before,prog,_ in tests]
        except (IndexError,KeyError): continue
        columns={tuple(row[j] for row in states):j for j in range(16)}
        try: export=[columns[tuple(t[2][j] for t in tests)] for j in range(16)]
        except KeyError: continue
        if len(set(export))!=16:continue
        final=[0]*16
        for j,k in enumerate(export): final[k]=bytes.fromhex(json.loads(files['terminal.json'])['exported'])[j]
        initial=execute(final,unpack(files['program.bin']),ops,True)
        return bytes(initial).hex()+'|'+','.join(map(str,perm))+'|'+','.join(map(str,masks))+'|'+','.join(map(str,export))+'|'+','.join(str(k)+':'+ops[k] for k in opcodes)
    raise ValueError('No VM semantics match')

def field_mirrors(head, files):
    import math, itertools, sympy
    d=json.loads(files['bench.json']); m=json.loads(files['mirrors.json'])
    lo,hi=d['prime_interval']; tests=d['register_tests']
    candidates=[p for p in range(lo,hi+1) if p>1 and all(p%k for k in range(2,math.isqrt(p)+1))
        and sum((a*b+c-r)%p==0 for a,b,c,r in tests)>=len(tests)-d['register_faults']]
    assert len(candidates)==1
    p=candidates[0]; tags=d['tag_calibration']; affine=set()
    for (x,y),(u,v) in itertools.combinations(tags,2):
        if x==u:continue
        gain=(v-y)*pow(u-x,-1,p)%p; bias=(y-gain*x)%p
        if gain and sum((gain*a+bias)%p==b for a,b in tags)>=len(tags)-d['tag_faults']:
            affine.add((gain,bias))
    assert len(affine)==1
    gain,bias=affine.pop()
    rows=[((r['tag']-bias)*pow(gain,-1,p)%p,r['pair']) for r in m['rows']]
    def decode(points,degree,errors):
        for e in range(errors+1):
            n=degree+1+2*e
            mat=[]
            for x,y in points:
                powers=[pow(x,j,p) for j in range(degree+e+1)]
                mat.append(powers+[-y*pow(x,j,p)%p for j in range(e)]+[y*pow(x,e,p)%p])
            sol=modsolve(mat,n,p)
            if sol is None:continue
            q=sol[:degree+e+1]; loc=sol[degree+e+1:]+[1]
            out=[0]*(degree+1)
            for j in range(degree,-1,-1):
                out[j]=q[j+e]
                for k in range(e+1):q[j+k]=(q[j+k]-out[j]*loc[k])%p
            if any(q):continue
            if sum(sum(c*pow(x,j,p) for j,c in enumerate(out))%p!=y for x,y in points)<=errors:return out
        raise ValueError('Polynomial decode failed')
    degree=m['degree']; errors=m['corrupted_pairs']
    S=decode([(x,sum(pair)%p) for x,pair in rows],degree,errors)
    P=decode([(x,pair[0]*pair[1]%p) for x,pair in rows],2*degree,errors)
    disc=[0]*(2*degree+1)
    for i,a in enumerate(S):
        for j,b in enumerate(S):disc[i+j]=(disc[i+j]+a*b)%p
    disc=[(a-4*b)%p for a,b in zip(disc,P)]
    roots=sympy.sqrt_mod(disc[-1],p,all_roots=True)
    assert roots
    root=[0]*(degree+1);root[-1]=int(roots[0])
    for k in range(degree-1,-1,-1):
        cross=sum(root[i]*root[degree+k-i] for i in range(k+1,degree) if k<degree+k-i<=degree)
        root[k]=(disc[degree+k]-cross)*pow(2*root[-1],-1,p)%p
    f=[(a+b)*pow(2,-1,p)%p for a,b in zip(S,root)]
    g=[(a-b)*pow(2,-1,p)%p for a,b in zip(S,root)]
    bad=[]
    for x,pair in rows:
        vals=sorted(sum(c*pow(x,j,p) for j,c in enumerate(poly))%p for poly in (f,g))
        if vals!=sorted(pair):bad.append(x)
    assert len(bad)==errors
    f,g=sorted((f,g))
    return '|'.join([f'{p},{gain},{bias}',','.join(map(str,f)),','.join(map(str,g)),','.join(map(str,sorted(bad)))])


def state_bus(head, files):
    d=json.loads(files['observations.json'])
    table={(s,o):(i,t) for s,i,o,t in d['probes']}
    state=0;out=''
    for symbol in d['target']:
        i,state=table[state,symbol];out+=str(i)
    assert hashlib.sha256(out.encode()).hexdigest()==d['answer_sha256']
    return out

def rational_refraction(head, files):
    import sympy as s
    d=json.loads(files['fractional.json'])
    p=d['prime']; a=d['numerator_degree']; b=d['denominator_degree']; e=d['faults']
    rows=[]
    for x,y in d['rows']:
        rows.append([pow(x,j,p) for j in range(a+e+1)]+
                    [-y*pow(x,j,p)%p for j in range(b+e)]+[y*pow(x,b+e,p)%p])
    sol=modsolve(rows,a+e+1+b+e,p)
    assert sol is not None
    x=s.Symbol('x')
    q=s.Poly.from_list(list(reversed(sol[:a+e+1])),x,modulus=p)
    r=s.Poly.from_list(list(reversed(sol[a+e+1:]+[1])),x,modulus=p)
    common=s.gcd(q,r); q=q.exquo(common);r=r.exquo(common)
    scale=pow(int(r.LC())%p,-1,p)
    q=q.mul_ground(scale);r=r.mul_ground(scale)
    assert q.degree()==a and r.degree()==b
    bad=sorted(x for x,y in d['rows'] if (int(q.eval(x))-y*int(r.eval(x)))%p)
    assert len(bad)==e
    def coeff(poly):return [int(v)%p for v in reversed(poly.all_coeffs())]
    return '|'.join(','.join(map(str,v)) for v in (coeff(q),coeff(r),bad))

def postfix_scriptorium(head, files):
    import itertools
    d=json.loads(files['experiments.json'])
    names=['ADD','SUB','MUL','XOR','ROL','MIX']
    def evaluate(expr,ops):
        stack=[]
        for t in expr:
            if isinstance(t,int):stack.append(t);continue
            b=stack.pop();a=stack.pop();op=ops[t]
            if op=='ADD':v=a+b
            elif op=='SUB':v=a-b
            elif op=='MUL':v=a*b
            elif op=='XOR':v=a^b
            elif op=='ROL':v=(a<<(b%8))|(a>>((-b)%8))
            else:v=3*a+5*b
            stack.append(v&255)
        assert len(stack)==1
        return stack[0]
    tags=sorted(d['operators'])
    for perm in itertools.permutations(names):
        ops=dict(zip(tags,perm))
        if sum(evaluate(t['expression'],ops)!=t['result'] for t in d['calibration'])!=d['faults']:continue
        raw=bytes(evaluate(e,ops) for e in d['program'])
        if zlib.crc32(raw)==d['crc32']:
            return raw.decode()+'|'+','.join(t+':'+ops[t] for t in tags)
    raise ValueError('No postfix mapping')

def coupled_placement(head, files):
    import subprocess
    result=subprocess.run(['node',str(ROOT/'.ashen_placement.cjs')],input=files['placement.json'],capture_output=True,check=True)
    assignment,cost,count=json.loads(result.stdout)
    assert count==1
    return ','.join(map(str,assignment))+'|'+str(cost)


def stripe_morgue(head, files):
    import itertools
    d=json.loads(files['rack-card.json']);p=d['field'];degree=d['degree']
    groups=collections.defaultdict(list)
    for name,buf in files.items():
        if not name.startswith('shards/'):continue
        groups[buf[:10]].append((buf[10],list(struct.unpack('>20H',buf[11:])),Path(name).stem))
    chunks={};bad=[]
    for tag,rows in groups.items():
        for subset in itertools.combinations(rows,degree+1):
            xs=[r[0] for r in subset];basis=[]
            for i,x in enumerate(xs):
                poly=[1];den=1
                for j,y in enumerate(xs):
                    if i==j:continue
                    nxt=[0]*(len(poly)+1)
                    for k,v in enumerate(poly):nxt[k]=(nxt[k]-y*v)%p;nxt[k+1]=(nxt[k+1]+v)%p
                    poly=nxt;den=den*(x-y)%p
                basis.append([v*pow(den,-1,p)%p for v in poly])
            coeff=[[sum(basis[i][k]*subset[i][1][j] for i in range(degree+1))%p
                    for j in range(20)] for k in range(degree+1)]
            wrong=[name for x,vals,name in rows if any(
                sum(coeff[k][j]*pow(x,k,p) for k in range(degree+1))%p!=vals[j] for j in range(20))]
            if len(wrong)==d['corrupt_per_group']:break
        else:raise ValueError('Stripe decode failed')
        raw=bytes(v for row in coeff for v in row)
        index=raw[0];size=raw[1];end=2+size
        assert zlib.crc32(raw[:end])==int.from_bytes(raw[end:end+4],'big') and not any(raw[end+4:])
        chunks[index]=raw[2:end].decode('ascii');bad.extend(wrong)
    return ''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad))

def blackout_timetable(head, files):
    gates=json.loads(files['gate-experiments.json']);d=json.loads(files['network.json'])
    schedules={}
    for g in gates['gates']:
        opts=[]
        for p in range(gates['period_range'][0],gates['period_range'][1]+1):
            for a in range(p):
                for span in range(1,p):
                    err=sum(int((t-a)%p<span)!=v for t,v in g['observations'])
                    opts.append((err,p,a,span))
        opts.sort();best=opts[0]
        assert opts[1][0]>best[0]
        schedules[g['gate']]=best[1:]
    adj=collections.defaultdict(list)
    for edge in d['edges']:adj[edge[1]].append(edge)
    first,last=d['nodes'][0],d['nodes'][-1];cp1,cp2=d['checkpoints']
    best=None
    def search(node,t,en,risk,color,visited,voucher,cost,path):
        nonlocal best
        if t>d['deadline'] or en>d['energy'] or risk>d['risk'] or (best and cost>best[0]):return
        if node==last:
            if cp1 in path and cp2 in path and visited==15 and voucher:
                key=(cost,t,tuple(path),voucher)
                if best is None or key<best:best=key
            return
        for eid,src,dst,toll,dur,e,r,c,gate in adj[node]:
            p,a,span=schedules[gate]
            depart=t
            while (depart-a)%p>=span:depart+=1
            fee=d['change_fee'] if color is not None and color!=c else 0
            colorbit=1<<c
            search(dst,depart+dur,en+e,risk+r,c,visited|colorbit,voucher,cost+fee+toll,path+[dst])
            if cp1 in path and not voucher and c==d['permit_color']:
                search(dst,depart+dur,en+e,risk+r,c,visited|colorbit,eid,cost+fee+max(0,toll-d['permit_discount']),path+[dst])
    search(first,0,0,0,None,0,None,0,[first])
    assert best is not None
    cost,t,path,voucher=best
    return ';'.join(f"{g}:{','.join(map(str,schedules[g]))}" for g in sorted(schedules))+'|' + '>'.join(path)+f'|{voucher}|{cost}|{t}'

def state_echo(head, files):
    d=json.loads(files['compound-traces.json']); rec=json.loads(files['recording.json'])
    states=d['states']; alphabet=d['input_symbols']; traces=d['traces']
    emit={}
    for t in traces:
        key=t['start'],t['inputs'][0]
        if key in emit:assert emit[key]==t['outputs'][0]
        emit[key]=t['outputs'][0]
    assert len(emit)==len(states)*len(alphabet)
    trans={}
    for st in states:
        for ch in alphabet:
            relevant=[t for t in traces if t['start']==st and t['inputs'][0]==ch]
            scores=[]
            for nxt in states:
                score=sum((emit[nxt,t['inputs'][1]]==t['outputs'][1]) if len(t['inputs'])>1 else nxt==t['end'] for t in relevant)
                scores.append((score,nxt))
            scores.sort(reverse=True);assert scores[0][0]>scores[1][0]
            trans[st,ch]=scores[0][1]
    st=rec['initial'];out=''
    for byte in rec['encoded']:
        ch=next(c for c in alphabet if emit[st,c]==byte)
        out+=ch;st=trans[st,ch]
    assert st==rec['terminal'] and zlib.crc32(out.encode())==rec['crc32']
    table='\n'.join(f'{s},{c},{emit[s,c]},{trans[s,c]}' for s in states for c in alphabet)
    return out+'|'+hashlib.sha256(table.encode()).hexdigest()

def violet_transit(head, files):
    d=json.loads(files['network.json']);adj=collections.defaultdict(list)
    for e in d['edges']:adj[e[1]].append(e)
    start,end=d['nodes'][0],d['nodes'][-1]; cp1,cp2=d['checkpoints']
    best=None; memo={}
    def walk(node,t,en,risk,color,mask,stage,voucher,cost,path):
        nonlocal best
        if t>d['deadline'] or en>d['energy'] or risk>d['risk'] or (best and cost>best[0]):return
        key=(node,t,en,risk,color,mask,stage,voucher)
        val=(cost,tuple(path))
        if key in memo and memo[key]<=val:return
        memo[key]=val
        if node==end:
            if stage==2 and mask==15 and voucher:
                sol=(cost,t,tuple(path),voucher)
                if best is None or sol<best:best=sol
            return
        for eid,src,dst,toll,dur,e,r,c,p,a,span in adj[node]:
            depart=t
            while (depart-a)%p>=span:depart+=1
            ns=1 if stage==0 and dst==cp1 else 2 if stage==1 and dst==cp2 else stage
            fee=d['change_fee'] if color is not None and color!=c else 0
            args=(dst,depart+dur,en+e,risk+r,c,mask|(1<<c),ns)
            walk(*args,voucher,cost+fee+toll,path+[dst])
            if stage>=1 and voucher is None and c==d['permit_color']:
                walk(*args,eid,cost+fee+max(0,toll-d['permit_discount']),path+[dst])
    walk(start,0,0,0,None,0,0,None,0,[start])
    assert best
    cost,t,path,voucher=best
    return '>'.join(path)+f'|{voucher}|{cost}|{t}'

def interaction_ghost(head, files):
    import numpy as np, itertools, random
    d=json.loads(files['samples.json']);rows=d['rows']
    x=np.array([r['features'] for r in rows]); y=np.array([r['output'] for r in rows])
    rng=random.Random(9)
    for a,b in itertools.combinations(range(d['features']),2):
        mat=np.c_[np.ones(len(x),dtype=int),x,x[:,a]*x[:,b]]
        for _ in range(500):
            idx=rng.sample(range(len(x)),8)
            try:c=np.rint(np.linalg.solve(mat[idx],y[idx])).astype(int)
            except np.linalg.LinAlgError:continue
            if not c[-1] or max(abs(c))>d['bound']:continue
            bad=np.flatnonzero(mat@c!=y)
            if len(bad)==d['corrupt_rows']:
                return f'{a},{b}|'+','.join(map(str,c))+'|'+','.join(sorted(rows[i]['id'] for i in bad))
    raise ValueError('No interaction model')

def copper_ledger(head, files):
    b=json.loads(files['balances.json']);c=json.loads(files['clearing.json']);m=json.loads(files['merchant.json'])
    offsets=collections.defaultdict(list)
    for t in c['clock_calibration']:offsets[t['terminal']].append(t['raw']-t['trusted'])
    offset={k:collections.Counter(v).most_common(1)[0][0] for k,v in offsets.items()}
    def unique(rows):return list({r['id']:r for r in rows}.values())
    def convert(amount,rate):
        n,d=c['rates'][rate];return (2*n*amount+d)//(2*d)
    payments=unique(m['events']); credits=unique(c['credits'])
    pg=collections.defaultdict(list);cg=collections.defaultdict(list)
    for r in payments:pg[r['terminal'],r['auth'],r['rate'],convert(r['minor'],r['rate'])].append(r)
    for r in credits:cg[r['terminal'],r['auth'],r['rate'],r['settled_minor']].append(r)
    balance=b['opening'].copy();dest={}; byid={r['id']:r for r in payments}
    for k,ps in pg.items():
        cs=sorted(cg[k],key=lambda r:(r['raw_time']-offset[r['terminal']],r['id']))
        ps=sorted(ps,key=lambda r:(r['time'],r['id']))
        assert len(ps)==len(cs)
        for p,cr in zip(ps,cs):
            assert cr['raw_time']-offset[cr['terminal']]-p['time'] in (0,1)
            dest[p['id']]=cr['destination']
            balance[p['source']]-=p['minor'];balance[cr['destination']]+=cr['settled_minor']
    for r in unique(m['refunds']):
        p=byid[r['payment']];balance[p['source']]+=r['minor']
        balance[dest[p['id']]]-=convert(r['minor'],p['rate'])
    diff=[(k,v-balance[k]) for k,v in sorted(b['reported_close'].items()) if v!=balance[k]]
    assert len(diff)==11
    return ','.join(f'{k}:{v}' for k,v in diff)

def masked_parity(head, files):
    d=json.loads(files['observations.json']); probes=d['probes'];mapping=[]
    for j in range(7):
        counts=collections.Counter()
        for orig,enc in probes:
            for k,v in enumerate(orig):counts[k,enc[j]^v]+=1
        mapping.append(counts.most_common(1)[0][0])
    assert len({k for k,m in mapping})==7
    out=[]
    for row in d['target']:
        plain=[0]*7
        for v,(k,mask) in zip(row,mapping):
            if v is not None:plain[k]=v^mask
            else:missing=k
        plain[missing]=__import__('functools').reduce(int.__xor__,plain,0)
        out.extend(plain[:6])
    answer=bytes(out).decode('ascii')
    assert hashlib.sha256(answer.encode()).hexdigest()==d['answer_sha256']
    return answer

def black_pendulum(head, files):
    import numpy as np
    d=json.loads(files['sensor.json'])
    xl,xh=d['initial_x_bounds'];vl,vh=d['initial_v_bounds'];dl,dh=d['divisors']
    x0,v0=np.meshgrid(np.arange(xl,xh+1),np.arange(vl,vh+1),indexing='ij')
    x0=x0.ravel();v0=v0.ravel(); readings=d['readings']
    for div in range(dl,dh+1):
        x=x0.copy();v=v0.copy()
        for impulse in d['impulses']:
            v=v+impulse-np.floor_divide(x,div);x=x+v
        idx=np.flatnonzero(x==d['final_position'])
        if not len(idx):continue
        xx=x0[idx].copy();vv=v0[idx].copy();history=[]
        for impulse in d['impulses']:
            vv=vv+impulse-np.floor_divide(xx,div);xx=xx+vv;history.append(xx.copy())
        for shift in range(d['clock_shifts'][0],d['clock_shifts'][1]+1):
            ticks=[r['tick']+shift for r in readings]
            if min(ticks)<0 or max(ticks)>=len(history):continue
            for gain in d['gain_options']:
                for j in range(len(idx)):
                    residual=[r['sensor']-gain*int(history[t][j]) for r,t in zip(readings,ticks)]
                    bias,count=collections.Counter(residual).most_common(1)[0]
                    if count==len(readings)-d['corrupt_count'] and d['bias_bounds'][0]<=bias<=d['bias_bounds'][1]:
                        bad=sorted(r['tick'] for r,z in zip(readings,residual) if z!=bias)
                        return ','.join(map(str,(int(x0[idx[j]]),int(v0[idx[j]]),div,int(v[idx[j]]),shift,gain,bias)))+'|'+','.join(map(str,bad))
    raise ValueError('No pendulum solution')

def balanced_severance(head, files):
    import itertools
    d=json.loads(files['partition.json']);n=d['vertices']
    quotas=[(sum(1<<i for i in q['vertices']),q['left_count']) for q in d['quotas']]
    edges=[(1<<a,1<<b,w) for a,b,w in d['edges']]
    best=None
    for rest in itertools.combinations(range(1,n),d['left_size']-1):
        left=(0,*rest);mask=sum(1<<i for i in left)
        if any((mask&q).bit_count()!=v for q,v in quotas):continue
        cost=sum(w for a,b,w in edges if bool(mask&a)!=bool(mask&b))
        candidate=cost,left
        if best is None or candidate<best:best=candidate
    return str(best[0])+'|'+','.join(map(str,best[1]))

def redundant_delta(head, files):
    import itertools
    d=json.loads(files['observations.json']);groups=collections.defaultdict(list)
    for seq,key,prev,stored,crc in d['rows']:groups[seq].append((key,prev,stored,crc))
    out=''
    for seq,rows in sorted(groups.items()):
        found=set()
        for key,prev,stored,crc in rows[:1]:
            # The stored representation is shared across the replicas.
            choices=[set(r[2][i] for r in rows) for i in range(8)]
            for candidate in itertools.product(*choices):
                last=prev;plain=[]
                for v in candidate:
                    last=v^last^key;plain.append(last)
                if zlib.crc32(bytes(plain))==crc:
                    found.add(bytes(plain))
        assert len(found)==1
        out+=found.pop().decode('ascii')
    assert hashlib.sha256(out.encode()).hexdigest()==d['answer_sha256']
    return out

def ghost_sensors(head, files):
    import numpy as np, random
    d=json.loads(files['calibration.json']);a=json.loads(files['instrument-a.json']);b=json.loads(files['instrument-b.json'])
    pairs=d['feature_pairs']
    perm=[max(range(8),key=lambda j:sum(t['canonical'][j]==t['sensor_b'][i] for t in pairs)) for i in range(8)]
    assert len(set(perm))==8
    cal=d['gain_calibration'];q=d['quantum']
    gains=[(sum(((g*t['level']+bias)//q)*q!=t['reading'] for t in cal),g,bias)
           for g in d['gain_options'] for bias in range(d['bias_bounds'][0],d['bias_bounds'][1]+1)]
    errors,g,bias=min(gains);assert errors==d['gain_faults']
    ar=a['rows'];br=b['rows']
    X=np.array([[1,*r['features']] for r in ar]);Y=np.array([r['reading'] for r in ar])
    BX=np.array([[1,*[r['features'][perm.index(j)] for j in range(8)]] for r in br])
    BY=np.array([r['reading'] for r in br]);rng=random.Random(182)
    for _ in range(30000):
        idx=rng.sample(range(len(ar)),9)
        try:c=np.rint(np.linalg.solve(X[idx],Y[idx])).astype(int)
        except np.linalg.LinAlgError:continue
        if max(abs(c))>27:continue
        bad_a=np.flatnonzero(X@c!=Y)
        if len(bad_a)!=a['bad_count']:continue
        bad_b=np.flatnonzero(((g*(BX@c)+bias)//q)*q!=BY)
        if len(bad_b)!=b['bad_count']:continue
        bad=sorted([ar[i]['id'] for i in bad_a]+[br[i]['id'] for i in bad_b])
        return ','.join(map(str,c))+'|'+','.join(map(str,perm))+f'|{g},{bias}|'+','.join(bad)
    raise ValueError('No genuine model')

def drifted_clocks(head, files):
    from fractions import Fraction as F
    d=json.loads(files['observations.json']);groups=collections.defaultdict(list)
    for ch,x,y in d['tie_points']:groups[ch].append((x,y))
    def fit(points):
        c=[F(0)]*3
        for i,(x,y) in enumerate(points):
            (u,_),(v,_)=points[:i]+points[i+1:]
            scale=F(y,(x-u)*(x-v))
            c[0]+=scale*u*v;c[1]-=scale*(u+v);c[2]+=scale
        return c
    polys={}
    for ch,pts in groups.items():
        best=None
        for trip in __import__('itertools').combinations(pts,3):
            c=fit(list(trip))
            if c[2]<=0 or any(v.denominator!=1 for v in c):continue
            score=sum(c[0]+c[1]*x+c[2]*x*x==y for x,y in pts)
            if best is None or score>best[0]:best=score,c
        assert best;polys[ch]=list(map(int,best[1]))
    out=[]
    for ch,y in d['targets']:
        c,b,a=polys[ch]
        root=next(x for x in range(100000) if c+b*x+a*x*x==y)
        out.append(root)
    ans=','.join(map(str,out))
    assert hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']
    return ans

def directory_rollback(head, files):
    d=json.loads(files['observations.json'])
    state={k:bytearray.fromhex(v) for k,v in d['initial'].items()}; snapshots={}
    for _,op,*args in sorted(d['journal']):
        if op=='checkpoint':snapshots[args[0]]={k:bytearray(v) for k,v in state.items()}
        elif op=='rollback':state={k:bytearray(v) for k,v in snapshots[args[0]].items()}
        elif op=='rename':state[args[1]]=state.pop(args[0])
        elif op=='xor':
            name,offset,h=args
            for i,v in enumerate(bytes.fromhex(h)):state[name][offset+i]^=v
        else:raise ValueError(op)
    answer=state[d['target']].hex()
    assert hashlib.sha256(answer.encode()).hexdigest()==d['answer_sha256']
    return answer

def polyform_foundry(head, files):
    d=json.loads(files['foundry.json']);w,h=d['width'],d['height']
    board={(x,y) for x in range(w) for y in range(h)}-set(map(tuple,d['holes']))
    anchors={k:tuple(v) for k,v in d['anchors'].items()};options={}
    for name,cells in d['pieces'].items():
        forms=set()
        for flip in (1,-1):
            for rot in range(4):
                shape=[]
                for x,y in cells:
                    x*=flip
                    for _ in range(rot):x,y=-y,x
                    shape.append((x,y))
                mx=min(x for x,y in shape);my=min(y for x,y in shape)
                forms.add(tuple(sorted((x-mx,y-my) for x,y in shape)))
        opts=set();ax,ay=anchors[name]
        for shape in forms:
            for x,y in shape:
                placed=frozenset((u+ax-x,v+ay-y) for u,v in shape)
                if placed<=board:opts.add(placed)
        options[name]=opts
    def search(remaining,free,chosen):
        if not remaining:return chosen if not free else None
        opts={k:[v for v in options[k] if v<=free] for k in remaining}
        k=min(opts,key=lambda k:len(opts[k]))
        for v in opts[k]:
            answer=search(remaining-{k},free-v,{**chosen,k:v})
            if answer:return answer
        return None
    result=search(set(options),board,{})
    assert result
    return '|'.join(k+':'+','.join(f'{x}.{y}' for x,y in sorted(result[k],key=lambda p:(p[1],p[0]))) for k in sorted(result))

def residue_chronicle(head, files):
    import itertools,random
    d=json.loads(files['captures.json']);cal=json.loads(files['channel-calibration.json'])
    caps={r['channel']:r['captured'] for r in d['records']};rows=[]
    for ch in cal['channels']:
        p=ch['modulus'];tests=ch['test_vectors'];opts=set()
        for (x,y),(u,v) in itertools.combinations(tests,2):
            if (u-x)%p==0:continue
            g=(v-y)*pow(u-x,-1,p)%p;b=(y-g*x)%p
            if g and sum((g*x+b)%p==y for x,y in tests)>=len(tests)-cal['faults_per_channel']:
                opts.add((g,b))
        assert len(opts)==1
        g,b=opts.pop();rows.append((ch['channel'],p,(caps[ch['channel']]-b)*pow(g,-1,p)%p))
    rng=random.Random(12)
    for _ in range(10000):
        x=0;mod=1
        for _,p,v in rng.sample(rows,16):
            x+=mod*((v-x)*pow(mod,-1,p)%p);mod*=p
        if x>=1<<d['bit_limit']:continue
        bad=sorted(ch for ch,p,v in rows if x%p!=v)
        if len(bad)==d['faults'] and hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==d['sha256']:
            return str(x)+'|'+','.join(bad)
    raise ValueError('CRT recovery failed')

def composite_register(head, files):
    import random
    d=json.loads(files['observations.json']);p=d['p'];probes=d['probes'];n=len(probes[0][0])+1
    rng=random.Random(23);matrix=[]
    for j in range(n-1):
        for _ in range(1000):
            sample=rng.sample(probes,n)
            c=modsolve([[1,*x,y[j]] for x,y in sample],n,p)
            if c and sum((c[0]+sum(a*b for a,b in zip(c[1:],x)))%p!=y[j] for x,y in probes)<=5:
                matrix.append(c);break
        else:raise ValueError('No affine row')
    out=[]
    for row in d['target']:
        rhs=[[(v%p) for v in c[1:]]+[(y-c[0])%p] for c,y in zip(matrix,row)]
        out.extend(modsolve(rhs,n-1,p))
    while out and out[-1]==0:out.pop()
    ans=bytes(out).decode('ascii')
    assert hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']
    return ans

def binary_lattice(head, files):
    import random
    d=json.loads(files['binary-calibration.json']);n=d['width'];rng=random.Random(17)
    def solve(rows):
        basis={}
        for x,y in rows:
            v=x|(y<<(n+1))
            while v&((1<<(n+1))-1):
                k=(v&-v).bit_length()-1
                if k not in basis:basis[k]=v;break
                v^=basis[k]
            else:
                if v:return None
        if len(basis)!=n+1:return None
        ans=0
        for k in sorted(basis,reverse=True):
            if ((basis[k]>>(n+1))&1)^((basis[k]&ans).bit_count()&1):ans|=1<<k
        return ans
    masks=[]
    for j in range(n):
        rows=[(x|(1<<n),(y>>j)&1) for x,y in d['traces']]
        for _ in range(3000):
            v=solve(rng.sample(rows,n+1))
            if v is not None and sum(((v&x).bit_count()&1)!=y for x,y in rows)<=d['max_faults_per_output_bit']:
                masks.append(v);break
        else:raise ValueError('Binary consensus failed')
    linear=[v&((1<<n)-1) for v in masks];bias=sum((v>>n)<<j for j,v in enumerate(masks))
    def inverse(y):
        basis={}
        for j in range(n):
            x,b=linear[j],(y>>j)&1
            while x:
                k=(x&-x).bit_length()-1
                if k not in basis:basis[k]=(x,b);break
                u,v=basis[k];x^=u;b^=v
        ans=0
        for k in sorted(basis,reverse=True):
            x,b=basis[k]
            if b^((x&ans).bit_count()&1):ans|=1<<k
        return ans
    return ','.join(f'{inverse(y^bias):05x}' for y in d['capture'])

def mosaic_salt(head, files):
    import numpy as np
    d=json.loads(files['mural-card.json']);n=d['size'];tiles={}
    for name,buf in files.items():
        if not name.startswith('tiles/'):continue
        _,_,_,pixels=buf.split(b'\n',3)
        tiles[Path(name).stem]=np.frombuffer(pixels,dtype=np.uint8).reshape(24,24,3).astype(int)
    variants={}
    for name,img in tiles.items():
        for k in range(4):
            a=np.rot90(img,-k)
            edges=[a[0,1:-1],a[1:-1,-1],a[-1,-2:0:-1],a[-2:0:-1,0]]
            variants[name,k]=(edges,tuple(bool(np.max(e)<=6) for e in edges))
    compat={}
    for key,(edges,dark) in variants.items():
        for side in (1,2):
            compat[key,side]=set(t for t,(ee,dd) in variants.items() if t[0]!=key[0] and
                not dark[side] and not dd[(side+2)%4] and
                np.abs(edges[side]-ee[(side+2)%4][::-1]).sum()<=d['threshold'])
    placed=[];used=set()
    def search(pos):
        if pos==n*n:return True
        y,x=divmod(pos,n);opts=set(variants)
        if pos==0:opts={k for k in opts if k[0]==d['anchor']}
        if x:opts &= compat[placed[-1],1]
        if y:opts &= compat[placed[pos-n],2]
        for k in sorted(opts):
            if k[0] in used or variants[k][1]!=(y==0,x==n-1,y==n-1,x==0):continue
            used.add(k[0]);placed.append(k)
            if search(pos+1):return True
            placed.pop();used.remove(k[0])
        return False
    assert search(0)
    return ','.join(f'{name}:{k}' for name,k in placed)

def prism_matrix(head, files):
    import random
    d=json.loads(files['calibration.json']);cap=json.loads(files['capture.json']);p=d['modulus']
    perm=[max(range(6),key=lambda k:sum(r['canonical'][k]==r['exported'][j] for r in d['channel_labels'])) for j in range(6)]
    assert len(set(perm))==6
    def canon(v):
        out=[0]*6
        for j,k in enumerate(perm):out[k]=v[j]
        return out
    samples=[(r['stimulus'],canon(r['exported']),r['id']) for r in d['samples']]
    rng=random.Random(33)
    for _ in range(5000):
        sample=rng.sample(samples,7)
        cols=[modsolve([[1,*x,y[j]] for x,y,_ in sample],7,p) for j in range(6)]
        if any(c is None for c in cols):continue
        def enc(x):return [(c[0]+sum(a*b for a,b in zip(c[1:],x)))%p for c in cols]
        bad=sorted(id for x,y,id in samples if enc(x)!=y)
        if len(bad)==d['sample_faults']:break
    else:raise ValueError('No prism map')
    feedback=cap['initial_feedback'];out=[]
    for block in cap['blocks']:
        y=canon(block)
        mat=[c[1:]+[(v-c[0])%p] for c,v in zip(cols,y)]
        x=modsolve(mat,6,p)
        out.extend((a-b)%p for a,b in zip(x,feedback));feedback=y
    while out and out[-1]==0:out.pop()
    msg=''.join(cap['alphabet'][i] for i in out)
    assert zlib.crc32(msg.encode())==cap['crc32']
    return msg+'|'+','.join(bad)

def quiet_carrier(head, files):
    import numpy as np
    from scipy.signal import correlate
    d=json.loads(files['receiver.json'])
    signal=np.frombuffer(files['capture.i16'],dtype='<i2').astype(float)
    sync=list(map(int,d['sync']));codes=[np.array(c) for c in d['chip_candidates']]
    def repeats(count,base,period):
        return np.full(count,base,dtype=int)+(np.arange(1,count+1)%period==0)
    candidates=[]
    for base in d['base_candidates']:
        for period in d['extra_period_candidates']:
            rep=repeats(len(sync)*31,base,period)
            for ci,code in enumerate(codes):
                template=np.repeat(np.concatenate([code*(1 if b else -1) for b in sync]),rep)
                corr=correlate(signal,template,mode='valid',method='fft')
                lo,hi=d['start_interval']
                for start in np.argsort(abs(corr[lo:hi]))[-4:]+lo:
                    candidates.append((abs(corr[start]),int(start),base,period,ci,1 if corr[start]>0 else -1))
    for _,start,base,period,ci,pol in sorted(candidates,reverse=True):
        count=len(sync)+d['payload_bytes']*2*7
        rep=repeats(count*31,base,period)
        bounds=np.r_[start,start+np.cumsum(rep)]
        if bounds[-1]>len(signal):continue
        sums=np.r_[0,np.cumsum(signal)]
        chip=(sums[bounds[1:]]-sums[bounds[:-1]]).reshape(count,31)
        bits=(chip@codes[ci]*pol>0).astype(int)
        if list(bits[:len(sync)])!=sync:continue
        words=bits[len(sync):].reshape(7,-1).T
        nib=[]
        for word in words:
            syndrome=0
            for j,bit in enumerate(word,1):
                if bit:syndrome^=j
            if syndrome:word[syndrome-1]^=1
            nib.append(sum(int(word[j])<<k for j,k in zip((2,4,5,6),(3,2,1,0))))
        raw=bytes((nib[i]<<4)|nib[i+1] for i in range(0,len(nib),2))
        if zlib.crc32(raw[:-4])!=int.from_bytes(raw[-4:],'big'):continue
        return raw[:-4].decode('ascii')
    raise ValueError('No CRC-valid carrier')

def circular_multiplication(head, files):
    d=json.loads(files['observations.json']);p=d['p'];n=17
    for sign in (-1,1):
        rows=[]
        for x,y in d['probes']:
            for i in range(n):rows.append([x[(i+sign*j)%n] for j in range(n)]+[y[i]])
        kernel=modsolve(rows,n,p)
        if kernel is None:continue
        out=[]
        for y in d['target']:
            mat=[[sum(kernel[j] for j in range(n) if (i+sign*j)%n==k)%p for k in range(n)]+[y[i]] for i in range(n)]
            out.extend(modsolve(mat,n,p))
        while out and out[-1]==0:out.pop()
        try:msg=bytes(out).decode('ascii')
        except (ValueError,UnicodeDecodeError):continue
        if hashlib.sha256(msg.encode()).hexdigest()==d['answer_sha256']:return msg
    raise ValueError('No convolution')

def rotated_bit_bus(head, files):
    d=json.loads(files['observations.json']);mapping=[]
    for j in range(32):
        options=[(sum((((x>>k)^(y>>j))&1)==b for x,y in d['probes']),k,b)
                 for k in range(32) for b in (0,1)]
        _,k,b=max(options);mapping.append((k,b))
    assert len({k for k,b in mapping})==32
    out=b''.join(sum((((y>>j)&1)^b)<<k for j,(k,b) in enumerate(mapping)).to_bytes(4,'little') for y in d['target'])
    msg=out.rstrip(b'\0').decode('ascii')
    assert hashlib.sha256(msg.encode()).hexdigest()==d['answer_sha256']
    return msg

def sealed_cargo(head, files):
    from functools import lru_cache
    d=json.loads(files['cargo.json']);w=d['weights'];n=len(w)
    incompatible=[0]*n
    for a,b in d['incompatibilities']:incompatible[a]|=1<<b;incompatible[b]|=1<<a
    @lru_cache(None)
    def valid(mask):
        return sum(w[i] for i in range(n) if mask>>i&1)<=d['capacity'] and all(
            not (incompatible[i]&mask) for i in range(n) if mask>>i&1)
    @lru_cache(None)
    def solve(mask):
        if not mask:return ()
        first=mask&-mask;sub=mask;best=None
        while sub:
            if sub&first and valid(sub):
                group=tuple(i for i in range(n) if sub>>i&1)
                tail=solve(mask^sub);cand=(group,)+tail
                if best is None or (len(cand),cand)<(len(best),best):best=cand
            sub=(sub-1)&mask
        return best
    groups=solve((1<<n)-1)
    return str(len(groups))+'|'+ ';'.join(','.join(map(str,g)) for g in groups)

def twofold_inventory(head, files):
    d=json.loads(files['inventory.json']);items=d['items'];split=len(items)//2
    target=(d['total_mass'],d['total_flux'],*d['class_counts'])
    def subsets(part):
        for mask in range(1<<len(part)):
            mass=flux=0;counts=[0]*5
            for i,r in enumerate(part):
                if mask>>i&1:mass+=r['mass'];flux+=r['flux'];counts[r['class']]+=1
            if all(a<=b for a,b in zip(counts,d['class_counts'])):
                yield (mass,flux,*counts),mask
    left=collections.defaultdict(list)
    for key,mask in subsets(items[:split]):left[key].append(mask)
    answers=[]
    for key,mask in subsets(items[split:]):
        other=tuple(a-b for a,b in zip(target,key))
        for m in left.get(other,[]):answers.append(m|(mask<<split))
    assert len(answers)==1
    return ','.join(sorted(r['id'] for i,r in enumerate(items) if answers[0]>>i&1))

def causal_order(head, files):
    import itertools
    d=json.loads(files['chronology.json']);n=len(d['events']);groups=d['groups']
    options={}
    for g in groups:
        members=sorted(g['members']);opts=[]
        for slots in itertools.combinations(range(n),4):
            if sum(slots)!=g['slot_sum']:continue
            for pos in itertools.permutations(slots):
                if sum((j+1)*v for j,v in enumerate(pos))==g['weighted']:
                    opts.append(dict(zip(members,pos)))
        options[members[0]]=opts
    edges=d['precedence']
    def search(pos,used):
        if len(pos)==n:
            msg=','.join(sorted(pos,key=pos.get))
            return msg if zlib.crc32(msg.encode())==d['order_crc32'] else None
        choices=[]
        for key,opts in options.items():
            if key in pos:continue
            valid=[]
            for o in opts:
                if used.intersection(o.values()):continue
                merged=pos|o
                if any(a in merged and b in merged and merged[a]>=merged[b] for a,b in edges):continue
                valid.append(o)
            choices.append(valid)
        for o in min(choices,key=len):
            ans=search(pos|o,used|set(o.values()))
            if ans:return ans
    ans=search({},set());assert ans
    return ans

def red_dispatch(head, files):
    import numpy as np
    from scipy.optimize import milp,Bounds,LinearConstraint
    d=json.loads(files['schedule.json']);jobs=d['jobs'];crews=d['crews'];opts=[]
    for c,crew in enumerate(crews):
        for i,a in enumerate(jobs):
            if d['fees'][c][i] is None:continue
            start=max(a['earliest'],crew['ready']+d['initial_travel'][c][i]);finish=start+a['duration']
            if finish>a['latest_finish']:continue
            for j,b in enumerate(jobs):
                if i==j or d['fees'][c][j] is None:continue
                st=max(b['earliest'],finish+d['transfer_time'][i][j]);end=st+b['duration']
                if end>b['latest_finish']:continue
                rig=(sum(1<<t for t in range(start,finish)) if a['equipment'] else 0)
                rig2=(sum(1<<t for t in range(st,end)) if b['equipment'] else 0)
                if rig&rig2:continue
                cost=d['fees'][c][i]+d['fees'][c][j]+d['transfer_fee'][i][j]+d['initial_travel'][c][i]*d['travel_charge']
                opts.append((c,i,j,rig|rig2,cost))
    ticks=max(o[3].bit_length() for o in opts);N=len(opts)
    mat=np.zeros((len(crews)+len(jobs)+ticks,N))
    for k,(c,i,j,rig,_) in enumerate(opts):
        mat[c,k]=mat[len(crews)+i,k]=mat[len(crews)+j,k]=1
        for t in range(ticks):
            if rig>>t&1:mat[len(crews)+len(jobs)+t,k]=1
    low=np.r_[np.ones(len(crews)+len(jobs)),np.zeros(ticks)]
    high=np.ones(len(low));costs=np.array([o[4] for o in opts])
    res=milp(costs,integrality=np.ones(N),bounds=Bounds(0,1),constraints=LinearConstraint(mat,low,high))
    assert res.success
    optimum=round(res.fun);ans=[];used=rig=spent=0
    by=collections.defaultdict(list)
    for o in opts:by[o[0]].append(o)
    def choose(c,used,rig,spent,chosen):
        if c==len(crews):return chosen if spent==optimum else None
        for _,i,j,r,v in sorted(by[c],key=lambda o:(o[1],o[2])):
            if used&((1<<i)|(1<<j)) or rig&r or spent+v>optimum:continue
            result=choose(c+1,used|1<<i|1<<j,rig|r,spent+v,chosen+[(i,j)])
            if result:return result
    ans=choose(0,0,0,0,[]);assert ans
    return '|'.join(f"{crews[c]['id']}:{jobs[i]['id']}>{jobs[j]['id']}" for c,(i,j) in enumerate(ans))+'|'+str(optimum)

def projection_calc(head, files):
    import numpy as np
    from scipy.optimize import milp,Bounds,LinearConstraint
    d=json.loads(files['projection.json']);ms=d['measurements'];n=36;m=len(ms)
    rows=[];lo=[];hi=[]
    for i,total in enumerate(d['row_totals']):
        v=np.zeros(n+m);v[i*6:i*6+6]=1;rows.append(v);lo.append(total);hi.append(total)
    for i,total in enumerate(d['column_totals']):
        v=np.zeros(n+m);v[i:n:6]=1;rows.append(v);lo.append(total);hi.append(total)
    for i,r in enumerate(ms):
        v=np.zeros(n+m);v[:n]=r['mask'];v[n+i]=-200
        rows.append(v);lo.append(-np.inf);hi.append(r['reading'])
        v=np.zeros(n+m);v[:n]=r['mask'];v[n+i]=200
        rows.append(v);lo.append(r['reading']);hi.append(np.inf)
    res=milp(np.r_[np.zeros(n),np.ones(m)],integrality=np.ones(n+m),
             bounds=Bounds(np.zeros(n+m),np.r_[np.full(n,3),np.ones(m)]),
             constraints=LinearConstraint(np.array(rows),lo,hi))
    assert res.success
    grid=np.rint(res.x[:n]).astype(int)
    bad=sorted(r['id'] for r in ms if sum(a*b for a,b in zip(grid,r['mask']))!=r['reading'])
    assert len(bad)==d['faults']
    return ''.join(map(str,grid))+'|'+','.join(bad)

def twelve_notices(head, files):
    d=json.loads(files['observations.json']);p=10007;cal=collections.defaultdict(list)
    for ch,t,y in d['calibration']:cal[ch].append((t,y))
    maps={}
    for ch,pts in cal.items():
        opts=[]
        for gain in range(2,8):
            for bias,count in collections.Counter((y-gain*t)%p for t,y in pts).items():
                opts.append((count,gain,bias))
        _,g,b=max(opts);maps[ch]=(g,b)
    events=collections.defaultdict(list)
    for ch,id,t in d['logs']:
        g,b=maps[ch];v=(t-b)*pow(g,-1,p)%p
        if 1000<=v<=4000:events[id].append(v)
    times={id:collections.Counter(v).most_common(1)[0][0] for id,v in events.items()}
    ans=','.join(sorted(times,key=times.get))
    assert hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']
    return ans

def triangular_function(head, files):
    import itertools
    d=json.loads(files['observations.json']);n=d['width'];probes=d['probes'];forms=[]
    for bit in range(n):
        pairs=list(itertools.combinations(range(bit),2)) if bit>=2 else [None]
        for pair in pairs:
            basis={};ok=True
            for x,y in probes:
                v=(1<<bit)|(x&((1<<bit)-1))
                out=((x^y)>>bit)&1
                if pair:out^=(x>>pair[0])&(x>>pair[1])&1
                while v:
                    k=(v&-v).bit_length()-1
                    if k not in basis:basis[k]=(v,out);break
                    u,b=basis[k];v^=u;out^=b
                else:
                    if out:ok=False;break
            if not ok:continue
            coeff=0
            for k in sorted(basis,reverse=True):
                v,b=basis[k]
                if b^((v&coeff).bit_count()&1):coeff|=1<<k
            forms.append((coeff,pair));break
        else:raise ValueError('No triangular bit')
    out=[]
    for y in d['target']:
        x=0
        for bit,(c,pair) in enumerate(forms):
            v=((y>>bit)&1)^((c>>bit)&1)^((x&c).bit_count()&1)
            if pair:v^=(x>>pair[0])&(x>>pair[1])&1
            x|=v<<bit
        out.append(x)
    msg=b''.join(x.to_bytes(3,'little') for x in out).rstrip(b'\0').decode('ascii')
    assert hashlib.sha256(msg.encode()).hexdigest()==d['answer_sha256']
    return msg

def network_projection(head, files):
    import numpy as np,random
    d=json.loads(files['network.json']);n=len(d['nodes'])
    perm=[max(range(n),key=lambda k:sum(x[k]==y[j] for x,y in d['label_calibration'])) for j in range(n)]
    assert len(set(perm))==n
    X=np.array([r['probe'] for r in d['probe_tests']]);Y=np.array([r['measured'] for r in d['probe_tests']])
    rng=random.Random(24);adj=[None]*n
    for j,k in enumerate(perm):
        for _ in range(3000):
            ix=rng.sample(range(len(X)),n)
            try:c=np.linalg.solve(X[ix],Y[ix,j])
            except np.linalg.LinAlgError:continue
            c=np.rint(c).astype(int)
            if not all(v in (0,1) for v in c) or c[k]:continue
            if sum(X@c!=Y[:,j])<=d['max_corrupt_per_channel']:
                adj[k]=c;break
        else:raise ValueError('No network row')
    assert all(adj[i][j]==adj[j][i] for i in range(n) for j in range(n))
    edges=[d['nodes'][i]+'>'+d['nodes'][j] for i in range(n) for j in range(i+1,n) if adj[i][j]]
    return ','.join(edges)+'|'+','.join(map(str,perm))

def anonymous_erasure(head, files):
    d=json.loads(files['observations.json']);p=d['p'];lanes=dict(d['lane_calibration'])
    groups=collections.defaultdict(list)
    for stripe,lane,value in d['packets']:groups[stripe].append((lanes[lane],value))
    out=[]
    for stripe,pts in sorted(groups.items()):
        c=modsolve([[pow(x,j,p) for j in range(6)]+[y] for x,y in pts],6,p)
        assert c is not None
        out.extend(c)
    msg=bytes(out).decode('ascii')
    assert hashlib.sha256(msg.encode()).hexdigest()==d['answer_sha256']
    return msg

def weighted_syntax(head, files):
    from functools import lru_cache
    d=json.loads(files['parse.json']);term=d['terminals'];rules=d['rules']
    @lru_cache(None)
    def parse(a,i,j):
        if j==i+1:return d['leaf_costs'][a][term[i]],f'{a}({term[i]})'
        best=None
        for parent,b,c,cost in rules:
            if parent!=a:continue
            for k in range(i+1,j):
                l=parse(b,i,k);r=parse(c,k,j)
                if l is None or r is None:continue
                v=(cost+l[0]+r[0],f'{a}({l[1]},{r[1]})')
                if best is None or v<best:best=v
        return best
    cost,tree=parse(d['root'],0,len(term))
    return f'{cost}|{tree}'

def hidden_dendrite(head, files):
    import statistics
    d=json.loads(files['echo-ranges.json']);groups=collections.defaultdict(list)
    for a,b,h in d['replicates']:groups[tuple(sorted((a,b)))].append(h)
    pairs=sorted((statistics.median(v),a,b) for (a,b),v in groups.items())
    clusters={a:{a} for a in d['leaves']};merges=[]
    for h,a,b in pairs:
        if clusters[a] is clusters[b]:continue
        joined=clusters[a]|clusters[b]
        for k in joined:clusters[k]=joined
        merges.append(str(h)+':'+','.join(sorted(joined)))
    assert len(merges)==len(d['leaves'])-1
    return ';'.join(merges)

def last_logbook(head, files):
    d=json.loads(files['headers.json']);offset={}
    for medium in ('amber','obsidian'):
        offset[medium]=collections.Counter(r['raw']-r['trusted'] for r in d['clock_calibration']
            if r['medium']==medium).most_common(1)[0][0]
    fragments={m:json.loads(files[m+'.json'])['fragments'] for m in offset}
    valid=collections.defaultdict(list)
    for h in d['headers']:
        halves=[[r['fragment'] for r in fragments[m] if abs(r['raw_time']-offset[m]-h['time'])<=2
                 and len(r['fragment'])==18] for m in ('amber','obsidian')]
        for a in halves[0]:
            for b in halves[1]:
                payload=a+b
                text=f"{h['id']}|{h['sequence']}|{h['time']}|{payload}|{h['parent']}"
                if hashlib.sha256(text.encode()).hexdigest()==h['digest']:
                    valid[h['digest']].append((h,payload))
    digest=d['terminal'];chain=[]
    for seq in range(d['records']-1,-1,-1):
        opts=valid[digest];assert len(opts)==1
        h,payload=opts[0];assert h['sequence']==seq
        chain.append((h['id'],payload));digest=h['parent']
    assert digest==d['genesis'];chain.reverse()
    return ','.join(id for id,p in chain)+'|'+hashlib.sha256(''.join(p for id,p in chain).encode()).hexdigest()

def column_cipher(head, files):
    import itertools
    d=json.loads(files['observations.json'])
    for perm in itertools.permutations(range(7)):
        sub={};rev={};ok=True
        for plain,cipher in d['probes']:
            for i,(a,b) in enumerate(zip(plain,cipher)):
                src=plain[(i//7)*7+perm[i%7]]
                if sub.get(src,b)!=b or rev.get(b,src)!=src:ok=False;break
                sub[src]=b;rev[b]=src
            if not ok:break
        if ok:
            target=d['target'];out=[]
            for i in range(0,len(target),7):
                block=['']*7
                for j,c in enumerate(target[i:i+7]):block[perm[j]]=rev[c]
                out.extend(block)
            msg=''.join(out)[:d['length']]
            if hashlib.sha256(msg.encode()).hexdigest()==d['answer_sha256']:return msg
    raise ValueError('No column cipher')

def anonymous_scans(head, files):
    import itertools
    d=json.loads(files['clouds.json']);glob=list(map(tuple,d['global']));gs=set(glob);out=[]
    for scan in sorted(d['scans'],key=lambda x:x['id']):
        found=[]
        for axes in itertools.permutations(range(3)):
            for signs in itertools.product((-1,1),repeat=3):
                pts=[tuple(signs[i]*v[axes[i]] for i in range(3)) for v in scan['points']]
                counts=collections.Counter(tuple(g[i]-v[i] for i in range(3)) for g in glob for v in pts)
                for t,count in counts.items():
                    if count==d['matching_points']:found.append((*axes,*signs,*t))
        assert len(found)==1
        out.append(scan['id']+':'+','.join(map(str,found[0])))
    return ';'.join(out)

def serpentine_film(head, files):
    d=json.loads(files['observations.json']);rows={}
    for y,pixels,masked in d['rows']:
        vals=[v^(masked^17) for v in pixels]
        if y%2:vals.reverse()
        rows[y]=vals
    flat=[v for y in sorted(rows) for v in rows[y]]
    msg=''.join(d['alphabet'][flat[i]] for i in d['indices'])
    assert hashlib.sha256(msg.encode()).hexdigest()==d['answer_sha256']
    return msg

def latent_channel(head, files):
    d=json.loads(files['automaton.json']);states=d['states']
    dp={d['start']:(0,'')}
    for o in d['observations']:
        dp={j:min((v[0]+d['transition_cost'][i][j]+d['emission_cost'][j][o],v[1]+states[j])
                  for i,v in dp.items()) for j in range(len(states))}
    cost,path=dp[d['terminal']]
    return f'{cost}|{path}'

def numbered_shares(head, files):
    import sympy as s
    d=json.loads(files['observations.json']);p=d['p'];xs={}
    for x in range(1,101):xs[((x*x+17*x+9)%p,(x**3+3*x)%p)]=x
    pts=[(xs[a,b],y) for a,b,y in d['shares']]
    n=12;e=9
    rows=[[pow(x,j,p) for j in range(n+e)]+[-y*pow(x,j,p)%p for j in range(e)]+[y*pow(x,e,p)%p] for x,y in pts]
    sol=modsolve(rows,n+2*e,p);assert sol
    q=sol[:n+e];loc=sol[n+e:]+[1];coef=[0]*n
    for j in range(n-1,-1,-1):
        coef[j]=q[j+e]
        for k in range(e+1):q[j+k]=(q[j+k]-coef[j]*loc[k])%p
    assert not any(q)
    ans=','.join(map(str,coef))
    assert hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']
    return ans

def sable_grammar(head, files):
    d=json.loads(files['parallel-corpus.json'])
    orders={'future':(1,0,2),'past':(2,1,0),'present':(0,2,1)}
    nouns=collections.defaultdict(collections.Counter);verbs=collections.defaultdict(collections.Counter)
    for e in d['examples']:
        su,sn,v,ob,on,t=e['gloss'];labs=[('S',su,sn),('V',v,t),('O',ob,on)]
        for word,k in zip(e['utterance'].split(),orders[t]):
            role,lex,num=labs[k]
            if lex=='?':continue
            if role=='V':verbs[word[:-2]][lex]+=1
            else:nouns[word[2:]][lex,num]+=1
    out=[]
    tense={'es':'future','ak':'past','um':'present'}
    for query in d['queries']:
        words=query.split();vi=next(i for i,w in enumerate(words) if not w.startswith(('qu','za')))
        v=words[vi];t=tense[v[-2:]];verb=verbs[v[:-2]].most_common(1)[0][0]
        labs=[None]*3
        for word,k in zip(words,orders[t]):
            if k==1:labs[k]=verb
            else:
                lex,num=nouns[word[2:]].most_common(1)[0][0]
                labs[k]=(lex,num)
        out.append('-'.join([*labs[0],labs[1],*labs[2],t]))
    return '|'.join(out)

def subset_transcript(head, files):
    d=json.loads(files['observations.json']);w=d['weights'];n=len(w)//2
    def sums(start,end):
        for mask in range(1<<(end-start)):
            ids=[i for i in range(start,end) if mask>>(i-start)&1]
            yield (len(ids),sum(w[i] for i in ids),sum((i+1)**3 for i in ids)),ids
    left=collections.defaultdict(list)
    for k,ids in sums(0,n):left[k].append(ids)
    for (count,v,cube),ids in sums(n,len(w)):
        for a in left.get((15-count,d['sum']-v,d['check']-cube),[]):
            out=','.join(map(str,a+ids))
            if hashlib.sha256(out.encode()).hexdigest()==d['answer_sha256']:return out
    raise ValueError('No subset')

def two_half_rounds(head, files):
    d=json.loads(files['observations.json']);F={};G={}
    for x,y in d['probes']:
        l,r=x>>4,x&15;ll,rr=y>>4,y&15
        F[r]=l^ll;G[ll]=r^rr
    assert len(F)==len(G)==16
    out=[]
    for y in d['target']:
        ll,rr=y>>4,y&15;r=rr^G[ll];l=ll^F[r]
        out.append(l*16+r)
    msg=bytes(out).decode('ascii')
    assert hashlib.sha256(msg.encode()).hexdigest()==d['answer_sha256']
    return msg

def textile_codec(head, files):
    d=json.loads(files['codec-calibration.json']);card=json.loads(files['archive-card.json'])
    table=list(d['possible_characters'])
    initial=[collections.Counter(w['observations']).most_common(1)[0][0]
             for w in sorted(d['witnesses'],key=lambda w:w['index'])]
    assert set(initial)==set(table)
    decoded=[]
    for name,buf in files.items():
        if not name.startswith('weaves/'):continue
        crc,size,parent=struct.unpack_from('>IHB',buf)
        runs=buf[7:];mtf=initial[:];last=[]
        try:
            for count,index in zip(runs[::2],runs[1::2]):
                if not count:raise ValueError()
                for _ in range(count):
                    ch=mtf.pop(index);mtf.insert(0,ch);last.append(ch)
            if len(last)!=size:continue
        except (ValueError,IndexError):continue
        order=sorted(range(size),key=lambda i:last[i])
        for primary in range(size):
            row=primary;chars=[]
            for _ in range(size):
                chars.append(last[row]);row=order.index(row)
            plain=bytes(reversed(chars))
            if zlib.crc32(plain)==crc:
                try:
                    text=plain.decode('ascii');idx=int(text[:2])
                    if text[2]=='|' and len(text)==69:decoded.append((idx,crc,parent,text[3:]))
                except (ValueError,UnicodeDecodeError):pass
                break
    by=collections.defaultdict(list)
    for row in set(decoded):by[row[0]].append(row)
    def search(i,prev,msg):
        if i==card['parts']:
            if prev==card['terminal_crc32'] and hashlib.sha256(msg.encode()).hexdigest()==card['archive_sha256']:return msg
            return None
        for _,crc,parent,text in by[i]:
            if i and parent!=prev&255:continue
            out=search(i+1,crc,msg+text)
            if out:return out
    result=search(0,0,'');assert result
    return result

def perspective_survey(head, files):
    import sympy as s,itertools
    from fractions import Fraction as F
    d=json.loads(files['observations.json'])
    pts=[(int(x),int(y),F(u),F(v)) for x,y,u,v in d['control']]
    for subset in itertools.combinations(pts,4):
        mat=[];rhs=[]
        for x,y,u,v in subset:
            mat.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]])
            rhs.extend([101*u,101*v])
        try:c=list(s.Matrix(mat).inv()*s.Matrix(rhs))
        except (ValueError,ZeroDivisionError,s.matrices.exceptions.NonInvertibleMatrixError):continue
        def project(x,y):
            den=c[6]*x+c[7]*y+101
            return ((c[0]*x+c[1]*y+c[2])/den,(c[3]*x+c[4]*y+c[5])/den)
        if sum(project(x,y)==(u,v) for x,y,u,v in pts)<len(pts)-5:continue
        target=tuple(map(F,d['photograph']))
        for x in range(1,12):
            for y in range(1,12):
                if project(x,y)==target:
                    ans=f'{x},{y}'
                    if hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']:return ans
    raise ValueError('No homography')

def twin_choirs(head, files):
    import sympy as s
    d=json.loads(files['paired-shares.json']);p=d['modulus'];n=d['degree_each'];e=d['bad_pairs']
    rows=[(r['x'],r['unordered_pair']) for r in d['rows'] if r['unordered_pair'] is not None]
    def decode(pts,deg):
        mat=[[pow(x,j,p) for j in range(deg+e+1)]+[-y*pow(x,j,p)%p for j in range(e)]+[y*pow(x,e,p)%p] for x,y in pts]
        sol=modsolve(mat,deg+1+2*e,p);assert sol
        q=sol[:deg+e+1];loc=sol[deg+e+1:]+[1];out=[0]*(deg+1)
        for j in range(deg,-1,-1):
            out[j]=q[j+e]
            for k in range(e+1):q[j+k]=(q[j+k]-out[j]*loc[k])%p
        assert not any(q)
        return out
    S=decode([(x,sum(v)%p) for x,v in rows],n)
    P=decode([(x,v[0]*v[1]%p) for x,v in rows],2*n)
    disc=[0]*(2*n+1)
    for i,a in enumerate(S):
        for j,b in enumerate(S):disc[i+j]=(disc[i+j]+a*b)%p
    disc=[(a-4*b)%p for a,b in zip(disc,P)]
    root=[0]*(n+1);root[n]=int(s.sqrt_mod(disc[-1],p))
    for k in range(n-1,-1,-1):
        cross=sum(root[i]*root[n+k-i] for i in range(k+1,n) if k<n+k-i<=n)
        root[k]=(disc[n+k]-cross)*pow(2*root[n],-1,p)%p
    f=[(a+b)*pow(2,-1,p)%p for a,b in zip(S,root)]
    g=[(a-b)*pow(2,-1,p)%p for a,b in zip(S,root)]
    bad=sorted(x for x,v in rows if sorted(sum(c*pow(x,j,p) for j,c in enumerate(h))%p for h in (f,g))!=sorted(v))
    assert len(bad)==e
    f,g=sorted((f,g))
    return '|'.join(','.join(map(str,v)) for v in (f,g,bad))

def interference_spectrum(head, files):
    import numpy as np
    from scipy.optimize import milp,Bounds,LinearConstraint
    d=json.loads(files['spectrum-graph.json']);cost=np.array(d['costs']);n=len(cost)
    rows=[];lo=[];hi=[]
    for i in range(n):
        r=np.zeros((n,4));r[i,:]=1;rows.append(r.ravel());lo.append(1);hi.append(1)
    for i,j in d['edges']:
        for k in range(4):
            r=np.zeros((n,4));r[i,k]=r[j,k]=1;rows.append(r.ravel());lo.append(0);hi.append(1)
    mat=np.array(rows);con=LinearConstraint(mat,lo,hi);lb=np.zeros(n*4);ub=np.ones(n*4)
    def solve():return milp(cost.ravel(),integrality=np.ones(n*4),bounds=Bounds(lb,ub),constraints=con)
    res=solve();assert res.success;opt=round(res.fun);out=[]
    for i in range(n):
        for k in range(4):
            lb[4*i:4*i+4]=0;ub[4*i:4*i+4]=0;lb[4*i+k]=ub[4*i+k]=1
            r=solve()
            if r.success and round(r.fun)==opt:out.append(k);break
        else:raise ValueError('No coloring')
    return str(opt)+'|'+''.join(map(str,out))

def clockwork_oracle(head, files):
    import itertools
    d=json.loads(files['calibration.json']);p=json.loads(files['program.json'])
    traces=d['compound_traces'];codes=sorted({op for t in traces for op,a,b in t['instructions']})
    names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
    def execute(reg,program,ops,reverse=False):
        r=list(reg)
        for op,a,b in (reversed(program) if reverse else program):
            name=ops[op]
            if name=='XOR':r[a]^=b
            elif name=='ADD':r[a]=(r[a]+(-b if reverse else b))&255
            elif name=='ROL':
                k=(-b if reverse else b)%8;r[a]=((r[a]<<k)|(r[a]>>(8-k)))&255
            elif name=='SWAP':r[a],r[b]=r[b],r[a]
            elif name=='MIX':r[a]=(r[a]+(-r[b] if reverse else r[b]))&255
            elif name=='MUL':r[a]=(r[a]*(pow(b|1,-1,256) if reverse else (b|1)))&255
            else:r[a]^=r[b]
        return r
    tests=[(bytes.fromhex(t['before']),t['instructions'],bytes.fromhex(t['exported_after'])) for t in traces]
    n=d['registers']
    for perm in itertools.permutations(names):
        ops=dict(zip(codes,perm))
        states=[execute(x,ins,ops) for x,ins,y in tests[:8]]
        columns={tuple(r[j] for r in states):j for j in range(n)}
        try:bus=[columns[tuple(y[j] for x,ins,y in tests[:8])] for j in range(n)]
        except KeyError:continue
        if len(set(bus))!=n:continue
        if any(bytes(execute(x,ins,ops)[j] for j in bus)!=y for x,ins,y in tests[8:]):continue
        reg=[0]*n
        for j,v in zip(bus,bytes.fromhex(p['exported_terminal'])):reg[j]=v
        initial=execute(reg,p['instructions'],ops,True)
        return bytes(initial).hex()+'|'+','.join(map(str,bus))+'|'+','.join(f'{c}:{ops[c]}' for c in codes)
    raise ValueError('No VM mapping')

def trellis_echo(head, files):
    d=json.loads(files['known-experiments.json']);cap=json.loads(files['capture.json'])
    def parity(x):return x.bit_count()&1
    pairs=[(m,b) for m in range(1,32) for b in (0,1)]
    errors=[collections.Counter() for _ in range(3)]
    for t in d['training']:
        hist=0
        for i,ch in enumerate(t['input']):
            x=(hist<<1)|int(ch);hist=x&15
            for j in range(3):
                y=int(t['output'][3*i+j])
                for m,b in pairs:errors[j][m,b]+=parity(x&m)^b^y
    masks=[min(e,key=e.get) for e in errors]
    def emit(x):return tuple(parity(x&m)^b for m,b in masks)
    table={(h,b):emit((h<<1)|b) for h in range(16) for b in (0,1)}
    dp={0:(0,'')};bits=cap['encoded']
    for i in range(0,len(bits),3):
        obs=tuple(map(int,bits[i:i+3]));nxt={}
        for h,(cost,path) in dp.items():
            for b in (0,1):
                x=(h<<1)|b;k=x&15
                v=cost+sum(a!=b for a,b in zip(table[h,b],obs)),path+str(b)
                if k not in nxt or v<nxt[k]:nxt[k]=v
        dp=nxt
    stream=dp[0][1][:-cap['tail_bits']]
    raw=bytes(int(stream[i:i+8],2) for i in range(0,len(stream),8))
    assert zlib.crc32(raw[:-4])==int.from_bytes(raw[-4:],'big')
    return raw[:-4].decode('ascii')+'|'+','.join(str(m) for m,b in masks)+'|'+''.join(str(b) for m,b in masks)

def congruence_matrix(head, files):
    import itertools
    d=json.loads(files['observations.json']);values=[0]*5;mod=1
    for table in d['tables']:
        p=table['p'];rows=table['rows']
        for subset in itertools.combinations(rows,5):
            x=modsolve(subset,5,p)
            if x is None:continue
            if sum(sum(a*b for a,b in zip(r,x))%p!=r[5] for r in rows)==3:break
        else:raise ValueError('No congruence solution')
        for j,v in enumerate(x):values[j]+=mod*((v-values[j])*pow(mod,-1,p)%p)
        mod*=p
    ans=','.join(map(str,values))
    assert hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']
    return ans

def circular_bloom(head, files):
    from functools import lru_cache
    d=json.loads(files['short-reads.json']);bridges=json.loads(files['paired-reads.json'])['bridges']
    trans=str.maketrans('ACGT','TGCA')
    @lru_cache(None)
    def rc(s):return s.translate(trans)[::-1]
    @lru_cache(None)
    def canon(s):return min(s,rc(s))
    counts=collections.Counter(canon(s) for s in d['reads'])
    multiplicity={s:round(v/d['nominal_depth']) for s,v in counts.items() if round(v/d['nominal_depth'])}
    n=d['length'];k=d['k'];assert sum(multiplicity.values())==n
    nexts=collections.defaultdict(set)
    for s in multiplicity:
        for word in (s,rc(s)):nexts[word[:-1]].add(word)
    # Track possible circular placements of each bridge while extending the string.
    allowed=[]
    for bridge in bridges:
        l,r,dist=bridge['left'],bridge['right'],bridge['start_distance']
        masks=[{ch:0 for ch in 'ACGT'} for _ in range(n)]
        allbits=(1<<(2*n))-1
        constrained=[{} for _ in range(2*n)]
        for orientation,(a,b) in enumerate(((l,r),(rc(r),rc(l)))):
            for start in range(n):
                bit=1<<(orientation*n+start);fixed=constrained[orientation*n+start]
                for offset,ch in enumerate(a):fixed[(start+offset)%n]=ch
                for offset,ch in enumerate(b):fixed[(start+dist+offset)%n]=ch
        for pos in range(n):
            for ch in 'ACGT':
                forbidden=0
                for idx,fixed in enumerate(constrained):
                    if pos in fixed and fixed[pos]!=ch:forbidden|=1<<idx
                masks[pos][ch]=allbits^forbidden
        allowed.append(masks)
    seq=list(d['anchor']);first=canon(d['anchor']);multiplicity[first]-=1
    possible=[(1<<(2*n))-1 for _ in bridges]
    for pos,ch in enumerate(seq):
        possible=[v&m[pos][ch] for v,m in zip(possible,allowed)]
    def search(pos,poss):
        if pos==n+k-1:return ''.join(seq[:n])
        prefix=''.join(seq[-(k-1):])
        for word in sorted(nexts[prefix]):
            key=canon(word)
            if not multiplicity[key]:continue
            ch=word[-1]
            if pos>=n:
                if ch!=seq[pos-n]:continue
                new=poss
            else:
                new=[v&m[pos][ch] for v,m in zip(poss,allowed)]
                if not all(new):continue
            multiplicity[key]-=1;seq.append(ch)
            result=search(pos+1,new)
            if result:return result
            seq.pop();multiplicity[key]+=1
        return None
    result=search(k,possible);assert result
    return result

def mixed_radix(head, files):
    d=json.loads(files['observations.json']);bases=d['bases']
    def digits(x):
        out=[]
        for b in bases:out.append(x%b);x//=b
        return out
    canon=[digits(x) for x,y in d['probes']]
    perm=[next(k for k in range(len(bases)) if all(c[k]==y[j] for c,(_,y) in zip(canon,d['probes'])))
          for j in range(len(bases))]
    assert len(set(perm))==len(bases)
    vals=[0]*len(bases)
    for j,k in enumerate(perm):vals[k]=d['target'][j]
    x=0
    for v,b in reversed(list(zip(vals,bases))):x=x*b+v
    ans=str(x);assert hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']
    return ans

def carved_trail(head, files):
    import base64
    d=json.loads(files['observations.json']);buf=base64.b64decode(d['image']);pos=0;valid={}
    while True:
        pos=buf.find(bytes.fromhex('9d5352'),pos)
        if pos<0:break
        start=pos+3;pos+=3
        if start+23>len(buf):continue
        size=buf[start+22];end=start+23+size
        if end+20>len(buf):continue
        body=buf[start:end];digest=buf[end:end+16]
        if hashlib.sha256(body).digest()[:16]!=digest or zlib.crc32(buf[start:end+16])!=int.from_bytes(buf[end+16:end+20],'big'):continue
        valid[digest]=(int.from_bytes(body[:2],'big'),body[6:22],body[23:])
    digest=bytes.fromhex(d['terminal']);parts=[]
    while digest!=bytes(16):
        seq,parent,payload=valid[digest];parts.append((seq,payload));digest=parent
    parts.reverse();assert [s for s,p in parts]==list(range(len(parts)))
    ans=b''.join(p for s,p in parts).decode('ascii')
    assert hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']
    return ans

def fragment_pool(head, files):
    d=json.loads(files['observations.json']);groups=collections.defaultdict(dict)
    for h in d['pages']:
        b=bytes.fromhex(h)
        if zlib.crc32(b[:-4])!=int.from_bytes(b[-4:],'little'):continue
        fid=int.from_bytes(b[:4],'little');idx,count=b[4:6]
        groups[fid][idx]=(count,b[6:-4])
    frames={}
    for parts in groups.values():
        count=next(iter(parts.values()))[0]
        if set(parts)!=set(range(count)):continue
        b=b''.join(parts[i][1] for i in range(count))
        if len(b)!=38:continue
        if zlib.crc32(b[:-4])!=int.from_bytes(b[-4:],'little'):continue
        digest=hashlib.blake2s(b[:-16],digest_size=12).digest()
        if digest!=b[-16:-4]:continue
        frames[digest]=(int.from_bytes(b[:2],'little'),b[2:14],b[14:22])
    digest=bytes.fromhex(d['terminal']);out=[]
    while digest!=bytes(12):
        seq,parent,payload=frames[digest];out.append((seq,payload));digest=parent
    out.reverse();assert [s for s,p in out]==list(range(len(out)))
    ans=b''.join(p for s,p in out).decode('ascii')
    assert hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']
    return ans

def unwritten_parities(head, files):
    d=json.loads(files['parity-card.json']);n=d['width']**2;basis={}
    rows=[(1<<int(k),v) for k,v in d['known'].items()]
    rows += [(sum(1<<i for i in r['cells']),r['parity']) for r in d['parities']]
    for x,b in rows:
        while x:
            k=(x&-x).bit_length()-1
            if k not in basis:basis[k]=(x,b);break
            v,c=basis[k];x^=v;b^=c
        else:assert b==0
    assert len(basis)==n
    ans=0
    for k in sorted(basis,reverse=True):
        x,b=basis[k]
        if b^((x&ans).bit_count()&1):ans|=1<<k
    text=''.join(str(ans>>i&1) for i in range(n))
    assert zlib.crc32(text.encode())==d['checksum']
    return text

def sheared_codebook(head, files):
    import itertools
    d=json.loads(files['codebook-calibration.json']);cap=json.loads(files['capture.json'])
    def encode(v):
        a=[0]*8
        for pos,k in zip((3,5,6,7),(3,2,1,0)):a[pos]=(v>>k)&1
        for p in (1,2,4):a[p]=sum(a[j] for j in range(1,8) if j&p)&1
        return a[1:]
    train=[(encode(v),bits) for v,bits in d['training']]
    for perm in itertools.permutations(range(7)):
        pol=[collections.Counter(x[k]^y[j] for x,y in train).most_common(1)[0][0] for j,k in enumerate(perm)]
        if any(sum((x[k]^pol[j])!=y[j] for j,k in enumerate(perm))>1 for x,y in train):continue
        tags={t['tag']:t['actual_plane'] for t in d['plane_tags']};n=cap['word_count'];bits=cap['bits']
        words=[[0]*7 for _ in range(n)]
        for slot,tag in enumerate(cap['planes']):
            for i in range(n):words[i][perm[tags[tag]]]=int(bits[slot*n+i])^pol[tags[tag]]
        nib=[]
        for w in words:
            a=[0]+w;sy=0
            for j in range(1,8):
                if a[j]:sy^=j
            if sy:a[sy]^=1
            nib.append(sum(a[j]<<k for j,k in zip((3,5,6,7),(3,2,1,0))))
        raw=bytes(nib[i]*16+nib[i+1] for i in range(0,n,2))
        if zlib.crc32(raw[:-4])==int.from_bytes(raw[-4:],'big'):
            return raw[:-4].decode('ascii')+'|'+','.join(map(str,perm))+'|'+''.join(map(str,pol))
    raise ValueError('No Hamming serializer')

def broken_telegraph(head, files):
    import itertools
    d=json.loads(files['telegraph.json']);partial=d['partial_lengths']
    missing=sorted(k for k,v in partial.items() if v is None);bits=d['transmitted_bits'];n=len(bits)
    bursts=[[(s,l) for l in d['burst_lengths'] for s in range(a,b-l+1)] for a,b in d['burst_windows']]
    for lens in set(itertools.permutations(d['erased_length_multiset'])):
        lengths=partial|dict(zip(missing,lens));codes={};code=prev=0
        for ch,l in sorted(lengths.items(),key=lambda x:(x[1],x[0])):
            code <<= l-prev;codes[format(code,f'0{l}b')]=ch;code+=1;prev=l
        for pair in itertools.product(*bursts):
            fixed=list(bits)
            for start,length in pair:
                for j in range(start,start+length):fixed[j]='1' if fixed[j]=='0' else '0'
            raw=['']*n;idx=0
            for lane in range(4):
                for j in range(lane,n,4):raw[j]=fixed[idx];idx+=1
            out=[];word=''
            for bit in raw:
                word+=bit
                if word in codes:out.append(codes[word]);word=''
            if word or len(out)!=d['plaintext_length']:continue
            msg=''.join(out)
            if zlib.crc32(msg.encode())==d['crc32']:
                return msg+'|'+','.join(f'{s}:{l}' for s,l in pair)+'|'+','.join(f'{ch}:{lengths[ch]}' for ch in missing)
    raise ValueError('No telegraph solution')

def exponent_ledger(head, files):
    d=json.loads(files['observations.json']);p=d['p'];exponents=[]
    for base,y in d['calibration']:
        v=1
        for k in range(65536):
            if v==y:exponents.append(k);break
            v=v*base%p
        else:raise ValueError('No exponent')
    out=[]
    for j,y in enumerate(d['target']):
        e=exponents[j%8]
        out.append(next(x for x in range(128) if pow(x,e,p)==y))
    msg=bytes(out).decode('ascii')
    assert hashlib.sha256(msg.encode()).hexdigest()==d['answer_sha256']
    return msg

def nonlinear_parity(head, files):
    import itertools,random
    d=json.loads(files['logic-samples.json']);pairs=list(itertools.combinations(range(8),2))
    def features(x):
        return 1|(x<<1)|sum(((x>>a)&(x>>b)&1)<<(9+i) for i,(a,b) in enumerate(pairs))
    n=37;rows=[(features(x),y) for x,y in d['examples']];rng=random.Random(45);coef=[]
    def solve(sample,bit):
        basis={}
        for x,y in sample:
            b=y>>bit&1
            while x:
                k=(x&-x).bit_length()-1
                if k not in basis:basis[k]=(x,b);break
                v,c=basis[k];x^=v;b^=c
            else:
                if b:return None
        if len(basis)!=n:return None
        c=0
        for k in sorted(basis,reverse=True):
            x,b=basis[k]
            if b^((x&c).bit_count()&1):c|=1<<k
        return c
    for bit in range(8):
        best=(len(rows)+1,None)
        for _ in range(1500):
            c=solve(rng.sample(rows,n),bit)
            if c is None:continue
            err=sum(((x&c).bit_count()&1)!=(y>>bit&1) for x,y in rows)
            if err<best[0]:best=err,c
        assert best[1] is not None
        coef.append(best[1])
    perm=[sum(((features(x)&c).bit_count()&1)<<j for j,c in enumerate(coef)) for x in range(256)]
    assert len(set(perm))==256
    inv={v:i for i,v in enumerate(perm)}
    msg=bytes(inv[y] for y in d['ciphertext'])
    assert zlib.crc32(msg)==d['crc32']
    return msg.decode('ascii')+'|'+bytes(perm).hex()

def single_pass(head, files):
    from functools import lru_cache
    d=json.loads(files['itinerary.json']);cost=d['costs'];n=len(cost);pre=[0]*n
    for a,b in d['precedence']:pre[b]|=1<<a
    @lru_cache(None)
    def solve(mask,last):
        if mask==(1<<n)-1:return (0,()) if last==n-1 else (float('inf'),())
        opts=[]
        for j in range(n):
            if mask>>j&1 or pre[j]&mask!=pre[j] or cost[last][j] is None or (j==n-1 and mask.bit_count()!=n-1):continue
            c,path=solve(mask|1<<j,j);opts.append((cost[last][j]+c,(j,)+path))
        return min(opts,default=(float('inf'),()))
    c,path=solve(1,0)
    return str(c)+'|'+','.join(map(str,(0,*path)))

def signed_road(head, files):
    import random
    d=json.loads(files['observations.json']);edges=d['constraints'];nodes=sorted({v for a,b,w in edges for v in (a,b)})
    rng=random.Random(42)
    for _ in range(5000):
        order=edges[:];rng.shuffle(order);pos={nodes[0]:0}
        for _ in nodes:
            for a,b,w in order:
                if a in pos and b not in pos:pos[b]=pos[a]+w
                elif b in pos and a not in pos:pos[a]=pos[b]-w
        if len(pos)!=len(nodes) or sum(pos[b]-pos[a]!=w for a,b,w in edges)!=6:continue
        for sign in (1,-1):
            ans=','.join(sorted(nodes,key=lambda v:sign*pos[v]))
            if hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']:return ans
    raise ValueError('No road register')

def matching_vault(head, files):
    import itertools
    l=json.loads(files['left-register.json'])['records'];r=json.loads(files['right-register.json'])
    cal=r['calibration'];opts={}
    for j in range(5):
        for k in range(5):
            for sign in (-1,1):
                counts=collections.Counter(y[j]-sign*x[k] for x,y in cal)
                off,score=counts.most_common(1)[0];opts[j,k,sign]=(score,off)
    best=None
    for perm in itertools.permutations(range(5)):
        signs=[max((-1,1),key=lambda z:opts[j,perm[j],z][0]) for j in range(5)]
        offsets=[opts[j,perm[j],signs[j]][1] for j in range(5)]
        score=sum(sum(y[j]==signs[j]*x[perm[j]]+offsets[j] for j in range(5)) for x,y in cal)
        if best is None or score>best[0]:best=(score,perm,signs,offsets)
    _,perm,signs,offsets=best
    out=[]
    for a in sorted(l,key=lambda v:v['id']):
        x=a['signature'];pred=[signs[j]*x[perm[j]]+offsets[j] for j in range(5)]
        matches=[b['id'] for b in r['records'] if sum(v!=w for v,w in zip(pred,b['signature']))<=1]
        assert len(matches)==1
        out.append(a['id']+':'+matches[0])
    return ','.join(out)

def alias_notebooks(head, files):
    d=json.loads(files['observations.json']);out=[]
    for _,sig in d['aliases']:
        matches=[id for id,v in d['locations'] if sum(a!=b for a,b in zip(sig,v))==11]
        assert len(matches)==1
        out.append(matches[0])
    ans=','.join(out)
    assert hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']
    return ans

def factory_interlock(head, files):
    d=json.loads(files['job-shop.json']);jobs=d['jobs'];n=len(jobs);m=d['machines']
    best=(float('inf'),());progress=[0]*n;jready=[0]*n;mready=[0]*m
    remaining=[[sum(t for _,t in job[k:]) for k in range(len(job)+1)] for job in jobs]
    def visit(path):
        nonlocal best
        bound=max(jready[i]+remaining[i][progress[i]] for i in range(n))
        if bound>best[0]:return
        if len(path)==sum(map(len,jobs)):
            best=min(best,(max(mready),tuple(path)));return
        for i in range(n):
            k=progress[i]
            if k==len(jobs[i]):continue
            machine,dur=jobs[i][k];oldj,oldm=jready[i],mready[machine]
            end=max(oldj,oldm)+dur
            if end>best[0]:continue
            progress[i]+=1;jready[i]=mready[machine]=end
            visit(path+[i])
            progress[i]-=1;jready[i]=oldj;mready[machine]=oldm
    visit([])
    return str(best[0])+'|'+','.join(map(str,best[1]))

def ivory_mosaic(head, files):
    d=json.loads(files['damaged-clues.json']);n=d['size']
    def patterns(line):
        runs=line['runs'];total=line['total'];out=set()
        def lengths(i,rem,cur):
            if i==len(runs):
                if rem==0:place(cur,0,0)
                return
            for v in ([runs[i]] if runs[i] is not None else range(1,rem+1)):
                if v<=rem:lengths(i+1,rem-v,cur+[v])
        def place(ls,i,pos,mask=0):
            if i==len(ls):out.add(mask);return
            need=sum(ls[i:])+len(ls)-i-1
            for start in range(pos,n-need+1):
                place(ls,i+1,start+ls[i]+1,mask|(((1<<ls[i])-1)<<start))
        lengths(0,total,[])
        return out
    initial=[patterns(x) for x in d['rows']+d['columns']]
    def search(lines):
        while True:
            if any(not v for v in lines):return None
            changed=False
            for i in range(n):
                for j in range(n):
                    r=lines[i];c=lines[n+j]
                    rv={v>>j&1 for v in r};cv={v>>i&1 for v in c};common=rv&cv
                    if not common:return None
                    if len(common)==1:
                        b=next(iter(common))
                        if len(rv)>1:lines[i]={v for v in r if v>>j&1==b};changed=True
                        if len(cv)>1:lines[n+j]={v for v in c if v>>i&1==b};changed=True
            if not changed:break
        if all(len(v)==1 for v in lines):
            board=[next(iter(v)) for v in lines[:n]];h=n//2
            qs=[sum((board[y]>>x)&1 for y in range(a,a+h) for x in range(b,b+h))
                for a,b in ((0,0),(0,h),(h,0),(h,h))]
            diag=[sum(board[i]>>i&1 for i in range(n)),sum(board[i]>>(n-1-i)&1 for i in range(n))]
            if qs==d['quadrants'] and diag==d['diagonals']:return board
            return None
        i=min((i for i,v in enumerate(lines) if len(v)>1),key=lambda i:len(lines[i]))
        for v in lines[i]:
            child=lines[:];child[i]={v};ans=search(child)
            if ans:return ans
    board=search(initial);assert board
    return ''.join(str(row>>x&1) for row in board for x in range(n))

def drift_register(head, files):
    d=json.loads(files['clock-register.json']);groups=collections.defaultdict(list)
    for r in d['calibration']:groups[r['device']].append((r['reference'],r['raw']))
    clocks={}
    for dev,pts in groups.items():
        opts=[]
        for g in d['gain_options']:
            for p in range(d['step_period_bounds'][0],d['step_period_bounds'][1]+1):
                cnt=collections.Counter(y-g*x-x//p for x,y in pts)
                for b,c in cnt.items():
                    if d['bias_bounds'][0]<=b<=d['bias_bounds'][1]:opts.append((c,g,b,p))
        c,g,b,p=max(opts);assert c==len(pts)-d['bad_per_device'];clocks[dev]=(g,b,p)
    events=[]
    for e in d['events']:
        g,b,p=clocks[e['device']];y=e['raw'];lo=0;hi=y+10000
        while lo<hi:
            mid=(lo+hi)//2
            if g*mid+b+mid//p<y:lo=mid+1
            else:hi=mid
        assert g*lo+b+lo//p==y
        events.append((lo,e['id']))
    return ','.join(id for t,id in sorted(events))+'|'+';'.join(
        dev+':'+','.join(map(str,clocks[dev])) for dev in sorted(clocks))

def relative_datum(head, files):
    import itertools
    from fractions import Fraction as F
    d=json.loads(files['relative-control.json']);r=json.loads(files['beacon-ranges.json'])
    pairs=collections.defaultdict(list)
    for t in d['ties']:pairs[t['a'],t['b']].append(t)
    transforms={d['global_frame']:tuple((i,F(1),F(0)) for i in range(3))}
    local={}
    for (a,b),ties in pairs.items():
        options=[]
        for j in range(3):
            opts=[]
            for k in range(3):
                for num in d['scales']:
                    for den in d['scales']:
                        for sign in (-1,1):
                            scale=F(sign*num,den)
                            counts=collections.Counter(F(t['a_local'][j])-scale*t['b_local'][k] for t in ties)
                            off,count=counts.most_common(1)[0]
                            if count>=d['genuine_per_pair']:opts.append((k,scale,off))
            options.append(set(opts))
        valid=[]
        for combo in itertools.product(*options):
            if len({x[0] for x in combo})<3:continue
            score=sum(all(t['a_local'][j]==s*t['b_local'][k]+o for j,(k,s,o) in enumerate(combo)) for t in ties)
            if score>=d['genuine_per_pair']:valid.append(combo)
        assert len(valid)==1
        local[a,b]=valid[0]
    while len(transforms)<len(d['frames']):
        before=len(transforms)
        for (a,b),tr in local.items():
            if a in transforms and b not in transforms:
                transforms[b]=tuple((tr[k][0],s*tr[k][1],s*tr[k][2]+o) for k,s,o in transforms[a])
            elif b in transforms and a not in transforms:
                inv=[None]*3
                for j,(k,s,o) in enumerate(tr):inv[k]=(j,1/s,-o/s)
                transforms[a]=tuple((inv[k][0],s*inv[k][1],s*inv[k][2]+o) for k,s,o in transforms[b])
        assert len(transforms)>before
    def glob(frame,pt):return tuple(s*pt[k]+o for k,s,o in transforms[frame])
    badties=sorted(t['id'] for t in d['ties'] if glob(t['a'],t['a_local'])!=glob(t['b'],t['b_local']))
    stations=[(t['id'],glob(t['frame'],t['local']),t['squared_range']) for t in r['stations']]
    for four in itertools.combinations(stations,4):
        _,base,dist=four[0]
        mat=[]
        for _,pt,v in four[1:]:
            mat.append([2*(pt[i]-base[i]) for i in range(3)]+[sum(x*x for x in pt)-sum(x*x for x in base)+dist-v])
        # Exact rational elimination for three unknown coordinates.
        m=[list(map(F,row)) for row in mat]
        try:
            for j in range(3):
                k=next(k for k in range(j,3) if m[k][j]);m[j],m[k]=m[k],m[j]
                v=m[j][j];m[j]=[x/v for x in m[j]]
                for k in range(3):
                    if k!=j:
                        v=m[k][j];m[k]=[x-v*y for x,y in zip(m[k],m[j])]
        except StopIteration:continue
        pt=tuple(m[i][3] for i in range(3))
        if any(x.denominator!=1 or not r['bounds'][0]<=x<=r['bounds'][1] for x in pt):continue
        bad=sorted(id for id,q,v in stations if sum((x-y)**2 for x,y in zip(pt,q))!=v)
        if len(stations)-len(bad)==r['genuine_ranges']:
            return ','.join(str(int(x)) for x in pt)+'|'+','.join(badties)+'|'+','.join(bad)
    raise ValueError('No true beacon')

def unglossed_register(head, files):
    d=json.loads(files['compound-lexicon.json']);cap=json.loads(files['long-inscription.json'])
    candidates={c:None for c in d['symbols']}
    for e in d['examples']:
        word=e['encoded'];gloss=e['gloss'];splits=[]
        for a in range(2,5):
            for b in range(2,5):
                if 2<=len(word)-a-b<=4:
                    splits.append((word[:a],word[a:a+b],word[a+b:]))
        for i,c in enumerate(gloss):
            opts={v[i] for v in splits}
            candidates[c]=opts if candidates[c] is None else candidates[c]&opts
    assert all(len(v)==1 for v in candidates.values())
    lex={c:next(iter(v)) for c,v in candidates.items()}
    assert all(''.join(lex[c] for c in e['gloss'])==e['encoded'] for e in d['examples'])
    inv={v:k for k,v in lex.items()};word=cap['encoded'];out=''
    while word:
        for n in range(2,5):
            if word[:n] in inv:
                out+=inv[word[:n]];word=word[n:];break
        else:raise ValueError('Unknown lexeme')
    assert len(out)==cap['symbol_count'] and zlib.crc32(out.encode())==cap['crc32']
    return out+'|'+','.join(lex[c] for c in d['symbols'])

def trajectory_forge(head, files):
    import itertools
    d=json.loads(files['tracks.json']);frames=sorted(d['frames'],key=lambda r:r['tick'])
    points=[(r['tick'],set(map(tuple,r['points']))) for r in frames];x0,y0=d['anchored_position']
    vl,vh=d['velocity_bounds'];al,ah=d['acceleration_bounds']
    for vx,vy,ax,ay in itertools.product(range(vl,vh+1),range(vl,vh+1),range(al,ah+1),range(al,ah+1)):
        coords=[(x0+vx*t+ax*t*(t-1)//2,y0+vy*t+ay*t*(t-1)//2) for t,_ in points]
        if all(p in pts for p,(_,pts) in zip(coords,points)):
            return ','.join(map(str,(x0,y0,vx,vy,ax,ay)))+'|'+';'.join(f'{x},{y}' for x,y in coords)
    raise ValueError('No trajectory')

def glass_orchard(head, files):
    import io,itertools
    import numpy as np
    from PIL import Image
    d=json.loads(files['plate-card.json']);colors=d['fiducial_bgr'];parts=[]
    def read(name):
        return np.array(Image.open(io.BytesIO(files[name])).convert('RGB'))[:,:,::-1]
    for i in range(4):
        ref=read(f'plate-{i}-reference.bmp');exp=read(f'plate-{i}-exposed.bmp');h,w,_=ref.shape
        points=[list(map(tuple,np.argwhere(np.all(ref==col,axis=2)))) for col in colors]
        for origin,p1,p2 in itertools.product(*points):
            o=np.array(origin);u=np.array(p1)-o;v=np.array(p2)-o
            if not np.any(u) or np.dot(u,v)!=0 or np.dot(u,u)!=np.dot(v,v):continue
            if np.count_nonzero(u)!=1 or np.count_nonzero(v)!=1:continue
            coords=[o+x*u+y*v for y in range(1,16) for x in range(1,16)]
            if any(not(0<=y<h and 0<=x<w) for y,x in coords):continue
            for c in range(3):
                bits=[]
                for (x,y),(yy,xx) in zip(((x,y) for y in range(1,16) for x in range(1,16)),coords):
                    ch=(x+2*y+c)%3
                    bits.append(int(ref[yy,xx,ch]^exp[yy,xx,ch])&1)
                raw=bytes(sum(bits[j*8+k]<<(7-k) for k in range(8)) for j in range(26))
                if raw[0]<3 and raw[1]==20 and zlib.crc32(raw[:22])==int.from_bytes(raw[22:],'big'):
                    parts.append((raw[0],raw[2:22]))
    for seq in itertools.product(*(set(p for j,p in parts if j==i) for i in range(3))):
        raw=b''.join(seq)
        if zlib.crc32(raw)==d['combined_crc32']:return raw.decode('ascii')
    raise ValueError('No valid plates')

def projective_alphabet(head, files):
    import itertools
    d=json.loads(files['observations.json']);p=d['p']
    def proj(x,coef):
        a,b,c,e=coef
        if x==p:num,den=a,c
        else:num,den=a*x+b,c*x+e
        return p if den%p==0 else num*pow(den,-1,p)%p
    for pts in itertools.combinations(d['probes'],3):
        rows=[]
        for x,y in pts:
            u,v=(1,0) if x==p else (x,1)
            rows.append([u, v, 0, 0] if False else
                ([0,0,u,v] if y==p else [u,v,-y*u,-y*v]))
        for fixed in range(4):
            mat=[row[:fixed]+row[fixed+1:]+[(-row[fixed])%p] for row in rows]
            sol=modsolve(mat,3,p)
            if sol is None:continue
            coef=sol[:fixed]+[1]+sol[fixed:]
            a,b,c,e=coef
            if (a*e-b*c)%p==0:continue
            if sum(proj(x,coef)!=y for x,y in d['probes'])>9:continue
            inv=(e,-b,-c,a)
            msg=bytes(proj(y,inv) for y in d['target']).decode('ascii')
            if hashlib.sha256(msg.encode()).hexdigest()==d['answer_sha256']:return msg
    raise ValueError('No projective map')

SOLVERS = {
    'Glass Orchard: False Plates': glass_orchard,
    'Projective Alphabet': projective_alphabet,
    'Unglossed Register': unglossed_register,
    'Trajectory Forge': trajectory_forge,
    'Drift Register': drift_register,
    'Relative Datum': relative_datum,
    'Factory Interlock': factory_interlock,
    'Ivory Mosaic: Missing Runs': ivory_mosaic,
    'Matching Vault': matching_vault,
    'Alias Notebooks': alias_notebooks,
    'Single-Pass Itinerary': single_pass,
    'Signed Road Register': signed_road,
    'Exponent Ledger': exponent_ledger,
    'Nonlinear Parity': nonlinear_parity,
    'Sheared Codebook': sheared_codebook,
    'Broken Telegraph: Lost Codebook': broken_telegraph,
    'Fragment Pool': fragment_pool,
    'Unwritten Parities': unwritten_parities,
    'Mixed Radix': mixed_radix,
    'Carved Record Trail': carved_trail,
    'Circular Bloom: Repeated Islands': circular_bloom,
    'Congruence Matrix': congruence_matrix,
    'Clockwork Oracle: Scrambled Register Bus': clockwork_oracle,
    'Trellis Echo': trellis_echo,
    'Parity Cathedral: Twin Choirs': twin_choirs,
    'Interference Spectrum': interference_spectrum,
    'Textile Codec': textile_codec,
    'Perspective Survey': perspective_survey,
    'Subset Transcript': subset_transcript,
    'Two Half-Rounds': two_half_rounds,
    'Sable Grammar: Fractured Dialects': sable_grammar,
    'Numbered Shares': numbered_shares,
    'Serpentine Film': serpentine_film,
    'Latent Channel': latent_channel,
    'Column Cipher': column_cipher,
    'Anonymous Scans': anonymous_scans,
    'Hidden Dendrite': hidden_dendrite,
    'Last Logbook: Anonymous Media': last_logbook,
    'Anonymous Erasure Rows': anonymous_erasure,
    'Weighted Syntax': weighted_syntax,
    'Triangular Function': triangular_function,
    'Network Projection': network_projection,
    'Projection Calc': projection_calc,
    'The Twelve Notices': twelve_notices,
    'Causal Order': causal_order,
    'Red Dispatch: Shared Rig': red_dispatch,
    'Sealed Cargo': sealed_cargo,
    'Twofold Inventory': twofold_inventory,
    'Circular Multiplication': circular_multiplication,
    'Rotated Bit Bus': rotated_bit_bus,
    'Quiet Carrier: Overlapping Frames': quiet_carrier,
    'Prism Matrix': prism_matrix,
    'Binary Lattice': binary_lattice,
    'Mosaic of Salt: Damaged Tesserae': mosaic_salt,
    'Residue Chronicle': residue_chronicle,
    'Composite Register': composite_register,
    'Directory Rollback': directory_rollback,
    'Polyform Foundry': polyform_foundry,
    'Ghost Instrument: Coupled Sensors': ghost_sensors,
    'Drifted Public Clocks': drifted_clocks,
    'Balanced Severance': balanced_severance,
    'Redundant Delta Log': redundant_delta,
    'Masked Parity Volume': masked_parity,
    'Black Pendulum: Phantom Clock': black_pendulum,
    'Interaction Ghost': interaction_ghost,
    'Copper Ledger: Split Settlement': copper_ledger,
    'State Echo': state_echo,
    'Violet Transit: Curfew Network': violet_transit,
    'Stripe Morgue': stripe_morgue,
    'Blackout Timetable': blackout_timetable,
    'Postfix Scriptorium': postfix_scriptorium,
    'Coupled Placement': coupled_placement,
    'State Bus': state_bus,
    'Rational Refraction': rational_refraction,
    'Packed Oracle': packed_oracle,
    'Field of Mirrors': field_mirrors,
    'Phantom Choir: Detuned Pilot': audio_receiver,
    'Archive of Echoes: Broken Directory': directory,
    'Fragmented Seating': seating,
    'Residue Mirror': residue,
    'Phase Mesh': phase_mesh,
    'Threefold Budget': budget,
    'Meridian Ash: Broken Datum': meridian,
    'Overlapping Export': overlap,
    'Reversible Loom': reversible_loom,
    'Adjacent Powers': adjacent_powers,
    'Feedback Alphabet': feedback_alphabet,
    'Frozen Recurrence': frozen_recurrence,
    'Mutual Preference': mutual_preference,
    'Spectrum Card': spectrum_card,
    'Scarred Inscription': scarred_inscription,
    'Sequence Alignment': sequence_alignment,
    'Fractional Press': fractional_press,
    'Resonance Kernel': resonance_kernel,
}

def run():
    ss = sectors((ROOT/'Ashen_Testament.img').read_bytes())
    streams = dict(transport(ss))
    previous = dispatch(ss)
    for seq in sorted(streams):
        if seq == max(streams):
            pad = hashlib.shake_256(b'AT'+struct.pack('>I',seq)+previous.encode()).digest(len(streams[seq]))
            final = zlib.decompress(bytes(x^y for x,y in zip(streams[seq],pad))).decode('ascii')
            assert final.startswith('BYPASS_CTF{') and final.endswith('}')
            return final
        records = decrypt(seq, previous, streams[seq])
        missing = [h['record'] for h,f in records if h['record'] not in SOLVERS]
        if missing:
            return seq, records, missing
        answers = [SOLVERS[h['record']](h,f) for h,f in records]
        print(seq, [h['record'] for h,f in records], flush=True)
        previous = '\n'.join(answers)
    return previous

def history(ss):
    clocks = collections.defaultdict(list)
    fragments = collections.defaultdict(list)
    headers = collections.defaultdict(list)
    for s in ss:
        if s[:4] == b'CLK2':
            ref, local = struct.unpack_from('>II', s, 5)
            clocks[s[4]].append(local-ref)
        elif s[:4] == b'PLF2':
            fragments[s[4]].append((int.from_bytes(s[5:9], 'big'), s[9:25]))
        elif s[:4] == b'HIX2':
            seq = int.from_bytes(s[4:6], 'big')
            headers[seq].append(s[4:82])
    offsets = {m: collections.Counter(v).most_common(1)[0][0] for m,v in clocks.items()}
    recovered = []
    for seq, candidates in sorted(headers.items()):
        matches = []
        for h in set(candidates):
            tick = int.from_bytes(h[2:6], 'big')
            prev, digest = h[14:46], h[46:78]
            near = {m: [v for t,v in fragments[m] if abs(t-tick-offsets[m]) <= 5] for m in offsets}
            for a in near[0]:
                for b in near[1]:
                    for pair in (a+b, b+a):
                        payload = bytes(x^y for x,y in zip(pair, prev))
                        if hashlib.sha256(h[:46]+payload).digest() == digest:
                            matches.append((digest, prev, pair))
        matches = list(set(matches))
        recovered.append((seq, matches))
    return recovered

def recover_history(ss):
    choices = dict(history(ss))
    digest = ss[0][6:38]
    chain = []
    for seq in sorted(choices, reverse=True):
        rows = [r for r in choices[seq] if r[0] == digest]
        if len(rows) != 1:
            raise ValueError(f'Chain is ambiguous or broken at {seq}')
        _, prev, pair = rows[0]
        payload = bytes(a^b for a,b in zip(pair, prev))
        chain.append((seq, payload))
        digest = prev
    assert digest == bytes(32)
    return list(reversed(chain))

if __name__ == '__main__':
    print(run())
