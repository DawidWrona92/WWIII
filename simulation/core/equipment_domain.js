'use strict';
// Generic fictional game-equipment availability flags. No damage physics,
// real-world vulnerabilities, targeting, interception or hit probabilities.
const {cards}=require('../design/unit-catalog-aw06.json');
const {evaluateAction}=require('../design/unit-contract');
const {vehicles}=require('../design/vehicle-catalog-1985.json');
const byType=new Map(cards.map(c=>[c.id,c]));
const allowed=new Map(vehicles.filter(v=>v.priority==='primary'&&v.decision==='admit').map(v=>[v.id,v.poolId]));
const key=id=>'equipment:'+id,kit=id=>'kit:'+id,loc=id=>'transport:'+id,log=id=>'log:unit:'+id;
const flags=['mobility','operation','communication'],fail=reason=>({ok:false,reason});
const channel=action=>['drive','fly'].includes(action)?'mobility':action==='command'?'communication':'operation';
class EquipmentDomain{
 constructor(m,logistics){
  if(m.equipment?.schema!==1||!m.transport||!logistics)throw Error('Invalid equipment manifest');
  this.log=logistics;this.units=new Map(m.units.map(u=>[u.id,u]));
  this.tracked=new Map();
  for(const u of m.units){
   const c=byType.get(u.type);
   if(!c)throw Error('Unknown card');
   if(['vehicle','air'].includes(c.kind)&&(!allowed.has(c.id)||allowed.get(c.id)!==u.vehiclePool))throw Error('Vehicle outside frozen catalogue');
   if(u.asset!==null)this.tracked.set(u.id,c);
  }
 }
 initial(){return Object.fromEntries([...this.tracked.keys()].map(id=>[key(id),{mobility:true,operation:true,communication:true,revision:0}]));}
 count(){return this.tracked.size;}
 valid(r){return [...this.tracked.keys()].every(id=>{const x=r[key(id)];return x&&Object.keys(x).length===4&&Number.isSafeInteger(x.revision)&&x.revision>=0&&flags.every(f=>typeof x[f]==='boolean');});}
 transition(a,b,keys){return keys.filter(k=>k.startsWith('equipment:')).every(k=>{const x=a[k],y=b[k];return x&&y&&y.revision===x.revision+1&&flags.filter(f=>x[f]!==y[f]).length===1;});}
 gate(r,id,action){const x=r[key(id)];return x&&x[channel(action)]===false?fail('EQUIPMENT_UNAVAILABLE'):{ok:true};}
 plan(r,side,id,revision,type,args){
  const u=this.units.get(id),x=r[key(id)];
  if(!u||u.side!==side||!this.tracked.has(id))return fail('UNKNOWN_OR_FOREIGN_EQUIPMENT');
  if(r[kit(id)].status!=='active')return fail('NOT_ACTIVE');
  if(x.revision!==revision)return fail('STALE_EQUIPMENT');
  if(!args||args.confirmed!==true||args.unitId!==id||args.revision!==revision||args.event!==type||!flags.includes(args.channel))return fail('UNCONFIRMED');
  const f=args.channel;
  if(type==='fault'){
   if(!x[f])return fail('ALREADY_UNAVAILABLE');
   return {ok:true,changes:{[key(id)]:{...x,[f]:false,revision:revision+1}}};
  }
  if(type!=='repair')return fail('UNKNOWN_EVENT');
  if(x[f])return fail('ALREADY_AVAILABLE');
  const actor=this.units.get(args.actor),a=r[loc(args.actor)],b=r[loc(id)],stock=r[log(args.actor)];
  if(!actor||actor.side!==side||r[kit(actor.id)].status!=='active'||a.phase!=='stationary'||b.phase!=='stationary'||a.site!==b.site||stock.revision!==args.actorRevision||stock.job)return fail('SERVICE_UNAVAILABLE');
  if(!this.gate(r,actor.id,'repair').ok)return fail('EQUIPMENT_UNAVAILABLE');
  const p=this.log.plan(r,side,actor.id,stock.revision,'consume',{confirmed:true,unitId:actor.id,revision:stock.revision,action:'repair'});
  if(!p.ok)return p;
  return {ok:true,changes:{...p.changes,[key(id)]:{...x,[f]:true,revision:revision+1}}};
 }
 view(r){
  const occupants=new Map([...this.units.keys()].map(id=>[id,[]]));
  for(const [id,p] of this.log.people){const state=r['person:'+id],slot=this.log.slots.get(state.slot);if(state.status==='assigned'&&slot)occupants.get(slot.unit).push({id,role:slot.role,fit:true,qualified:p.qualifications.includes(slot.qualification)});}
  return [...this.units].map(([id,u])=>{
   const c=byType.get(u.type),x=r[key(id)],phase=r[loc(id)].phase;
   return {id,side:u.side,type:u.type,condition:x??null,status:r[kit(id)].status,actions:c.actions.map(a=>{
    const gate=this.gate(r,id,a.id),availability=gate.ok?evaluateAction(c,{status:r[kit(id)].status,occupants:occupants.get(id),resources:r[log(id)].stock},a.id):gate;
    // Readiness projection only: no action execution, targeting or effects.
    const expected=c.kind==='air'&&['engage','special','observe'].includes(a.id)?'flying':'stationary';
    const phaseReady=phase===expected;
    return {id:a.id,ready:availability.ok&&phaseReady,reason:availability.ok?(!phaseReady?'WRONG_PHASE':null):availability.reason};
   })};
  });
 }
}
module.exports={EquipmentDomain};
