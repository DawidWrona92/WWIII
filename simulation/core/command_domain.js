'use strict';
// Abstract RTS receiving-point model. Site observations and delivery acknowledgments
// must come from a trusted host; no physical movement or network authentication here.
const {cards}=require('../design/unit-catalog-aw06.json');
const {evaluateAction}=require('../design/unit-contract');
const HOME={US:'HOME_US',VDV:'HOME_VDV'};
const profiles=new Map(cards.filter(c=>c.actions.some(a=>a.id==='command')).flatMap(c=>[...new Set([c.id,...c.legacyCardIds])].map(id=>[id,c])));
const nk=id=>'c2:'+id,rk=id=>'route:'+id,kk=id=>'kit:'+id,pk=id=>'person:'+id;
const int=n=>Number.isSafeInteger(n)&&n>=0;
const validId=s=>typeof s==='string'&&/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}$/.test(s);
const fail=reason=>({ok:false,reason});
class CommandDomain{
 constructor(m){
  if(!m.personnel||m.command?.schema!==1||!int(m.command.setupSeconds)||m.command.setupSeconds<1||m.command.setupSeconds>m.duration)throw Error('Invalid C2 manifest');
  this.setup=m.command.setupSeconds;this.units=new Map(m.units.map(u=>[u.id,u]));this.nodes=new Map();this.slots=new Map(m.personnel.slots.map(s=>[s.id,s]));this.people=new Map(m.personnel.people.map(p=>[p.id,p]));
  for(const u of m.units){
   if(Object.values(HOME).includes(u.id))throw Error('Reserved home ID');
   const c=profiles.get(u.type);if(!c)continue;
   if(c.faction!==(u.side==='US'?'USA':'USSR')||c.kind!==u.kind||(u.origin&&u.origin!==c.origin))throw Error('C2 provenance mismatch');
   const slots=m.personnel.slots.filter(s=>s.unit===u.id);
   if(slots.length!==c.headcount||c.roles.some(r=>slots.filter(s=>s.role===r.role).length!==r.count))throw Error('C2 roster mismatch');
   this.nodes.set(u.id,c);
  }
  for(const side of Object.keys(HOME))if(![...this.nodes.keys()].some(id=>this.units.get(id).side===side))throw Error('Missing C2 allocation');
 }
 initial(){
  const r={};for(const id of this.nodes.keys())r[nk(id)]={phase:'stowed',site:null,revision:0,since:0};
  for(const id of this.units.keys())r[rk(id)]={target:null,epoch:null,revision:0};return r;
 }
 count(){return this.units.size+this.nodes.size;}
 crew(r,id,preindexed=null){
  const c=this.nodes.get(id);if(!c||r[kk(id)]?.status!=='active'||r['equipment:'+id]?.communication===false)return false;
  let occupants;
  if(preindexed){occupants=preindexed.get(id)||[];}else{
   occupants=[];
   for(const [pid,p] of this.people){const state=r[pk(pid)],slot=this.slots.get(state?.slot);if(state?.status==='assigned'&&slot?.unit===id)occupants.push({id:pid,role:slot.role,fit:true,qualified:p.qualifications.includes(slot.qualification)});}
  }
  return evaluateAction(c,{status:'active',occupants,resources:c.startingResources},'command').ok;
 }
 ready(r,side,id){
  if(id===HOME[side])return {ok:true,epoch:0};
  if(!this.nodes.has(id)||this.units.get(id).side!==side)return fail('FOREIGN_OR_UNKNOWN_DESTINATION');
  const n=r[nk(id)];return n.phase==='deployed'&&n.site&&this.crew(r,id)?{ok:true,epoch:n.revision}:fail('C2_NOT_READY');
 }
 valid(r){
  let activeNodes=null;
  for(const id of this.nodes.keys()){const n=r[nk(id)];if(n&&n.phase!=='stowed'){if(!activeNodes)activeNodes=new Map();activeNodes.set(id,[]);}}
  if(activeNodes){
   for(const [pid,p] of this.people){
    const state=r[pk(pid)];if(state?.status!=='assigned')continue;
    const slot=this.slots.get(state.slot),list=slot&&activeNodes.get(slot.unit);
    if(list)list.push({id:pid,role:slot.role,fit:true,qualified:p.qualifications.includes(slot.qualification)});
   }
  }
  for(const id of this.nodes.keys()){
   const n=r[nk(id)];if(!n||Object.keys(n).length!==4||!['stowed','deploying','deployed'].includes(n.phase)||!int(n.revision)||!int(n.since)||n.since>r.clock.second||(n.site!==null&&!validId(n.site)))return false;
   if(n.site!==null&&r[kk(id)].status!=='active')return false;
   if(n.phase!=='stowed'&&(!n.site||!this.crew(r,id,activeNodes)))return false;
  }
  for(const [id,u] of this.units){const q=r[rk(id)],k=r[kk(id)];
   if(!q||Object.keys(q).length!==3||!int(q.revision))return false;
   if(['ordered','in_transit'].includes(k.status)){
    if(!int(q.epoch))return false;
    if(q.target===HOME[u.side]){if(q.epoch!==0)return false;}
    else if(!this.nodes.has(q.target)||this.units.get(q.target).side!==u.side||q.epoch>r[nk(q.target)].revision)return false;
   }else if(q.target!==null||q.epoch!==null)return false;
  }return true;
 }
 transition(a,b,keys){return keys.filter(k=>k.startsWith('c2:')||k.startsWith('route:')).every(k=>a[k]&&b[k]&&b[k].revision===a[k].revision+1);}
 plan(r,side,id,revision,type,args={}){
  if(!this.nodes.has(id)||this.units.get(id).side!==side)return fail('FOREIGN_OR_UNKNOWN_C2');
  const n=r[nk(id)],now=r.clock.second;
  if(n.revision!==revision)return fail('STALE_C2');if(r[kk(id)].status!=='active')return fail('NOT_ACTIVE');
  let phase=n.phase,site=n.site;
  if(type==='site'){
   if(!args||typeof args.stationary!=='boolean'||typeof args.eligible!=='boolean'||typeof args.landed!=='boolean'||(args.siteId!==null&&!validId(args.siteId)))return fail('INVALID_SITE');
   site=args.eligible&&args.stationary&&(this.nodes.get(id).kind!=='air'||args.landed)?args.siteId:null;
   if(site===n.site)return {ok:true,changes:{}};phase='stowed';
  }else if(type==='deploy'){
   if(n.phase!=='stowed'||!n.site||!this.crew(r,id))return fail('CANNOT_DEPLOY');phase='deploying';
  }else if(type==='activate'){
   if(n.phase!=='deploying'||!n.site||!this.crew(r,id))return fail('CANNOT_ACTIVATE');
   if(now-n.since<this.setup)return fail('SETTING_UP');phase='deployed';
  }else if(type==='pack'){if(n.phase==='stowed'&&n.site===null)return {ok:true,changes:{}};phase='stowed';site=null;}
  else return fail('UNKNOWN_EVENT');
  return {ok:true,changes:{[nk(id)]:{phase,site,revision:n.revision+1,since:now}}};
 }
 reconcile(r,changes){
  const next={...r,...changes};
  for(const id of this.nodes.keys()){
   const n=next[nk(id)];
   if((n.site!==null||n.phase!=='stowed')&&(next[kk(id)].status!=='active'||(n.phase!=='stowed'&&!this.crew(next,id))))changes[nk(id)]={phase:'stowed',site:null,revision:r[nk(id)].revision+1,since:r.clock.second};
  }
  return changes;
 }
 route(r,side,id,target){const ready=this.ready(r,side,target);return ready.ok?{ok:true,record:{target,epoch:ready.epoch,revision:r[rk(id)].revision+1}}:ready;}
 clear(r,id){return {target:null,epoch:null,revision:r[rk(id)].revision+1};}
 gate(r,side,id,type,ack){
  const q=r[rk(id)];if(!ack||ack.confirmed!==true||ack.unitId!==id||ack.kitRevision!==r[kk(id)].revision||ack.event!==type||ack.revision!==q.revision||ack.target!==q.target||ack.epoch!==q.epoch)return fail('STALE_OR_UNCONFIRMED_DELIVERY');
  const ready=this.ready(r,side,q.target);return !ready.ok?ready:ready.epoch!==q.epoch?fail('DESTINATION_CHANGED'):{ok:true};
 }
 view(r){
  return {homes:Object.entries(HOME).map(([side,id])=>({side,id})),
   nodes:[...this.nodes].map(([id,c])=>({id,side:this.units.get(id).side,card:c.id,...r[nk(id)],ready:this.ready(r,this.units.get(id).side,id).ok})),
   routes:[...this.units].map(([id,u])=>{const q=r[rk(id)],ready=q.target===null?null:this.ready(r,u.side,q.target);return {id,side:u.side,status:r[kk(id)].status,...q,ready:!!ready?.ok&&ready.epoch===q.epoch};}).filter(q=>q.target!==null)};
 }
}
module.exports={CommandDomain};
