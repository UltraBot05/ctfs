exec(open('r.py').read())
n,R,J=cur()
e,o=J
F={'ADD':lambda a,b:(a+b)&255,'SUB':lambda a,b:(a-b)&255,'MUL':lambda a,b:(a*b)&255,'XOR':lambda a,b:a^b,
 'ROL':lambda a,b:((a<<(b%8))|(a>>(8-b%8)))&255,'MIX':lambda a,b:(3*a+5*b)&255}
def ev(x,M):
    s=[]
    for t in x:
        if isinstance(t,str): b=s.pop();a=s.pop();s.append(M[t](a,b))
        else: s.append(t)
    assert len(s)==1; return s[0]
for perm in itertools.permutations(F):
    M={t:F[p] for t,p in zip(e['operators'],perm)}
    if sum(ev(c['expression'],M)!=c['result'] for c in e['calibration'])<=e['faults']:
        m=bytes(ev(x,M) for x in e['program'])
        if zlib.crc32(m)==e['crc32']: a1=m.decode()+'|'+','.join(f'{t}:{p}' for t,p in sorted(zip(e['operators'],perm)));break
P={}
for x,y,z in o['probes']: P.setdefault(y,collections.Counter())[z]+=1
print({k:v for k,v in P.items() if len(v)>1}, len(P))
p={k:v.most_common(1)[0][0] for k,v in P.items()}
inv={v:k for k,v in p.items()}
a2=','.join(str(inv[t]) for t in o['target'])
print(hashlib.sha256(a2.encode()).hexdigest()==o['answer_sha256'])
save(a1,a2)
