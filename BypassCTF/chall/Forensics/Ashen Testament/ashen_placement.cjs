const d=JSON.parse(require('fs').readFileSync(0,'utf8'));
const n=d.placement.length, P=d.placement,D=d.distance,W=d.interaction;
let best=Infinity, ans=null, count=0;
const order=Array.from({length:n},(_,i)=>i).sort((a,b)=>P[a].filter(x=>x!==null).length-P[b].filter(x=>x!==null).length || W[b].reduce((x,y)=>x+y,0)-W[a].reduce((x,y)=>x+y,0));
let a=Array(n).fill(-1);
function visit(k,mask,cost){
 if(cost>best)return;
 if(k===n){if(cost<best){best=cost;ans=a.slice();count=1;}else count++;return;}
 let lower=0;
 for(let z=k;z<n;z++){
  let i=order[z],v=Infinity;
  for(let j=0;j<n;j++)if(!(mask>>j&1)&&P[i][j]!==null){
   let c=P[i][j];
   for(let t=0;t<k;t++){let h=order[t];c+=W[i][h]*D[j][a[h]];}
   if(c<v)v=c;
  }
  lower+=v;
 }
 if(cost+lower>best)return;
 let i=order[k],opts=[];
 for(let j=0;j<n;j++)if(!(mask>>j&1)&&P[i][j]!==null){
  let c=P[i][j];for(let t=0;t<k;t++){let h=order[t];c+=W[i][h]*D[j][a[h]];}
  opts.push([c,j]);
 }
 opts.sort((a,b)=>a[0]-b[0]);
 for(let [c,j] of opts){a[i]=j;visit(k+1,mask|1<<j,cost+c);a[i]=-1;}
}
visit(0,0,0); console.log(JSON.stringify([ans,best,count]));
