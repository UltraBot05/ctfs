import json,collections,hashlib
j=json.load(open('p10/1_parallel-corpus.json'))
M=collections.defaultdict(collections.Counter)
def parse(u):
    r={}
    for w in u.split():
        if w.endswith(('il','or')) and w[:2] in('qu','za'): r['S' if w[:2]=='qu' else 'O']=(w[2:],'one' if w[-2:]=='il' else 'many')
        else:
            r['V']=w[:-2];r['T']={'um':'present','ak':'past','es':'future'}[w[-2:]]
    assert len(r)==4,(u,r);return r
for e in j['examples']:
    r=parse(e['utterance']);g=e['gloss'];assert r['S'][1]==g[1] or g[1]=='?',e;assert r['T']==g[5] or g[5]=='?'
    for key,v in ((('n',r['S'][0]),g[0]),(('v',r['V']),g[2]),(('n',r['O'][0]),g[3])):
        if v!='?': M[key][v]+=1
print('ambig',[(k,v) for k,v in M.items() if len(v)>1])
out=[]
for q in j['queries']:
    r=parse(q);f=lambda k:M[k].most_common(1)[0][0]
    out.append('-'.join([f(('n',r['S'][0])),r['S'][1],f(('v',r['V'])),f(('n',r['O'][0])),r['O'][1],r['T']]).lower())
a='|'.join(out);print(a[:200]);json.dump(a,open('a19.json','w'))
o=json.load(open('p10/2_observations.json'));cell={}
for st,rot,d in o['records']:
    d=d[-rot:]+d[:-rot] if rot else d
    for k,v in enumerate(d): assert cell.setdefault((st+k)%101,v)==v,'conflict'
a=','.join(str(cell[i]) for i in o['indices']);print(a,hashlib.sha256(a.encode()).hexdigest()==o['answer_sha256']);json.dump(a,open('a20.json','w'))
