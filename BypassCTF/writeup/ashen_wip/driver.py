#!/usr/bin/env python3
"""Ashen Testament chain driver. Decrypts PLX4 layer streams, parses PLR4 records,
dispatches each record to a solver (solvers.py), chains canonical answers to next layer.
Usage: python -I driver.py <img> [max_layer]
Answers persisted to answers_layers.json (list of per-layer answer lists)."""
import sys, os, struct, zlib, hashlib, json
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import solvers

IMG=sys.argv[1]
MAXL=int(sys.argv[2]) if len(sys.argv)>2 else 55
HERE=os.path.dirname(os.path.abspath(__file__))
ANSF=os.path.join(HERE,'answers_layers.json')
DISPATCH='DISPATCH-84FB9CCE9CC18DAB6F7C19E1EE1869C4F111ABEA6723CC54'

data=open(IMG,'rb').read(); SEC=512
streams=defaultdict(dict)
for i in range(len(data)//SEC):
    s=data[i*SEC:(i+1)*SEC]
    if s[:4]==b'PLX4':
        f1,idx,cnt,ln=struct.unpack('>HHHH',s[4:12]); crc=struct.unpack('>I',s[12+ln:16+ln])[0]
        if zlib.crc32(s[:12+ln])&0xffffffff==crc: streams[f1][idx]=s[12:12+ln]
blobs={f1:b''.join(streams[f1][k] for k in sorted(streams[f1])) for f1 in streams}
NSTREAMS=max(blobs) if blobs else 0

def decrypt(seq, prev):
    b=blobs[seq]
    ks=hashlib.shake_256(b'AT'+struct.pack('>I',seq)+prev.encode()).digest(len(b))
    return zlib.decompress(bytes(c^k for c,k in zip(b,ks)))

def parse_layer(raw):
    """PLR4 then repeat [u32be spec_len | u32be member_count | spec_json | members]."""
    assert raw[:4]==b'PLR4', raw[:8]
    i=4; recs=[]
    while i<len(raw):
        spec_len=struct.unpack('>I',raw[i:i+4])[0]; i+=4
        ncnt=struct.unpack('>I',raw[i:i+4])[0]; i+=4
        spec=json.loads(raw[i:i+spec_len]); i+=spec_len
        members={}
        for _ in range(ncnt):
            nl=struct.unpack('>H',raw[i:i+2])[0]; dl=struct.unpack('>I',raw[i+2:i+6])[0]
            name=raw[i+6:i+6+nl].decode(); dstart=i+6+nl
            members[name]=raw[dstart:dstart+dl]; i=dstart+dl
        recs.append({'title':spec.get('record'),'spec':spec.get('specification',''),'raw_spec':spec,'members':members})
    assert i==len(raw), "parse end %d != %d"%(i,len(raw))
    return recs

def load_answers():
    return json.load(open(ANSF)) if os.path.exists(ANSF) else []
def save_answers(lst):
    json.dump(lst,open(ANSF,'w'),indent=0)

def prev_for(seq, LAY):
    if seq==1: return DISPATCH
    return '\n'.join(LAY[seq-2])

def main():
    LAY=load_answers()
    for seq in range(1, MAXL+1):
        if seq-1 < len(LAY):
            continue  # already solved
        prev=prev_for(seq, LAY)
        raw=decrypt(seq, prev)
        recs=parse_layer(raw)
        print("=== LAYER %d: %d records ==="%(seq,len(recs)))
        answers=[]
        for r in recs:
            title=r['title']
            fn=solvers.REGISTRY.get(title)
            if fn is None:
                print("  [UNSOLVED] %r members=%s"%(title,list(r['members'])))
                print("    spec:",r['spec'][:400])
                # dump members for inspection
                dd=os.path.join(HERE,'layer%d_%s'%(seq,title.replace(' ','_').replace(':','').replace('/','_')))
                os.makedirs(dd,exist_ok=True)
                for mn,mb in r['members'].items():
                    open(os.path.join(dd,mn.replace('/','_')),'wb').write(mb)
                json.dump({k:(v if not isinstance(v,(dict,list)) else v) for k,v in r['raw_spec'].items()},
                          open(os.path.join(dd,'_spec.json'),'w'),indent=1)
                print("    dumped to",dd)
                save_answers(LAY)
                print(">>> STOP: write solver for %r, rerun."%title); return
            ans=fn(r['spec'], r['members'], r['raw_spec'])
            print("  [OK] %s -> %d chars"%(title,len(ans)))
            answers.append(ans)
        LAY.append(answers); save_answers(LAY)
        if seq==NSTREAMS or len(blobs.get(seq+1,b''))==0:
            print("LAST LAYER reached at seq",seq);
    # terminal
    print("\nAll available layers solved. LAY has",len(LAY),"layers.")
    if len(LAY)>=1:
        print("last layer answers:",LAY[-1])

if __name__=='__main__':
    main()
