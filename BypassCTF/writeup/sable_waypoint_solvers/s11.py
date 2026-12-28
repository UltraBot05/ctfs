from drv import *
import networkx as nx,itertools
a,b=load(11);a=a['reservoir.json'];b=b['tracks.json']
G=nx.MultiDiGraph();n=a['nodes'];d=a['demand'];G.add_nodes_from(range(n));G.nodes[0]['demand']=-d;G.nodes[n-1]['demand']=d
for i,u,v,c,w in a['edges']:G.add_edge(u,v,key=i,capacity=c,weight=w)
c,f=nx.network_simplex(G);L=sorted((k,x) for u in f for v in f[u] for k,x in f[u][v].items() if x)
A1=f"{c}|"+','.join(f'{k}:{x}' for k,x in L)
x0,y0=b['anchored_position'];F=[(z['tick'],set(map(tuple,z['points']))) for z in b['frames']]
V=range(b['velocity_bounds'][0],b['velocity_bounds'][1]+1);A=range(b['acceleration_bounds'][0],b['acceleration_bounds'][1]+1);S=[]
for vx,ax in itertools.product(V,A):
    X=[x0+vx*t+ax*t*(t-1)//2 for t,_ in F]
    if not all(any(p[0]==x for p in P) for x,(_,P) in zip(X,F)):continue
    for vy,ay in itertools.product(V,A):
        p=[(x,y0+vy*t+ay*t*(t-1)//2) for x,(t,_) in zip(X,F)]
        if all(q in P for q,(_,P) in zip(p,F)):S.append(f'{x0},{y0},{vx},{vy},{ax},{ay}|'+';'.join(f'{x},{y}' for x,y in p))
print(len(S))
go(11,[A1,S[0]])
