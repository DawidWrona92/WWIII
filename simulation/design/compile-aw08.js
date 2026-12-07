'use strict';
const {compile1985}=require('./compile1985');
const {FormationLedger}=require('../core/formation_ledger');
const {ensureIdentities}=require('../core/person_identity');
const {cards}=require('./unit-catalog-aw06.json');
const {vehicles}=require('./vehicle-catalog-1985.json');
const scenario=require('./scenario-1985.json');
const policy=require('./economy-aw08.json');
const scales=['company','reinforced','battalion'],sides=['US','VDV'];
const byId=new Map(cards.map(c=>[c.id,c]));
const byLegacy=new Map(cards.flatMap(c=>c.legacyCardIds.map(id=>[id,c])));
const byVehicle=new Map(vehicles.map(v=>[v.id,v]));
const clone=x=>JSON.parse(JSON.stringify(x));
const sideOf=c=>c.faction==='USA'?'US':'VDV';
const kindOf=c=>c.kind==='towed'?'team':c.kind;
const sum=(a,i)=>a.slice(0,i+1).reduce((s,n)=>s+n,0);
const validInt=n=>Number.isSafeInteger(n)&&n>=0;
function compileEconomy(scale,mode,seed=1985,design=policy,{includeReport=true}={}){
 const i=scales.indexOf(scale),econ=design.scales[scale];
 if(i<0||!['conquer','extraction'].includes(mode)||!econ||!validInt(econ.income)||!validInt(econ.cap)||!validInt(econ.duration[mode])||sides.some(s=>!validInt(econ.start[s])||econ.start[s]>econ.cap))throw Error('Invalid economy');
 const base=compile1985(scale,mode,seed),m=clone(base.manifest);
 m.id='aw08-'+scale+'-'+mode;m.classification='experimental_domain_only_not_combat_ready';
 m.duration=econ.duration[mode];m.rpCap=econ.cap;m.rpPerMinute=econ.income;m.accounts=clone(econ.start);m.command={schema:1,setupSeconds:design.setupSeconds};
 const original=m.units.map(clone),oldSlots=m.personnel.slots,oldPeople=m.personnel.people,ord=new Map(),poolCaps={},allocations={};
 const addPool=(pool)=>{if(pool)poolCaps[pool]=(poolCaps[pool]||0)+1;};
 function setCard(u,c){
  if(!c||sideOf(c)!==u.side||c.combatReady!==false||c.callable!==false)throw Error('Unapproved card '+u.type);
  if(c.vehiclePool){const v=byVehicle.get(c.id);if(!v||v.decision!=='admit'||v.priority!=='primary'||v.poolId!==c.vehiclePool)throw Error('Vehicle gate');}
  u.type=c.id;u.label=c.label;u.kind=kindOf(c);u.billets=c.headcount;u.origin=c.origin;u.nation=c.nation;u.historyClass=c.classification;u.vehiclePool=c.vehiclePool;u.combatReady=false;u.domainOnly=true;
  allocations[c.id]=(allocations[c.id]||0)+1;
 }
 for(const u of m.units){
  const c=byLegacy.get(u.type);if(!c)throw Error('Missing canonical card '+u.type);
  const n=(ord.get(c.id)||0)+1;ord.set(c.id,n);const target=design.configurationByOrdinal[c.id]?.[n]??c.id,selected=byId.get(target);
  if(!selected||selected.vehiclePool!==c.vehiclePool||target!==c.id&&(!c.vehiclePool||u.initial==='active'))throw Error('Illegal pool conversion '+u.id);
  addPool(c.vehiclePool);const oldCost=u.cost;setCard(u,selected);u.cost=oldCost+(target===c.id?0:18*Math.max(0,selected.headcount-c.headcount));
 }
 for(const sw of design.startingActiveSwaps||[]){
  const outU=m.units.find(u=>u.side===sw.side&&u.type===sw.fromActive&&u.initial==='active');
  const inU=m.units.find(u=>u.side===sw.side&&u.type===sw.toActive&&u.initial==='reserve');
  if(outU&&inU){outU.initial='reserve';outU.unlock=0;inU.initial='active';}
 }
 const extraIds=new Set();
 for(const a of design.additional){
  const c=byId.get(a.id);
  if(!c||extraIds.has(a.id)||allocations[a.id]||!Array.isArray(a.counts)||a.counts.length!==3||!a.counts.every(validInt)||!validInt(a.price)||!validInt(a.unlock)||c.vehiclePool&&c.vehiclePool!==c.id)throw Error('Invalid additional allocation '+a.id);
  extraIds.add(a.id);let n=0;const side=sideOf(c);
  for(let j=0;j<=i;j++)for(let k=0;k<a.counts[j];k++){
   const id=side+':aw08:'+a.id+':'+String(++n).padStart(3,'0'),kind=kindOf(c);
   const u={id,side,group:side+':'+a.group+':'+scales[j],type:c.id,label:c.label,kind,initial:'reserve',cost:a.price,unlock:a.unlock,travel:{infantry:20,team:25,vehicle:30,air:45}[kind],billets:c.headcount,asset:kind==='infantry'?null:'equipment:'+id};
   setCard(u,c);m.units.push(u);addPool(c.vehiclePool);
  }
 }
 // Pool audit uses one permanent asset per physical unit; no mission variant creates a second copy.
 const actual={};for(const u of m.units)if(u.vehiclePool)actual[u.vehiclePool]=(actual[u.vehiclePool]||0)+1;
 if(Object.keys(actual).length!==Object.keys(poolCaps).length||Object.keys(actual).some(k=>actual[k]!==poolCaps[k]))throw Error('Pool conservation');
 // Recompile rosters before match start. Preserve existing identities only for unchanged exact slots.
 const slots=[],people=[],previous=new Map(oldPeople.filter(p=>p.initialSlot!==null).map(p=>[p.initialSlot,p])),priorSlot=new Map(oldSlots.map(s=>[s.id,s]));
 for(const u of m.units){const c=byId.get(u.type);let n=0;
  for(const role of c.roles)for(let k=0;k<role.count;k++){
   const id=u.id+':slot:'+String(++n).padStart(2,'0'),q=u.kind+':'+role.role;
   slots.push({id,unit:u.id,role:role.role,qualification:q});
   const old=previous.get(id),preserve=old&&priorSlot.get(id)?.role===role.role&&old.nation===u.nation;
   people.push({...preserve?old:{id:u.id+':p:'+String(n).padStart(2,'0')},side:u.side,origin:u.origin,nation:u.nation,initialSlot:id,qualifications:[q]});
  }
 }
 const unitMap=new Map(m.units.map(u=>[u.id,u]));
 for(const p of oldPeople.filter(p=>p.initialSlot===null)){
  const available=[...new Set(slots.filter(s=>unitMap.get(s.unit).side===p.side&&unitMap.get(s.unit).nation===p.nation).map(s=>s.qualification))].sort();
  const matches=p.qualifications.filter(q=>available.includes(q));if(!matches.length)throw Error('Unmapped reserve qualification '+p.id);
  people.push({...p,qualifications:matches});
 }
 m.personnel.slots=slots;m.personnel.people=people;ensureIdentities(m);
 // Caps are static manifest metadata, validated here against the generated physical allocation.
 m.economy={schema:1,poolCaps,allocations,baselineKitCount:original.length,newDedicatedKits:m.units.length-original.length};
 if(!includeReport)new FormationLedger(m);
 for(const side of sides){if(!m.units.some(u=>u.side===side&&u.initial==='active'&&u.type===(side==='US'?'us_m35':'su_gaz')))throw Error('Missing starting truck');}
 return {manifest:m,supportBudget:base.supportBudget,supportBudgetStatus:'planning_only',combatReady:false,...(includeReport?{report:economyReport(m)}:{})};
}
function economyReport(m){
 return Object.fromEntries(sides.map(side=>{
  const own=m.units.filter(u=>u.side===side),reserve=own.filter(u=>u.initial==='reserve'),budget=m.accounts[side]+Math.floor(m.duration*m.rpPerMinute/60),value=reserve.reduce((a,u)=>a+u.cost,0);
  let cost=0,upper=0;for(const u of [...reserve].sort((a,b)=>a.cost-b.cost)){if(cost+u.cost>budget)break;cost+=u.cost;upper++;}
  // Equal information, no combat: illustrative FIFO purchasing on affordable unlocked kits.
  const l=new FormationLedger(m),dest=side==='US'?'HOME_US':'HOME_VDV';let bought=0;
  const queue=[...reserve].sort((a,b)=>a.unlock-b.unlock||a.id.localeCompare(b.id));
  for(let t=0;t<m.duration;t+=60){l.advance(t);for(let j=0;j<queue.length;){const u=queue[j];if(u.unlock>t||u.cost>l.view().accounts[side].rp){j++;continue;}const r=l.call(side,u.id,0,dest);if(!r.ok)throw Error('Unexpected economic probe '+r.reason);queue.splice(j,1);bought++;}}
  l.advance(m.duration);
  return [side,{total:own.length,active:own.length-reserve.length,reserve:reserve.length,people:m.personnel.people.filter(p=>p.side===side).length,personnelReserve:m.personnel.people.filter(p=>p.side===side&&p.initialSlot===null).length,budget,reserveValue:value,cheapestUpperBound:upper,illustrativeOrders:bought,finalRP:l.view().accounts[side].rp,overflow:l.view().accounts[side].overflow}];
 }));
}
module.exports={compileEconomy,economyReport};
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),out=process.argv[2]||path.join(__dirname,'../generatedAW08');fs.mkdirSync(out,{recursive:true});
 const rows=[];for(const scale of scales)for(const mode of ['conquer','extraction']){const result=compileEconomy(scale,mode);fs.writeFileSync(path.join(out,scale+'-'+mode+'.json'),JSON.stringify(result,null,2)+'\n');rows.push({scale,mode,...result.report});}
 fs.writeFileSync(path.join(out,'summary.json'),JSON.stringify(rows,null,2)+'\n');console.log(JSON.stringify(rows,null,2));
}
