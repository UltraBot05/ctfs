const L=JSON.parse(require('fs').readFileSync(0));const R=L.rows,H=R.length,W=R[0].length,TM=L.time_limit;
const NS=H*W*27*16;const P3=[1,3,9];const MV=[['D',1,0],['L',0,-1],['R',0,1],['U',-1,0],['W',0,0]];
let s0;for(let r=0;r<H;r++)for(let c=0;c<W;c++)if(R[r][c]=='S')s0=(r*W+c)*432;
function step(s,t,m){const p=Math.floor(s/432);let k=Math.floor(s%432/16),b=s%16;if(m==4)return[s,t+1];
 const r=(p/W|0)+MV[m][1],c=p%W+MV[m][2];if(r<0||c<0||r>=H||c>=W)return null;const x=R[r][c];if(x=='#')return null;const nt=t+(x=='~'?3:1);
 let i='abc'.indexOf(x);if(i>=0&&((k/P3[i]|0)%3)==0)k+=P3[i];i='ABC'.indexOf(x);if(i>=0){const q=(k/P3[i]|0)%3;if(q==0)return null;if(q==1)k+=P3[i]}
 i='1234'.indexOf(x);if(i>=0)b^=1<<i;if(x=='!'&&b!=15)return null;if(x=='%'&&(b&5)!=5)return null;if(x=='?'&&nt%5>1)return null;if(x=='X'&&(k!=26||b!=15))return null;
 return[(r*W+c)*432+k*16+b,nt]}
const F=[];for(let t=0;t<=TM+3;t++)F.push(new Uint8Array(NS));F[0][s0]=1;let T=-1,ex=-1;
for(let t=0;t<=TM&&T<0;t++){for(let s=0;s<NS;s++)if(F[t][s]){const p=Math.floor(s/432);if(R[p/W|0][p%W]=='X'){T=t;ex=s;break}for(let m=0;m<5;m++){const q=step(s,t,m);if(q)F[q[1]][q[0]]=1}}}
if(T<0){console.log('none');process.exit()}
const G=[];for(let t=0;t<=T+3;t++)G.push(new Uint8Array(NS));G[T][ex]=1;
for(let t=T-1;t>=0;t--)for(let s=0;s<NS;s++)if(F[t][s])for(let m=0;m<5;m++){const q=step(s,t,m);if(q&&q[1]<=T&&G[q[1]][q[0]]){G[t][s]=1;break}}
let s=s0,t=0,o='';while(t<T)for(let m=0;m<5;m++){const q=step(s,t,m);if(q&&q[1]<=T&&G[q[1]][q[0]]){o+=MV[m][0];[s,t]=q;break}}
console.log(T+'|'+o);
