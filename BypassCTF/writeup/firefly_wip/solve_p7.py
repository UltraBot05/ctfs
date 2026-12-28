import struct, json, numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
raw=open('rec4.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
pc=recs[0]['observations'][0]['json']
W=pc['width'];H=pc['height'];MC=pc['max_cell'];F=pc['faults']
rt=pc['row_totals'];ct=pc['column_totals'];meas=pc['measurements']
NG=W*H; NM=len(meas); NV=NG+NM
Mbig=400
c=np.zeros(NV); c[NG:]=1  # minimize sum e
# equality: row/col totals
Aeq=[]; beq=[]
for r in range(H):
    row=np.zeros(NV)
    for cc in range(W): row[r*W+cc]=1
    Aeq.append(row); beq.append(rt[r])
for cc in range(W):
    col=np.zeros(NV)
    for r in range(H): col[r*W+cc]=1
    Aeq.append(col); beq.append(ct[cc])
Aeq=np.array(Aeq); beq=np.array(beq)
# inequalities: mask.g - M e <= reading ; -mask.g - M e <= -reading
Aub=[]; bub=[]
for k,m in enumerate(meas):
    mask=np.array(m['mask']); rd=m['reading']
    row=np.zeros(NV); row[:NG]=mask; row[NG+k]=-Mbig
    Aub.append(row); bub.append(rd)
    row2=np.zeros(NV); row2[:NG]=-mask; row2[NG+k]=-Mbig
    Aub.append(row2); bub.append(-rd)
Aub=np.array(Aub); bub=np.array(bub)
cons=[LinearConstraint(Aeq,beq,beq), LinearConstraint(Aub,-np.inf,bub)]
lb=np.concatenate([np.zeros(NG),np.zeros(NM)]); ub=np.concatenate([np.full(NG,MC),np.ones(NM)])
res=milp(c=c,constraints=cons,integrality=np.ones(NV),bounds=Bounds(lb,ub))
print('status',res.status,'obj(min viol)',res.fun)
x=np.round(res.x).astype(int)
g=x[:NG]; e=x[NG:]
grid=''.join(str(v) for v in g)
damaged=sorted(meas[k]['id'] for k in range(NM) if e[k]==1)
print('grid',grid)
print('damaged',damaged,'count',len(damaged))
# verify
for r in range(H): assert sum(g[r*W:r*W+W])==rt[r]
for cc in range(W): assert sum(g[r*W+cc] for r in range(H))==ct[cc]
viol=[meas[k]['id'] for k in range(NM) if int(np.dot(g,meas[k]['mask']))!=meas[k]['reading']]
print('actual violations',viol)
ans=grid+'|'+','.join(damaged)
print('ANSWER:',ans); open('ans7.txt','w').write(ans)
