'use strict';
(function(){
const median=v=>{if(!v.length)return null;const w=[...v].sort((a,b)=>a-b),i=Math.floor(w.length/2);return (w[i]+w[Math.ceil(w.length/2)-1])/2;};
const groups=rows=>{const g=new Map;for(const x of rows){if(!g.has(x.group))g.set(x.group,[]);g.get(x.group).push(x.mid);}return [...g.values()].map(median);};
function evaluate(input,{age=15,band=7,quorum=3,exclude='',tier='all',mode='active'}={}){
 const data=input.map(f=>({...f,status:!f.valid?'Invalid':f.feed===exclude?'Excluded':tier==='core'&&f.tier!=='core'?'Outside tier':mode==='active'&&f.age>age?'Stale':'Admitted'}));
 const center=median(groups(data.filter(f=>f.status==='Admitted')));
 for(const f of data){f.bps=center===null?null:(f.mid-center)*10000/center;if(f.status==='Admitted'&&Math.abs(f.mid-center)*10000>band*center)f.status='Outside band';}
 const keep=groups(data.filter(f=>f.status==='Admitted'));
 return {data,center,rate:keep.length>=quorum?median(keep):null,groups:keep.length};
}
globalThis.QUOTE_RULES={evaluate};
if(typeof module==='object')module.exports={evaluate};
})();
