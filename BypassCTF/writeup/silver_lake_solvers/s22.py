from drv import *
d=json.load(open('p22.json'))['data'];S={(0,0):(0,[])}
for ch in d['choices']:
    n={}
    for (a,b),(v,o) in S.items():
        for i,(x,y,w) in enumerate(ch):
            k=(a+x,b+y);z=(v-w,o+[i])
            if k[0]<=d['material_budget'] and k[1]<=d['staff_budget'] and (k not in n or z<n[k]):n[k]=z
    S=n
v,o=min(S.values());step(23,[-v,o])
