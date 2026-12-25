'use strict';
// Abstract game-world sites and whole-squad transport. Host is trusted, not a network client.
const {cards}=require('../design/unit-catalog-aw06.json');
const byType=new Map(cards.map(c=>[c.id,c]));
const tk=id=>'transport:'+id,lk=id=>'log:unit:'+id,kk=id=>'kit:'+id;
const fail=reason=>({ok:false,reason}),good=x=>typeof x==='string'&&/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}$/.test(x);
const int=x=>Number.isSafeInteger(x)&&x>=0;
// A towed gun hangs behind a truck or an armoured carrier with a hook; its crew rides inside, one gun per vehicle.
const TOWERS=new Set(['us_m35','su_gaz','su_btrd']);
const isGun=u=>byType.get(u.type)?.kind==='towed';
// Every squad and weapon team rides with its kit; only a gun needs a hook.
const canRide=(p,c)=>isGun(p)?TOWERS.has(c.type):p.kind==='infantry'||p.kind==='team';
class TransportDomain{
 constructor(m,logistics){
  if(!logistics||!m.command||m.transport?.schema!==1||!int(m.transport.flightSeconds)||m.transport.flightSeconds<1||m.transport.flightSeconds>=m.duration)throw Error('Invalid transport manifest');
  this.log=logistics;this.seconds=m.transport.flightSeconds;this.units=new Map(m.units.map(u=>[u.id,u]));
 }
 initial(){return Object.fromEntries([...this.units.keys()].map(id=>[tk(id),{site:null,phase:'unplaced',carrier:null,target:null,since:0,revision:0}]));}
 count(){return this.units.size;}
 passengers(r,id){return [...this.units.keys()].filter(p=>r[tk(p)].carrier===id);}
 towed(r,id){return this.passengers(r,id).find(p=>isGun(this.units.get(p)))||null;}
 number(r,id){return this.passengers(r,id).reduce((n,p)=>n+this.log.occupants(r,p).length,0);}
 valid(r){
  const medicalCounts=this.medical?.counts(r);
  const objectiveCounts=this.extraction?.counts(r);
  const aboardToCarrier=new Map();
  for(const id of this.units.keys()){const c=r[tk(id)]?.carrier;if(c!==null&&c!==undefined)aboardToCarrier.set(id,c);}
  const passengerCounts=new Map();
  if(aboardToCarrier.size){
   for(const pid of this.log.people.keys()){
    const st=r['person:'+pid];if(st?.status!=='assigned')continue;
    const unit=this.log.slots.get(st.slot)?.unit,carrier=aboardToCarrier.get(unit);
    if(carrier)passengerCounts.set(carrier,(passengerCounts.get(carrier)||0)+1);
   }
  }
  for(const [id,u] of this.units){
   const x=r[tk(id)],status=r[kk(id)].status;
   if(!x||!int(x.revision)||!int(x.since)||x.since>r.clock.second||!['unplaced','stationary','moving','aboard','flying'].includes(x.phase))return false;
   if(status!=='active'&&x.phase!=='unplaced')return false;
   if((x.phase==='stationary')!==good(x.site)||(x.phase==='flying')!==good(x.target)||(x.phase==='aboard')!==(x.carrier!==null))return false;
   if(x.phase==='moving'&&u.kind==='air'||x.phase==='flying'&&u.kind!=='air')return false;
   if(x.carrier!==null){const c=this.units.get(x.carrier),z=r[tk(x.carrier)];if(!c||c.side!==u.side||!canRide(u,c)||isGun(u)&&this.towed(r,c.id)!==id||!['vehicle','air'].includes(c.kind)||r[kk(c.id)].status!=='active'||!['stationary','moving','flying'].includes(z.phase)||!(passengerCounts.get(c.id)||0))return false;}
   const l=r[lk(id)];if(l.occupancy.passengers!==(passengerCounts.get(id)||0)||l.occupancy.wounded!==(medicalCounts?.get(id)||0)||l.occupancy.objectives!==(objectiveCounts?.get(id)||0))return false;
   if((x.phase==='aboard'||x.phase==='flying'||x.phase==='moving')&&l.job)return false;
   const node=r['c2:'+id];if(node?.site!==null&&node?.site!==undefined&&(x.phase!=='stationary'||node.site!==x.site))return false;
  }return true;
 }
 transition(a,b,keys){return keys.filter(k=>k.startsWith('transport:')).every(k=>a[k]&&b[k]&&b[k].revision===a[k].revision+1);}
 change(r,id,changes,patch){changes[tk(id)]={...r[tk(id)],...patch,revision:r[tk(id)].revision+1,since:r.clock.second};}
 occupancy(r,id,changes){const next={...r,...changes},x=next[lk(id)],o={passengers:this.number(next,id),wounded:this.medical?.number(next,id)||0,objectives:this.extraction?.number(next,id)||0};changes[lk(id)]={...x,occupancy:o,job:null,revision:r[lk(id)].revision+1};return this.log.loadOk(id,changes[lk(id)]);}
 closeCommand(r,id,changes){const k='c2:'+id,x=r[k];if(x&&x.site!==null)changes[k]={phase:'stowed',site:null,revision:x.revision+1,since:r.clock.second};}
 plan(r,side,id,revision,type,args){
  const u=this.units.get(id),x=r[tk(id)],now=r.clock.second;
  if(!u||u.side!==side)return fail('UNKNOWN_OR_FOREIGN');
  if(r[kk(id)].status!=='active')return fail('NOT_ACTIVE');
  if(x.revision!==revision)return fail('STALE_TRANSPORT');
  if(!args||args.confirmed!==true||args.unitId!==id||args.revision!==revision||args.event!==type)return fail('UNCONFIRMED');
  const changes={},l=r[lk(id)];
  if(type==='place'){
   if(x.phase!=='unplaced'||!good(args.site))return fail('INVALID_SITE');
   this.change(r,id,changes,{phase:'stationary',site:args.site});
  }else if(type==='moveStart'||type==='depart'){
   const air=type==='depart';if(x.phase!=='stationary'||l.job||air!==(u.kind==='air')||air&&!good(args.target))return fail('INVALID_DEPARTURE');
   if(air||u.kind==='vehicle'){
    const p=this.log.plan(r,side,id,l.revision,'consume',{confirmed:true,unitId:id,revision:l.revision,action:air?'fly':'drive'});if(!p.ok)return p;Object.assign(changes,p.changes);
   }
   this.change(r,id,changes,{phase:air?'flying':'moving',site:null,target:air?args.target:null});
   this.closeCommand(r,id,changes);
  }else if(type==='moveEnd'||type==='land'){
   const air=type==='land';if(x.phase!==(air?'flying':'moving')||!good(args.site)||air&&!args.immediate&&(args.site!==x.target||now-x.since<this.seconds))return fail('INVALID_ARRIVAL');
   this.change(r,id,changes,{phase:'stationary',site:args.site,target:null});
  }else if(type==='board'||type==='leave'){
   const p=this.units.get(args.passenger),y=r[tk(args.passenger)],board=type==='board';
   if(!p||p.side!==side||!canRide(p,u)||!['air','vehicle'].includes(u.kind)||r[kk(p.id)].status!=='active'||x.phase!=='stationary'||y.revision!==args.passengerRevision||l.job||r[lk(p.id)].job)return fail('INVALID_PASSENGER');
   if(board?(y.phase!=='stationary'||(!args.proximity&&y.site!==x.site)||!this.log.occupants(r,p.id).length):y.phase!=='aboard'||y.carrier!==id)return fail('INVALID_PASSENGER');
   if(board&&isGun(p)&&this.towed(r,id))return fail('ALREADY_TOWING');
   const a=this.log.action(r,id,board?'load':'unload');if(!a.ok)return a;
   this.change(r,p.id,changes,{phase:board?'aboard':'stationary',site:board?null:x.site,carrier:board?id:null});
   if(board)this.closeCommand(r,p.id,changes);
   this.change(r,id,changes,{});
   if(!this.occupancy(r,id,changes))return fail('CAPACITY');
  }else if(type==='support'){
   if(u.kind!=='air'||x.phase!=='flying'||!['engage','special','observe'].includes(args.action))return fail('INVALID_SUPPORT');
   const a=this.log.action(r,id,args.action);if(!a.ok)return a;
   if(Object.keys(a.delta).length){const p=this.log.plan(r,side,id,l.revision,'consume',{confirmed:true,unitId:id,revision:l.revision,action:args.action});if(!p.ok)return p;Object.assign(changes,p.changes);}
   // Records abstract action acceptance only; no damage, targeting or effects.
   this.change(r,id,changes,{});
   // Keep original flight start time when recording support.
   changes[tk(id)].since=x.since;
  }else return fail('UNKNOWN_EVENT');
  return {ok:true,changes};
 }
 guardLog(r,id,type,args){
  if(!this.units.has(id))return {ok:true};
  const x=r[tk(id)];
  if(type==='occupancy'||type==='consume'&&(['fly','drive'].includes(args?.action)||this.units.get(id).kind==='air'&&['engage','special','observe'].includes(args?.action)))return fail('USE_TRANSPORT_EVENT');
  if(type==='cancel')return {ok:true};
  // I5: a unit on the road may spend ammunition on a shot (fire on the move); every other logistics event waits.
  const shotOnMove=type==='consume'&&x.phase==='moving'&&['engage','special','support_fire'].includes(args?.action);
  if(x.phase!=='stationary'&&!shotOnMove)return fail('NOT_STATIONARY');
  if(type==='begin'||type==='complete'){
   const other=type==='begin'?args?.other:r[lk(id)].job?.other;
   const y=this.units.has(other)?r[tk(other)]?.site:r['log:depot:'+other]?.site;
   if(!y||y!==x.site)return fail('NOT_COLOCATED');
  }
  if(type==='build'&&args?.siteId!==x.site)return fail('NOT_COLOCATED');
  return {ok:true};
 }
 guardCommand(r,id,type,args){const x=r[tk(id)];if(type==='pack')return {ok:true};if(!x||x.phase!=='stationary'||type==='site'&&args?.siteId!==x.site)return fail('NOT_STATIONARY');return {ok:true};}
 guardPerson(r,id,type,args){
  const p=r['person:'+id],slot=this.log.slots.get(p?.slot),dest=this.log.slots.get(args?.slot);
  if([slot,dest].some(s=>s&&['aboard','flying','moving'].includes(r[tk(s.unit)].phase))&&!['wound','death'].includes(type))return fail('PERSON_IN_TRANSPORT');
  return {ok:true};
 }
 terminal(r,id,type,outcomes,personnel,changes){
  const passengers=this.passengers(r,id);
  if(type==='withdraw'&&passengers.length)return fail('PASSENGERS_ABOARD');
  if(!passengers.length)return {ok:true};
  if(type!=='loss'||!Array.isArray(outcomes)||outcomes.length!==passengers.length||new Set(outcomes.map(o=>o?.id)).size!==passengers.length)return fail('PASSENGER_DISPOSITIONS_REQUIRED');
  for(const p of passengers){
   const o=outcomes.find(o=>o.id===p);if(!o)return fail('PASSENGER_DISPOSITIONS_REQUIRED');
   const result=personnel.kitEvent(r,p,'loss',o.people);if(!result.ok)return result;
   Object.assign(changes,result.changes,{[kk(p)]:{...r[kk(p)],status:'lost',endedAt:r.clock.second}});
  }return {ok:true};
 }
 reconcile(r,changes){
  const affected=new Set(),checkedSquads=new Set();
  for(const id of this.units.keys()){
   if(!['lost','withdrawn'].includes(changes[kk(id)]?.status))continue;
   const x=r[tk(id)];if(x.carrier)affected.add(x.carrier);
   this.change(r,id,changes,{phase:'unplaced',site:null,target:null,carrier:null});
  }
  for(const k of Object.keys(changes)){
   if(!k.startsWith('person:'))continue;
   const old=r[k],next=changes[k];
   if(old?.status==='assigned'&&next.status!=='assigned'){
    const unit=this.log.slots.get(old.slot)?.unit,t=unit&&r[tk(unit)];
    if(t?.phase==='aboard'&&t.carrier){affected.add(t.carrier);checkedSquads.add(unit);}
   }
  }
  if(checkedSquads.size){
   const nextState={...r,...changes};
   for(const unit of checkedSquads){
    if(changes[tk(unit)])continue;
    if(this.log.occupants(nextState,unit).length===0)this.change(r,unit,changes,{phase:'unplaced',site:null,target:null,carrier:null});
   }
  }
  for(const id of affected)if(!['lost','withdrawn'].includes(changes[kk(id)]?.status)){this.change(r,id,changes,{});changes[tk(id)].since=r[tk(id)].since;this.occupancy(r,id,changes);}
 }
 view(r){return [...this.units].map(([id,u])=>({id,side:u.side,type:u.type,...r[tk(id)],passengers:this.passengers(r,id),towing:this.towed(r,id)}));}
}
module.exports={TransportDomain,TOWERS,isGun};
