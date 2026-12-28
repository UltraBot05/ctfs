import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
random.seed(1); a,b=load(6); C=obs(a); Q=obs(a,1); h=bytes.fromhex
s,ex,m=vm([(h(t['before']),t['instructions'],h(t['exported_after'])) for t in C['compound_traces']],Q['instructions'],h(Q['exported_terminal']))
finish(6,[f"{s.hex()}|{','.join(map(str,ex))}|{','.join(f'{o}:{m[o]}' for o in sorted(m))}",ghost(obs(b))])
