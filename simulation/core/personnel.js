'use strict';
const {ensureIdentities,rankLabel}=require('./person_identity');
// AW-03: pure planning for the same VersionedStore as FormationLedger.
const SIDES=['US','VDV'];
const STATES=['assigned','available','transit','detached','wounded','treatment','dead','withdrawn'];
const int=(n,min=0,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(n)&&n>=min&&n<=max;
const pk=id=>'person:'+id,kk=id=>'kit:'+id,ak=s=>'account:'+s;
const fail=reason=>({ok:false,reason});
const good=x=>typeof x==='string'&&x.length>0&&x.length<=160;
const qual=(u,role)=>u.kind+':'+role;
// Test fixture only. No claim about historical training or battalion size.
function withPersonnel(manifest,data){
 const m=JSON.parse(JSON.stringify(manifest)),slots=[],people=[];
 const types=new Map(data.units.map(u=>[u.id,u]));
 for(const u of m.units){const d=types.get(u.type);if(!d||!Array.isArray(d.roster))throw Error('Missing source roster');let i=0;
  for(const r of d.roster)for(let n=0;n<r.count;n++){const id=u.id+':slot:'+String(++i).padStart(2,'0'),q=qual(u,r.role);slots.push({id,unit:u.id,role:r.role,qualification:q});people.push({id:u.id+':p:'+String(i).padStart(2,'0'),side:u.side,qualifications:[q],initialSlot:id});}
  if(i!==u.billets)throw Error('Roster mismatch '+u.id);
 }
 for(const side of SIDES){const own=new Set(m.units.filter(u=>u.side===side).map(u=>u.id));const qs=[...new Set(slots.filter(s=>own.has(s.unit)&&!s.qualification.startsWith('air:')).map(s=>s.qualification))].sort();
  const count=data.match_config.reserve_personnel,pilots=data.match_config.reserve_pilots;
  if(!int(count,0,10000)||!int(pilots,0,10000)||!qs.length)throw Error('Invalid source reserves');
  for(let i=0;i<count;i++)people.push({id:side+':reserve:'+String(i+1).padStart(3,'0'),side,qualifications:[qs[i%qs.length]],initialSlot:null});
  const air=slots.some(s=>own.has(s.unit)&&s.qualification.startsWith('air:'));
  if(air)for(let i=0;i<pilots;i++)people.push({id:side+':pilot-reserve:'+String(i+1).padStart(3,'0'),side,qualifications:['air:Pilot','air:Copilot'],initialSlot:null});
 }
 m.personnel={schema:1,reinforceCost:18,travel:20,treatmentSeconds:60,slots,people};return ensureIdentities(m);
}
class PersonnelDomain{
 constructor(m){
  const p=m.personnel;if(!p||p.schema!==1||!int(p.reinforceCost,0,m.rpCap)||!int(p.travel,1,86400)||!int(p.treatmentSeconds,1,86400)||!Array.isArray(p.slots)||!Array.isArray(p.people))throw Error('Invalid personnel manifest');
  this.config=p;this.units=new Map(m.units.map(u=>[u.id,u]));this.slots=new Map();this.people=new Map();this.byUnit=new Map(m.units.map(u=>[u.id,[]]));
  for(const s of p.slots){if(!good(s.id)||this.slots.has(s.id)||!this.units.has(s.unit)||!good(s.role)||!good(s.qualification))throw Error('Invalid/duplicate slot');this.slots.set(s.id,s);this.byUnit.get(s.unit).push(s);}
  for(const u of m.units)if(this.byUnit.get(u.id).length!==u.billets)throw Error('Slot count mismatch');
  const occupied=new Set();for(const d of p.people){if(!good(d.id)||this.people.has(d.id)||!SIDES.includes(d.side)||!Array.isArray(d.qualifications)||!d.qualifications.length||d.qualifications.some(q=>!good(q))||new Set(d.qualifications).size!==d.qualifications.length)throw Error('Invalid/duplicate person');
   if(d.initialSlot!==null){const s=this.slots.get(d.initialSlot);if(!s||occupied.has(s.id)||this.units.get(s.unit).side!==d.side||(p.identityVersion===2&&this.units.get(s.unit).nation!==d.nation)||!d.qualifications.includes(s.qualification))throw Error('Invalid initial assignment');occupied.add(s.id);}
   this.people.set(d.id,d);
  }
  if(occupied.size!==this.slots.size)throw Error('Initial roster must be complete');
 }
 initial(){return Object.fromEntries([...this.people.values()].map(d=>[pk(d.id),{status:d.initialSlot===null?'available':'assigned',slot:d.initialSlot,xp:0,revision:0,since:0}]));}
 valid(r){
  const occupied=new Set(),counts=new Map();
  for(const d of this.people.values()){const v=r[pk(d.id)];if(!v||Object.keys(v).length!==5||!STATES.includes(v.status)||!int(v.xp)||!int(v.revision)||!int(v.since,0,r.clock.second))return false;
   if(['assigned','transit'].includes(v.status)){const s=this.slots.get(v.slot);if(!s||occupied.has(s.id)||this.units.get(s.unit).side!==d.side||(this.config.identityVersion===2&&this.units.get(s.unit).nation!==d.nation)||!d.qualifications.includes(s.qualification))return false;occupied.add(s.id);
    const k=r[kk(s.unit)];if(!k)return false;if(v.status==='assigned'){if(['lost','withdrawn'].includes(k.status))return false;counts.set(s.unit,(counts.get(s.unit)||0)+1);}else if(!['active','lost','withdrawn'].includes(k.status))return false;
   }else if(v.slot!==null)return false;
  }
  for(const u of this.units.values())if(['reserve','ordered','in_transit'].includes(r[kk(u.id)].status)&&(counts.get(u.id)||0)!==u.billets)return false;
  return true;
 }
 transition(a,b,keys){const allowed={assigned:['assigned','detached','wounded','dead','withdrawn'],available:['transit'],transit:['assigned','detached','wounded','dead'],detached:['assigned','available','wounded','dead'],wounded:['treatment','dead'],treatment:['available','dead',...(this.config.fieldClinicInterrupt?['wounded']:[])],dead:[],withdrawn:[]};
  for(const k of keys)if(k.startsWith('person:')){const x=a[k],y=b[k];if(!x||!y||!allowed[x.status].includes(y.status)||y.revision!==x.revision+1||y.since!==b.clock.second||y.xp<x.xp||((x.status!=='assigned'||y.status!=='assigned')&&y.xp!==x.xp))return false;}
  return true;
 }
 view(r){return [...this.people.values()].map(d=>({...d,rankLabel:rankLabel(d.side,d.rank,d.nation),...r[pk(d.id)]}));}
 assigned(r,id){return this.view(r).filter(p=>p.status==='assigned'&&this.slots.get(p.slot)?.unit===id);}
 occupancy(r,slot,except=null){return this.view(r).some(p=>p.id!==except&&p.slot===slot&&['assigned','transit'].includes(p.status));}
 kitEvent(r,id,type,outcomes){const members=this.assigned(r,id),changes={};
  if(type==='withdraw'){for(const p of members)changes[pk(p.id)]=this.next(p,'withdrawn',null,r.clock.second);return {ok:true,changes};}
  if(type!=='loss')return {ok:true,changes};
  if(!Array.isArray(outcomes)||outcomes.length!==members.length)return fail('DISPOSITIONS_REQUIRED');
  const byId=new Map(outcomes.map(o=>[o?.id,o]));if(byId.size!==members.length)return fail('DISPOSITIONS_REQUIRED');
  for(const p of members){const o=byId.get(p.id);if(!o||o.revision!==p.revision||!['dead','wounded','detached'].includes(o.status))return fail('INVALID_DISPOSITION');changes[pk(p.id)]=this.next(p,o.status,null,r.clock.second);}
  return {ok:true,changes};
 }
 next(p,status,slot,now,xp=p.xp){return {status,slot,xp,revision:p.revision+1,since:now};}
 plan(r,side,id,revision,type,args={}){
  const d=this.people.get(id);if(!d||d.side!==side)return fail('UNKNOWN_OR_FOREIGN');const p=r[pk(id)],now=r.clock.second;if(!int(revision)||p.revision!==revision)return fail('STALE_PERSON');if(!args||typeof args!=='object')return fail('BAD_ARGS');
  const current=p.slot?this.slots.get(p.slot):null,active=current&&r[kk(current.unit)].status==='active';let next,changes={};
  const target=()=>{const s=this.slots.get(args.slot);return s&&this.units.get(s.unit).side===side&&(this.config.identityVersion!==2||this.units.get(s.unit).nation===d.nation)&&r[kk(s.unit)].status==='active'&&d.qualifications.includes(s.qualification)&&!this.occupancy(r,s.id,id)&&s.id!==p.slot?s:null;};
  if(type==='reinforce'&&p.status==='available'){const s=target();if(!s)return fail('SLOT_UNAVAILABLE');const a=r[ak(side)],cost=this.config.reinforceCost;if(a.rp<cost)return fail('INSUFFICIENT_RP');changes[ak(side)]={...a,rp:a.rp-cost,spent:a.spent+cost};next=this.next(p,'transit',s.id,now);}
  else if(type==='arrival'&&p.status==='transit'){if(now-p.since<this.config.travel)return fail('IN_TRANSIT');if(!active)return fail('TARGET_UNAVAILABLE');next=this.next(p,'assigned',p.slot,now);}
  else if(type==='abort'&&p.status==='transit')next=this.next(p,'detached',null,now);
  else if(type==='assign'&&p.status==='detached'||type==='transfer'&&p.status==='assigned'&&active){const s=target();if(!s)return fail('SLOT_UNAVAILABLE');next=this.next(p,'assigned',s.id,now);}
  else if(type==='detach'&&p.status==='assigned'&&active)next=this.next(p,'detached',null,now);
  else if(type==='wound'&&(p.status==='assigned'&&active||['detached','transit'].includes(p.status)))next=this.next(p,'wounded',null,now);
  else if(type==='death'&&(p.status==='assigned'&&active||['detached','transit','wounded','treatment'].includes(p.status)))next=this.next(p,'dead',null,now);
  else if(type==='evacuate'&&p.status==='wounded')next=this.next(p,'treatment',null,now);
  else if(type==='heal'&&p.status==='treatment'){if(now-p.since<this.config.treatmentSeconds)return fail('IN_TREATMENT');next=this.next(p,'available',null,now);}
  else if(type==='recover'&&p.status==='detached')next=this.next(p,'available',null,now);
  else if(type==='xp'&&p.status==='assigned'&&active){if(!int(args.amount,1,100000)||!int(p.xp+args.amount))return fail('BAD_XP');next=this.next(p,'assigned',p.slot,now,p.xp+args.amount);}
  else return fail('ILLEGAL_PERSON_TRANSITION');
  changes[pk(id)]=next;
  // Eliminate an infantry formation on loss of its last remaining active member
  // by death. Other empty units retain identity and may be re-crewed if intact.
  if(type==='death'&&active&&this.units.get(current.unit).kind==='infantry'&&this.assigned(r,current.unit).length===1){const k=r[kk(current.unit)];changes[kk(current.unit)]={...k,status:'lost',endedAt:now};}
  return {ok:true,changes};
 }
}
module.exports={PersonnelDomain,withPersonnel,PERSON_STATES:STATES};
