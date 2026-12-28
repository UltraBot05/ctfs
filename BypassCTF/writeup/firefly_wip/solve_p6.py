import struct, json
raw=open('rec3.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
lc=recs[1]['observations'][0]['json']
ST=lc['states']; T=lc['transition_cost']; E=lc['emission_cost']
start=lc['start']; term=lc['terminal']; obs=lc['observations']
n=len(ST)
INF=float('inf')
# dp[j]=(cost,path)
dp=[(INF,None)]*n
for j in range(n):
    dp[j]=(T[start][j]+E[j][obs[0]], ST[j])
for t in range(1,len(obs)):
    nd=[(INF,None)]*n
    for j in range(n):
        best=(INF,None)
        for i2 in range(n):
            if dp[i2][0]==INF: continue
            c=dp[i2][0]+T[i2][j]
            cand=(c, dp[i2][1]+ST[j])
            if cand<best: best=cand
        nd[j]=(best[0]+E[j][obs[t]], best[1])
    dp=nd
cost,path=dp[term]
ans='%d|%s'%(cost,path)
print('observations len',len(obs),'cost',cost)
print('path',path)
print('ANSWER:',ans)
open('ans6.txt','w').write(ans)
