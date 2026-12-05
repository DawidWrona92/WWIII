'use strict';
// Abstract fictional RTS recovery lifecycle. No clinical procedures or real-world timings.
const pk=id=>'person:'+id,mk=id=>'medical:'+id,tk=id=>'transport:'+id,lk=id=>'log:unit:'+id,kk=id=>'kit:'+id,dk=id=>'log:depot:'+id;
const fail=reason=>({ok:false,reason}),good=x=>typeof x==='string'&&/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}$/.test(x);
const int=x=>Number.isSafeInteger(x)&&x>=0;
class MedicalDomain{
 constructor(m,personnel,logistics,transport){
  if(!personnel||!logistics||!transport||m.medical?.schema!==1||!int(m.medical.beds)||m.medical.beds<1||m.medical.beds>1000)throw Error('Invalid medical manifest');
  this.p=personnel;this.log=logistics;this.t=transport;this.beds=m.medical.beds;this.aboard=m.medical.aboardCasualties===true;this.fieldBeds=m.medical.fieldBeds??0;if(!int(this.fieldBeds)||this.fieldBeds>1000||this.fieldBeds&&!m.personnel.fieldClinicInterrupt)throw Error('Invalid field beds');
 }
 initial(){return Object.fromEntries([...this.p.people.keys()].map(id=>[mk(id),{site:null,carrier:null,seat:null,crewSlot:null,stabilized:false,revision:0}]));}
 count(){return this.p.people.size;}
 patients(r,id){return [...this.p.people.keys()].filter(p=>r[mk(p)].carrier===id);}
 number(r,id){return this.patients(r,id).filter(p=>r[mk(p)].seat===null).length;}
 seatedCounts(r){const a=new Map();for(const id of this.p.people.keys()){const x=r[mk(id)];if(x.seat==='passenger')a.set(x.carrier,(a.get(x.carrier)||0)+1);}return a;}
 counts(r){const a=new Map();for(const id of this.p.people.keys()){const carrier=r[mk(id)].carrier;if(carrier!==null&&r[mk(id)].seat===null)a.set(carrier,(a.get(carrier)||0)+1);}return a;}
 clinicStaff(r,side,site){return [...this.t.units.values()].some(u=>u.side===side&&r[kk(u.id)].status==='active'&&r[tk(u.id)].phase==='stationary'&&r[tk(u.id)].site===site&&this.log.occupants(r,u.id).some(p=>p.role==='Medic'&&p.qualified&&p.fit)&&this.log.equipment?.gate(r,u.id,'stabilize').ok!==false);}
 facilities(r,side){return [...this.log.depots].filter(([id,d])=>d.side===side&&(d.home||this.fieldBeds>0)&&r[dk(id)].phase==='active').map(([id,d])=>({id,side,site:r[dk(id)].site,total:d.home?this.beds:this.fieldBeds,used:this.used(r,side,r[dk(id)].site),staffed:d.home||this.clinicStaff(r,side,r[dk(id)].site)}));}
 used(r,side,site=side+':HOME'){let n=0;for(const [id,p] of this.p.people)if(p.side===side&&r[pk(id)].status==='treatment'&&r[mk(id)].site===site)n++;return n;}
 valid(r){
  const beds=new Map();const facilities=['US','VDV'].flatMap(s=>this.facilities(r,s));
  for(const [id,p] of this.p.people){
   const x=r[mk(id)],s=r[pk(id)].status;
   if(!x||Object.keys(x).length!==6||![null,'passenger','crew'].includes(x.seat)||(!this.aboard&&x.seat!==null)||(x.seat!==null&&x.carrier===null)||((x.seat==='crew')!==(x.crewSlot!==null))||!int(x.revision)||typeof x.stabilized!=='boolean'||x.site!==null&&!good(x.site)||x.carrier!==null&&x.site!==null)return false;
   if(s==='treatment'){const f=facilities.find(f=>f.side===p.side&&f.site===x.site);if(!f||!f.staffed||x.carrier!==null||!x.stabilized)return false;beds.set(f.id,(beds.get(f.id)||0)+1);}
   else if(s!=='wounded'){if(x.site!==null||x.carrier!==null||x.stabilized)return false;}
   if(x.carrier!==null){const u=this.t.units.get(x.carrier);if(s!=='wounded'||!u||u.side!==p.side||r[kk(u.id)].status!=='active'||!['stationary','moving','flying'].includes(r[tk(u.id)].phase)||(x.seat===null&&!x.stabilized))return false;if(x.seat==='crew'&&(this.p.slots.get(x.crewSlot)?.unit!==u.id||this.p.occupancy(r,x.crewSlot)))return false;}
  }
  return facilities.every(f=>(beds.get(f.id)||0)<=f.total);
 }
 transition(a,b,keys){return keys.filter(k=>k.startsWith('medical:')).every(k=>a[k]&&b[k]&&b[k].revision===a[k].revision+1);}
 change(r,id,changes,patch){changes[mk(id)]={...r[mk(id)],...patch,revision:r[mk(id)].revision+1};}
 occupancy(r,id,changes){
  const next={...r,...changes},x=next[lk(id)];
  changes[lk(id)]={...x,occupancy:{...x.occupancy,passengers:this.t.number(next,id),wounded:this.number(next,id)},job:null,revision:r[lk(id)].revision+1};
  return this.log.loadOk(id,changes[lk(id)]);
 }
 // New casualties inherit the previous stationary site when known. Otherwise
 // a trusted host must establish a site once before any recovery operation.
 reconcile(r,changes){
  const affected=new Set();
  // Loss of a field clinic interrupts treatment, never creates a new person.
  for(const [id,p] of this.p.people){const old=r[pk(id)],x=r[mk(id)];if(old.status!=='treatment'||changes[pk(id)])continue;const f=this.facilities(r,p.side).find(f=>f.site===x.site);if(f&&(changes[dk(f.id)]?.phase==='lost'||f.id!==p.side+':HOME'&&!this.clinicStaff({...r,...changes},p.side,x.site))){changes[pk(id)]=this.p.next(old,'wounded',null,r.clock.second);this.change(r,id,changes,{stabilized:false});}}
  for(const [id,p] of this.p.people){
   const old=r[pk(id)],next=changes[pk(id)],x=r[mk(id)];
   if(!next||next.status===old.status)continue;
   const former=this.p.slots.get(old.slot),oldLoc=former&&r[tk(former.unit)];if(oldLoc?.phase==='aboard')affected.add(oldLoc.carrier);
   if(next.status==='wounded'){
    const slot=this.p.slots.get(old.slot),t=slot&&r[tk(slot.unit)];
    if(!changes[mk(id)]){
     let carrier=null,seat=null,crewSlot=null;
     if(this.aboard&&t?.phase==='aboard'){carrier=t.carrier;seat='passenger';}
     else if(this.aboard&&['moving','flying'].includes(t?.phase)&&['vehicle','air'].includes(this.t.units.get(slot.unit)?.kind)){carrier=slot.unit;seat='crew';crewSlot=slot.id;}
     if(carrier&&['lost','withdrawn'].includes(changes[kk(carrier)]?.status)){carrier=null;seat=null;crewSlot=null;}
     this.change(r,id,changes,{site:carrier?null:t?.phase==='stationary'?t.site:null,carrier,seat,crewSlot,stabilized:false});
     if(carrier)affected.add(carrier);
    }
   }else if(next.status!=='treatment'&&(x.site!==null||x.carrier!==null||x.stabilized)){
    if(x.carrier!==null)affected.add(x.carrier);
    this.change(r,id,changes,{site:null,carrier:null,seat:null,crewSlot:null,stabilized:false});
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
   this.change(r,p,changes,{site:null,carrier:null,seat:null,crewSlot:null,stabilized:false});
  }
  return {ok:true};
 }
 guardPerson(r,type,args){if(['evacuate','heal'].includes(type))return fail('USE_MEDICAL_EVENT');if(args?.slot&&[...this.p.people.keys()].some(id=>r[mk(id)].crewSlot===args.slot))return fail('OCCUPIED_CASUALTY_SEAT');return {ok:true};}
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
   Object.assign(changes,a.changes);this.change(r,id,changes,{site:null,carrier:null,seat:null,crewSlot:null,stabilized:false});
   return {ok:true,changes};
  }
  if(p.status!=='wounded')return fail('NOT_WOUNDED');
  if(type==='locate'){
   if(x.site!==null||x.carrier!==null||!good(args.site))return fail('INVALID_PATIENT_SITE');
   this.change(r,id,changes,{site:args.site});
  }else if(type==='admit'){
   const f=this.facilities(r,side).find(f=>f.id===(args.facility??side+':HOME')&&f.site===x.site);
   if(x.carrier!==null||!f||!x.stabilized)return fail('NOT_AT_TREATMENT');
   if(f.used>=f.total)return fail('NO_BED');
   if(f.id!==side+':HOME'){const u=this.t.units.get(args.actor),a=r[tk(args.actor)],stock=r[lk(args.actor)];if(!u||u.side!==side||r[kk(u.id)].status!=='active'||a.phase!=='stationary'||a.site!==f.site||stock.revision!==args.actorRevision||stock.job||!this.log.occupants(r,u.id).some(p=>p.role==='Medic'&&p.qualified&&p.fit)||this.log.equipment?.gate(r,u.id,'stabilize').ok===false)return fail('NO_CLINIC_STAFF');}
   const home=r[dk(f.id)];if(home.revision!==args.depotRevision)return fail('STALE_ENDPOINT');
   if(home.stock.M<1)return fail('INSUFFICIENT_RESOURCE');
   const a=this.p.plan(r,side,id,p.revision,'evacuate');if(!a.ok)return a;
   Object.assign(changes,a.changes);
   changes[dk(f.id)]={...home,stock:{...home.stock,M:home.stock.M-1},revision:home.revision+1};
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
    if(!['vehicle','air'].includes(u.kind)||(type==='board'&&!x.stabilized)||(type==='leave'&&!x.stabilized&&x.seat===null))return fail('INVALID_PATIENT_TRANSPORT');
    if(type==='board'?(x.carrier!==null||x.site!==t.site):x.carrier!==u.id)return fail('NOT_COLOCATED');
    const a=this.log.action(r,u.id,type==='board'?'load':'unload');
    if(!a.ok){
     const helper=this.t.units.get(args.helper),h=r[tk(args.helper)],hs=r[lk(args.helper)];
     if(type!=='leave'||!helper||helper.side!==side||r[kk(helper.id)].status!=='active'||h.phase!=='stationary'||h.site!==t.site||hs.job||hs.revision!==args.helperRevision||!this.log.occupants(r,helper.id).some(p=>p.role==='Medic'&&p.qualified&&p.fit)||this.log.equipment?.gate(r,helper.id,'stabilize').ok===false)return a;
    }
    this.change(r,id,changes,{site:type==='board'?null:t.site,carrier:type==='board'?u.id:null,seat:null,crewSlot:null});
    if(!this.occupancy(r,u.id,changes))return fail('CAPACITY');
   }
  }else return fail('UNKNOWN_MEDICAL_EVENT');
  return {ok:true,changes};
 }
 view(r){return {facilities:['US','VDV'].flatMap(side=>this.facilities(r,side)),beds:['US','VDV'].map(side=>({side,total:this.beds,used:this.used(r,side)})),patients:[...this.p.people].filter(([id])=>['wounded','treatment'].includes(r[pk(id)].status)).map(([id,p])=>({id,side:p.side,status:r[pk(id)].status,personRevision:r[pk(id)].revision,...r[mk(id)]}))};}
}
module.exports={MedicalDomain};
