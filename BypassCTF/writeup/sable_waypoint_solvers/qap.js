const fs=require('fs');const P=JSON.parse(fs.readFileSync(0));const {distance:D,placement:C,interaction:W}=P;const n=D.length;
const INF=1e9;let best=INF,bs=[];const a=[];const used=Array(n).fill(false);
// inc[i][s]: cost of placing i at s given placed
const inc=C.map(r=>r.map(x=>x===null?INF:x));
function rec(k,c){if(k==n){if(c<best){best=c;bs=[a.slice()]}else if(c==best)bs.push(a.slice());return}
 let lb=c;for(let i=k;i<n;i++){let m=INF;for(let s=0;s<n;s++)if(!used[s]&&inc[i][s]<m)m=inc[i][s];lb+=m;if(lb>best)return}
 const o=[];for(let s=0;s<n;s++)if(!used[s]&&inc[k][s]<INF)o.push(s);o.sort((x,y)=>inc[k][x]-inc[k][y]);
 for(const s of o){const d=c+inc[k][s];if(d>best)break;used[s]=true;a.push(s);for(let i=k+1;i<n;i++)for(let t=0;t<n;t++)inc[i][t]+=W[k][i]*D[s][t];
  rec(k+1,d);for(let i=k+1;i<n;i++)for(let t=0;t<n;t++)inc[i][t]-=W[k][i]*D[s][t];a.pop();used[s]=false}}
rec(0,0);console.log(JSON.stringify([best,bs]));
