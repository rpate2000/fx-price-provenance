'use strict';
const form=document.querySelector('form'),change=document.querySelector('#change');
const named={day:'Session',pair:'Currency pair',sec:'Snapshot second',age:'Max quote age',band:'Outlier band',quorum:'Independent groups',tier:'Supplier universe',exclude:'Excluded feed'};
let selected,last;
function chronology(rows,settings){
 const lanes=document.querySelector('#arrival-lanes');
 const max= Math.max(20,settings.age+3,...rows.map(f=>f.age+3));
 const shifted=last&&['day','pair','sec'].some(key=>last.s[key]!==settings[key]);
 const pos=n=>100*(n+max)/max;
 const freshness=pos(-settings.age), final=100;
 document.querySelector('#arrival-start').textContent='−'+max+' s';
 document.querySelector('#arrival-end').textContent='As-of · 0 s';
 const fragment=document.createDocumentFragment();
 function mark(parent,klass,x){
   const e=document.createElement('i');e.className=klass;e.style.left=x+'%';parent.append(e);return e;
 }
 for(const row of rows){
   const li=document.createElement('li');li.className='arrival-lane';
   const name=document.createElement('strong');name.textContent=row.feed;
   const plot=document.createElement('div');plot.className='arrival-plot';plot.setAttribute('aria-hidden','true');
   const text=document.createElement('span');text.className='arrival-txt';text.textContent=row.status;
   const sr=document.createElement('span');sr.className='arrival-sr';sr.textContent=' Group '+(row.group+1)+'. Quote at T+'+row.quote_time+' seconds, arrived at T+'+row.arrived+' seconds. Age '+row.age+' seconds, limit '+settings.age+' seconds.';
   mark(plot,'arrival-cut freshness-cut',freshness);mark(plot,'arrival-cut asof-cut',final);
   const origin=pos(row.quote_time-settings.sec), destination=pos(row.arrived-settings.sec);
   const bar=mark(plot,'arrival-transfer',origin);bar.style.width=(destination-origin)+'%';
   mark(plot,'quote-dot',origin);mark(plot,'arrival-square',destination);
   li.dataset.state=row.status==='Admitted'?'admitted':row.status==='Stale'?'stale':'rejected';
   li.title='Quote '+(row.quote_time-settings.sec)+' s; arrival '+(row.arrived-settings.sec)+' s relative to cut. '+row.status+'.';
   li.append(name,plot,text,sr);fragment.append(li);
 }
 lanes.replaceChildren(fragment);
 if(shifted&&!matchMedia('(prefers-reduced-motion: reduce)').matches){
  for(const bar of lanes.querySelectorAll('.arrival-transfer'))bar.animate?.([{opacity:.38,scale:'.3 1'},{opacity:1,scale:'1 1'}],{duration:340,easing:'ease-out'});
 }
}
const val=x=>x===null?'—':(x/1e6).toFixed(6);
function read(){const o=Object.fromEntries(new FormData(form));for(const k of ['sec','age','band','quorum'])o[k]=Number(o[k]);return o;}
function show(event,reset=false){
 if(!form.checkValidity())return;
 const s=read(),out=QUOTE_RULES.evaluate(QUOTE_FIXTURE[s.day+'|'+s.pair][s.sec],s);
 chronology(out.data,s);
 const held=out.rate===null;
 document.querySelector('.brief').dataset.hold=held;
 document.querySelector('#result').textContent=held?'Hold the rate':'Release · '+val(out.rate);
 document.querySelector('#reason').textContent=out.groups+' eligible independent groups; '+s.quorum+' required. '+(out.center===null?'No provisional centre.':'Provisional centre: '+val(out.center)+'.');
 document.querySelector('#snapshot').textContent=s.pair+' · Session '+String.fromCharCode(65+Number(s.day))+' · T+'+s.sec+' s';
 const t=document.querySelector('#quotes');t.replaceChildren();
 const range=Math.max(10,(s.band*1.35),...out.data.map(x=>Math.abs(x.bps??0)));
 const pos=b=>50+45*b/range;
 for(const row of out.data){
  const tr=document.createElement('tr');
  for(const [i,value] of [row.feed+' / '+(row.group+1),row.age+' s',val(row.mid),'',row.status].entries()){
   const td=document.createElement('td');td.textContent=value;
   if(i===3&&row.bps!==null){
    const d=document.createElement('div');d.className='mark';td.append(d);
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 100 18');svg.setAttribute('aria-hidden','true');
    const draw=(name,attrs)=>{const x=document.createElementNS(svg.namespaceURI,name);for(const [k,v] of Object.entries(attrs))x.setAttribute(k,v);svg.append(x);};
    draw('rect',{x:pos(-s.band),y:1,width:pos(s.band)-pos(-s.band),height:16});
    for(const q of [pos(-s.band),50,pos(s.band)])draw('line',{x1:q,x2:q,y1:1,y2:17});
    draw('circle',{cx:pos(row.bps),cy:9,r:3.9,class:row.status==='Admitted'?'':'reject'});
    const text=document.createElement('span');text.textContent=(row.bps>=0?'+':'')+row.bps.toFixed(2)+' bps';d.append(svg,text);
   } else if(i===3)td.textContent='—';
   if(i===4&&row.status!=='Admitted')td.className='negative';
   tr.append(td);
  }t.append(tr);
 }
 const key=event?.target?.name;
 const pretty=(k,v)=>k==='day'?String.fromCharCode(65+Number(v)):v===''?'None':v;
 const previous=last?.out;
 let kind=reset?'Reset to baseline':key?(['day','pair','sec','tier','exclude'].includes(key)?'Scope: ':'Policy: ')+named[key]+': '+pretty(key,last?.s[key])+' → '+pretty(key,s[key]):'Baseline shown';
 const number=held?'Held':val(out.rate);
 const old=previous?.rate===null?'Held':previous?val(previous.rate):null;
 change.textContent=kind+'. Rate '+(old&&old!==number?old+' → ':'')+number+'; eligible groups '+(previous&&previous.groups!==out.groups?previous.groups+' → ':'')+out.groups+(previous&&old===number&&previous.groups===out.groups?' (both unchanged).':'.');
 selected={s,out};last={s,out};
}
form.addEventListener('input',e=>show(e));
form.addEventListener('submit',e=>e.preventDefault());
form.addEventListener('reset',()=>setTimeout(()=>show(null,true),0));
document.querySelector('#export').addEventListener('click',()=>{
 const {s,out}=selected, header=['session','pair','as_of_second','max_age','band_bps','quorum','universe','exclude','feed','group','tier','quote_time','arrived','age','mid_millionths','deviation_bps','decision','eligible_groups','reference_rate'];
 const lines=out.data.map(f=>[s.day,s.pair,s.sec,s.age,s.band,s.quorum,s.tier,s.exclude,f.feed,f.group+1,f.tier,f.quote_time,f.arrived,f.age,f.mid,f.bps?.toFixed(4)??'',f.status,out.groups, out.rate===null?'HOLD':val(out.rate)].join(','));
 const url=URL.createObjectURL(new Blob([[header.join(','),...lines].join('\n')+'\n'],{type:'text/csv'}));
 const a=document.createElement('a');a.href=url;a.download='synthetic-fx-evidence.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
show();
