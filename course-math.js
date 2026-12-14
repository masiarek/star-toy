// The largest modulus here is 59183. Every reduced product fits exactly in a Number.
function power(base, exponent, p) {
  let v = 1;
  for (let i = 0; i < exponent; i++) v = v * base % p;
  return v;
}
function multiply(values, p) {
  return values.reduce((a,b) => a*b % p, 1);
}
function encodePair(m, r, {p,g,h}, eg=false) {
  return [power(g,r,p), power(eg?h:g,m,p)*power(h,r,p)%p];
}
function combine(pairs,p) {
  return [0,1].map(i=>multiply(pairs.map(pair=>pair[i]),p));
}
function opening([a,b], {p,g,keys}, bound) {
  const shares=keys.map(key=>power(a,key,p));
  const mask=multiply(shares,p), inverse=power(mask,p-2,p), code=b*inverse%p;
  let value=1;
  for(let total=0; total<=bound; total++){
    if(value===code) return {shares,mask,inverse,code,total};
    value=value*g%p;
  }
  throw Error("No total in the permitted interval");
}
const tiny={p:23,g:4,h:18,keys:[3]};
const group={p:2039,g:4,keys:[211,457,890]};
group.h=multiply(group.keys.map(x=>power(group.g,x,group.p)),group.p);

// Three synthetic ballots. The slot order and toy-v1 rules follow the Python simulator.
function election(rows,flip=false){
  const n=rows[0].length, slots=Array.from({length:n},(_,i)=>[i]);
  for(let i=0;i<n;i++) for(let j=i+1;j<n;j++) slots.push([i,j],[j,i]);
  const opened=[];
  const encrypted=slots.map(([i,j],k)=>rows.map((row,v)=>{
    let m=j===undefined?row[i]:Number(row[i]>row[j]);
    if(flip && v===0 && i+j===1) m=Number(i===1);
    return encodePair(m,101+v*slots.length+k,group);
  }));
  function read(k){
    const pair=combine(encrypted[k],group.p);
    const result=opening(pair,group,rows.length*(k<n?5:1));
    opened.push({slot:slots[k],pair,total:result.total});
    return result.total;
  }
  const compare=(i,j)=>read(slots.findIndex(([a,b])=>a===i && b===j));
  const totals=Array.from({length:n},(_,i)=>read(i));
  const order=totals.map((_,i)=>i).sort((i,j)=>totals[j]-totals[i]);
  const cutoff=order.filter(i=>totals[i]===totals[order[1]]);
  const result={totals,opened,encrypted,slots,winner:null,reason:''};
  if(cutoff.length>2) return {...result,reason:'Three or more candidates tie at the cutoff. The toy stops.'};
  let [i,j]=order;
  if(totals[i]!==totals[j] && cutoff.length===2){
    const [a,b]=cutoff, diff=compare(a,b)-compare(b,a);
    if(!diff)return {...result,reason:'The tie for second place survives a direct comparison. The toy stops.'};
    j=diff>0?a:b;
    result.reason='A direct comparison broke the tie for second place.';
  }
  const x=compare(i,j),y=compare(j,i);
  result.finalists=[i,j];
  result.runoff=[x,y,rows.length-x-y];
  const diff=x-y || totals[i]-totals[j];
  if(x===y) result.reason+=diff?' The tied runoff goes to the higher score.':' Both runoff and scores tie. The toy stops.';
  if(diff)result.winner=diff>0?i:j;
  return result;
}
