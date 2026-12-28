from drv import *
d=json.load(open('p16.json'))['data'];p=d['p']
M=[r+[b] for r,b in zip(d['A'],d['b'])]+[[0]*7+[1]];v=d['initial']+[1];e=d['steps']
while e:
    if e&1: v=[sum(a*b for a,b in zip(r,v))%p for r in M]
    M=[[sum(a*b for a,b in zip(r,c))%p for c in zip(*M)] for r in M];e>>=1
step(17,v[:7])
