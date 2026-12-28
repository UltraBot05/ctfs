from drv import *
d=json.load(open('p31.json'))['data'];n=d['nodes'];R=[{i} for i in range(n)]
for _ in range(n):
    for a,b in d['edges']:R[a]|=R[b]
C=[]
for i in range(n):
    if not any(i in c for c in C):C.append([j for j in range(n) if j in R[i] and i in R[j]])
w={x:i for i,c in enumerate(C) for x in c}
step(32,[C,[list(x) for x in sorted({(w[a],w[b]) for a,b in d['edges'] if w[a]!=w[b]})]])
