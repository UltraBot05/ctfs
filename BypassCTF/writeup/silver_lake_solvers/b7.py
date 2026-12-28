from a0 import *
d=json.load(open('w7.json',encoding='utf-8'))['cases'];j=d[0]['observations'][0]['json']
F=[(f['tick'],{tuple(p) for p in f['points']}) for f in j['frames']];x0,y0=j['anchored_position']
R=range(j['velocity_bounds'][0],j['velocity_bounds'][1]+1);Q=range(j['acceleration_bounds'][0],j['acceleration_bounds'][1]+1)
pos=lambda p,v,a,t:p+v*t+a*t*(t-1)//2
sol=[(vx,vy,ax,ay) for vx in R for vy in R for ax in Q for ay in Q if all((pos(x0,vx,ax,t),pos(y0,vy,ay,t)) in s for t,s in F)]
print(sol);vx,vy,ax,ay=sol[0]
a1=f"{x0},{y0},{vx},{vy},{ax},{ay}|"+';'.join(f"{pos(x0,vx,ax,t)},{pos(y0,vy,ay,t)}" for t,_ in F)
h=d[1]['observations'][0]['json'];TC,EC,O=h['transition_cost'],h['emission_cost'],h['observations'];K=len(TC);n=len(O)
B=[[0 if s==h['terminal'] else 10**9 for s in range(K)]]  # B[i][s]=cost from obs i.. given state at i is s (excluding entering cost)
for i in range(n-1,0,-1):
    nx=B[0];B.insert(0,[min(TC[s][t]+EC[t][O[i]]+nx[t] for t in range(K)) for s in range(K)])
p=h['start'];path=[];tot=0
for i in range(n):
    c=lambda t:TC[p][t]+EC[t][O[i]]+B[i][t];m=min(c(t) for t in range(K));t=min(t for t in range(K) if c(t)==m)
    if i==0:tot=m
    path.append(t);p=t
a2=f"{tot}|"+''.join(h['states'][s] for s in path)
print(a1);print(a2);go(8,[a1,a2])
