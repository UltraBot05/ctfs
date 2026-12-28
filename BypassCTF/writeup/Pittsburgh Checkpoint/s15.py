import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
a,b=load(15); j=obs(a); T=j['transition_cost'];E=j['emission_cost'];O=j['observations'];S8=range(len(T)); INF=10**9
D=[[0 if s==j['terminal'] else INF for s in S8]]   # cost to go after the last symbol
for o in reversed(O): D.append([min(T[i][k]+E[k][o]+D[-1][k] for k in S8) for i in S8])
D.reverse(); s=j['start'];p=''
for t,o in enumerate(O): s=min(k for k in S8 if T[s][k]+E[k][o]+D[t+1][k]==D[t][s]); p+=j['states'][s]
j=obs(b); M={(s,o):(i,n) for s,i,o,n in j['probes']}; s=0;m=''
for o in j['target']: i,s=M[s,o]; m+=str(i)
finish(15,[f"{D[0][load(15)[0]['observations'][0]['json']['start']]}|{p}",m])
