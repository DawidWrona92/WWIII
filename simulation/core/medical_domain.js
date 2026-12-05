'use strict';
// Abstract fictional RTS recovery lifecycle. No clinical procedures or real-world timings.
const pk=id=>'person:'+id,mk=id=>'medical:'+id,tk=id=>'transport:'+id,lk=id=>'log:unit:'+id,kk=id=>'kit:'+id,dk=id=>'log:depot:'+id;
const fail=reason=>({ok:false,reason}),good=x=>typeof x==='string'&&/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}$/.test(x);
const int=x=>Number.isSafeInteger(x)&&x>=0;
class MedicalDomain{
 constructor(m,personnel,logistics,transport){
  if(!personnel||!logistics||!transport||m.medical?.schema!==1||!int(m.medical.beds)||m.medical.beds<1||m.medical.beds>1000)throw Error('Invalid medical manifest');
  this.p=personnel;this.log=logistics;this.t=transport;this.beds=m.medical.beds;
 }
 initial(){return Object.fromEntries([...this.p.people.keys()].map(id=>[mk(id),{site:null,carrier:null,stabilized:false,revision:0}]));}
 count(){return this.p.people.size;}
 patients(r,id){return [...this.p.people.keys()].filter(p=>r[mk(p)].carrier===id);}
 number(r,id){return this.patients(r,id).length;}
 counts(r){const a=new Map();for(const id of this.p.people.keys()){const carrier=r[mk(id)].carrier;if(carrier!==null)a.set(carrier,(a.get(carrier)||0)+1);}return a;}
 used(r,side){let n=0;for(const [id,p] of this.p.people)if(p.side===side&&r[pk(id)].status==='treatment')n++;return n;}
 valid(r){
  const beds={US:0,VDV:0};
  for(const [id,p] of this.p.people){
   const x=r[mk(id)],s=r[pk(id)].status;
   if(!x||Object.keys(x).length!==4||!int(x.revision)||typeof x.stabilized!=='boolean'||x.site!==null&&!good(x.site)||x.carrier!==null&&x.site!==null)return false;
   if(s==='treatment'){if(x.site!==p.side+':HOME'||x.carrier!==null||!x.stabilized)return false;beds[p.side]++;}
   else if(s!=='wounded'){if(x.site!==null||x.carrier!==null||x.stabilized)return false;}
   if(x.carrier!==null){const u=this.t.units.get(x.carrier);if(s!=='wounded'||!u||u.side!==p.side||r[kk(u.id)].status!=='active'||!['stationary','moving','flying'].includes(r[tk(u.id)].phase)||!x.stabilized)return false;}
  }
  return Object.values(beds).every(n=>n<=this.beds);
 }
 transition(a,b,keys){return keys.filter(k=>k.startsWith('medical:')).every(k=>a[k]&&b[k]&&b[k].revision===a[k].revision+1);}
 change(r,id,changes,patch){changes[mk(id)]={...r[mk(id)],...patch,revision:r[mk(id)].revision+1};}
 occupancy(r,id,changes){
  const next={...r,...changes},x=next[lk(id)];
  changes[lk(id)]={...x,occupancy:{...x.occupancy,wounded:this.number(next,id)},job:null,revision:r[lk(id)].revision+1};
  return this.log.loadOk(id,changes[lk(id)]);
 }
 // New casualties inherit the previous stationary site when known. Otherwise
 // a trusted host must establish a site once before any recovery operation.
 reconcile(r,changes){
  const affected=new Set();
  for(const [id,p] of this.p.people){
   const old=r[pk(id)],next=changes[pk(id)],x=r[mk(id)];
   if(!next||next.status===old.status)continue;
   if(next.status==='wounded'){
    const slot=this.p.slots.get(old.slot),t=slot&&r[tk(slot.unit)];
    if(!changes[mk(id)])this.change(r,id,changes,{site:t?.phase==='stationary'?t.site:null,carrier:null,stabilized:false});
   }else if(next.status!=='treatment'&&(x.site!==null||x.carrier!==null||x.stabilized)){
    if(x.carrier!==null)affected.add(x.carrier);
    this.change(r,id,changes,{site:null,carrier:null,stabilized:false});
   }
  }
  for(const id of affected)if(!['lost','withdrawn'].includes(changes[kk(id)]?.status))this.occupancy(r,id,changes);
 }
 terminal(r,id,type,outcomes,changes){
  const patients=this.patients(r,id);
  if(!patients.length)return {ok:true};
  if(type==='withdraw')return fail('PATIENTS_ABOARD');
  if(type!=='loss'||!Array.isArray(outcomes)||outcomes.length!==patients.length||new Set(outcomes.map(o=>o?.id)).size!==patients.length)return fail('PATIENT_DISPOSITIONS_REQUIRED');
  for(const p of patients){
   const o=outcomes.find(o=>o?.id===p),x=r[pk(p)];
   if(!o||o.revision!==x.revision||!['wounded','dead'].includes(o.status))return fail('INVALID_PATIENT_DISPOSITION');
   if(o.status==='dead')changes[pk(p)]=this.p.next(x,'dead',null,r.clock.second);
   this.change(r,p,changes,{site:null,carrier:null,stabilized:false});
  }
  return {ok:true};
 }
 guardPerson(type){return ['evacuate','heal'].includes(type)?fail('USE_MEDICAL_EVENT'):{ok:true};}
 guardLog(type,args){return type==='consume'&&['stabilize','evacuate'].includes(args?.action)?fail('USE_MEDICAL_EVENT'):{ok:true};}
 plan(r,side,id,revision,type,args){
  const d=this.p.people.get(id),x=r[mk(id)],p=r[pk(id)];
  if(!d||d.side!==side)return fail('UNKNOWN_OR_FOREIGN_PATIENT');
  if(x.revision!==revision)return fail('STALE_MEDICAL');
  if(!args||args.confirmed!==true||args.personId!==id||args.revision!==revision||args.event!==type||args.personRevision!==p.revision)return fail('UNCONFIRMED');
  const changes={};
  if(type==='release'){
   if(p.status!=='treatment')return fail('NOT_IN_TREATMENT');
   const a=this.p.plan(r,side,id,p.revision,'heal');if(!a.ok)return a;
   Object.assign(changes,a.changes);this.change(r,id,changes,{site:null,carrier:null,stabilized:false});
   return {ok:true,changes};
  }
  if(p.status!=='wounded')return fail('NOT_WOUNDED');
  if(type==='locate'){
   if(x.site!==null||x.carrier!==null||!good(args.site))return fail('INVALID_PATIENT_SITE');
   this.change(r,id,changes,{site:args.site});
  }else if(type==='admit'){
   if(x.carrier!==null||x.site!==side+':HOME'||!x.stabilized)return fail('NOT_AT_TREATMENT');
   if(this.used(r,side)>=this.beds)return fail('NO_BED');
   const home=r[dk(side+':HOME')];if(home.revision!==args.depotRevision)return fail('STALE_ENDPOINT');
   if(home.stock.M<1)return fail('INSUFFICIENT_RESOURCE');
   const a=this.p.plan(r,side,id,p.revision,'evacuate');if(!a.ok)return a;
   Object.assign(changes,a.changes);
   changes[dk(side+':HOME')]={...home,stock:{...home.stock,M:home.stock.M-1},revision:home.revision+1};
   this.log.account(r,changes,side,'consumed',{A:0,X:0,F:0,B:0,M:1});
   this.change(r,id,changes,{});
  }else if(['stabilize','board','leave'].includes(type)){
   const u=this.t.units.get(args.actor),t=r[tk(args.actor)],l=r[lk(args.actor)];
   if(!u||u.side!==side||r[kk(u.id)].status!=='active'||t.phase!=='stationary'||l.revision!==args.actorRevision||l.job)return fail('MEDICAL_ACTOR_UNAVAILABLE');
   if(type==='stabilize'){
    if(x.stabilized)return fail('ALREADY_STABILIZED');
    if(x.carrier!==null||x.site!==t.site)return fail('NOT_COLOCATED');
    const a=this.log.plan(r,side,u.id,l.revision,'consume',{confirmed:true,unitId:u.id,revision:l.revision,action:'stabilize'});if(!a.ok)return a;
    Object.assign(changes,a.changes);this.change(r,id,changes,{stabilized:true});
   }else{
    if(!['vehicle','air'].includes(u.kind)||!x.stabilized)return fail('INVALID_PATIENT_TRANSPORT');
    if(type==='board'?(x.carrier!==null||x.site!==t.site):x.carrier!==u.id)return fail('NOT_COLOCATED');
    const a=this.log.action(r,u.id,type==='board'?'load':'unload');if(!a.ok)return a;
    this.change(r,id,changes,{site:type==='board'?null:t.site,carrier:type==='board'?u.id:null});
    if(!this.occupancy(r,u.id,changes))return fail('CAPACITY');
   }
  }else return fail('UNKNOWN_MEDICAL_EVENT');
  return {ok:true,changes};
 }
 view(r){return {beds:['US','VDV'].map(side=>({side,total:this.beds,used:this.used(r,side)})),patients:[...this.p.people].filter(([id])=>['wounded','treatment'].includes(r[pk(id)].status)).map(([id,p])=>({id,side:p.side,status:r[pk(id)].status,personRevision:r[pk(id)].revision,...r[mk(id)]}))};}
}
module.exports={MedicalDomain};
