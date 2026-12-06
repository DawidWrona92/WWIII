'use strict';
const {VersionedStore}=require('./versioned_store');
const {PersonnelDomain}=require('./personnel');
const {CommandDomain}=require('./command_domain');
const {LogisticsDomain}=require('./logistics_domain');
const {TransportDomain}=require('./transport_domain');
const {EquipmentDomain}=require('./equipment_domain');
const {MedicalDomain}=require('./medical_domain');
const {ExperienceDomain}=require('./experience_domain');
const {SupportDomain}=require('./support_domain');
const {ExtractionDomain}=require('./extraction_domain');
const {ConquerDomain}=require('./conquer_domain');
const {ensureIdentities}=require('./person_identity');
const SIDES=['US','VDV'];
const STATES=['reserve','ordered','in_transit','active','withdrawn','lost'];
const DELAY={infantry:20,team:25,vehicle:30,air:45};
const int=(n,min=0,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(n)&&n>=min&&n<=max;
const copy=x=>JSON.parse(JSON.stringify(x));
const freeze=x=>{if(x&&typeof x==='object'){Object.values(x).forEach(freeze);Object.freeze(x);}return x;};
const key=id=>'kit:'+id, acc=s=>'account:'+s;
const goodId=x=>typeof x==='string'&&/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}$/.test(x);
const fail=reason=>({ok:false,reason});
function category(u){
 if(u.kind==='air')return 'aviation';
 if(/_cmd$/.test(u.id))return 'command';
 if(/_supply$|_engineer$|_medic$/.test(u.id))return 'service';
 if(u.kind==='vehicle')return 'vehicles';
 if(/_rifle$|_assault$|_scout$/.test(u.id))return 'infantry';
 return 'support';
}
// Migration fixture only: legacy reserve_kits is additional to starting roster.
function fromLegacy(data,profile='P1',mode='conquer'){
 const c=data.match_config,p=c.profiles[profile],rules=c.modes[mode];
 if(!p||!rules)throw Error('Unknown legacy profile/mode');
 const m={schema:1,id:'legacy-'+profile+'-'+mode,classification:'test_fixture_not_historical',duration:rules.duration_s,rpCap:c.rp_cap,rpPerMinute:rules.rp_per_min,accounts:copy(c.rp_initial_by_faction),groups:[],units:[]};
 for(const side of SIDES){
  m.groups.push({id:side,side,parent:null,label:side+' task force (fixture)'});
  for(const g of ['command','infantry','vehicles','service','support','aviation'])m.groups.push({id:side+':'+g,side,parent:side,label:g});
  for(const u of data.units.filter(u=>u.faction===side&&p.unit_ids.includes(u.id))){
   const start=c.start_units[side].filter(id=>id===u.id).length,reserve=c.reserve_kits[u.id].count;
   if(!int(start,0,1000)||!int(reserve,0,1000))throw Error('Invalid source count');
   for(let n=1;n<=start+reserve;n++){
    const id=side+':'+u.id+':'+String(n).padStart(3,'0');
    m.units.push({id,side,group:side+':'+category(u),type:u.id,label:u.name,kind:u.kind,initial:n<=start?'active':'reserve',cost:u.cost_rp,unlock:Math.max(u.unlock_s||0,c.phase_unlock_s[u.phase-1]),travel:DELAY[u.kind],billets:u.headcount,asset:['vehicle','air','team'].includes(u.kind)?'equipment:'+id:null});
   }
  }
 }
 return m;
}
function validate(m){
 if(!m||m.schema!==1||!goodId(m.id)||!int(m.duration,1,86400)||!int(m.rpCap,1,100000000)||!int(m.rpPerMinute,0,1000000)||!Array.isArray(m.groups)||!Array.isArray(m.units)||!m.units.length)throw Error('Invalid manifest');
 for(const s of SIDES)if(!int(m.accounts?.[s],0,m.rpCap))throw Error('Invalid initial RP');
 const groups=new Map(),ids=new Set(),assets=new Set();
 for(const g of m.groups){if(!goodId(g.id)||groups.has(g.id)||!SIDES.includes(g.side))throw Error('Invalid/duplicate group');groups.set(g.id,g);}
 for(const g of groups.values()){
  const visited=new Set();let cur=g;
  while(cur){if(visited.has(cur.id)||cur.side!==g.side)throw Error('Group cycle/side mismatch');visited.add(cur.id);if(cur.parent===null)break;cur=groups.get(cur.parent);if(!cur)throw Error('Missing parent group');}
 }
 for(const s of SIDES)if([...groups.values()].filter(g=>g.side===s&&g.parent===null).length!==1)throw Error('Exactly one root per side');
 for(const u of m.units){
  if(!goodId(u.id)||ids.has(u.id)||!SIDES.includes(u.side)||groups.get(u.group)?.side!==u.side||!goodId(u.type)||typeof u.label!=='string'||!Object.hasOwn(DELAY,u.kind)||!['active','reserve'].includes(u.initial)||!int(u.cost,0,m.rpCap)||!int(u.unlock,0,86400)||!int(u.travel,1,86400)||!int(u.billets,1,1000))throw Error('Invalid/duplicate unit '+u.id);
  if(u.kind==='infantry'?u.asset!==null:!goodId(u.asset)||assets.has(u.asset))throw Error('Invalid/duplicate equipment '+u.id);
  ids.add(u.id);if(u.asset!==null)assets.add(u.asset);
 }
 for(const s of SIDES)if(!m.units.some(u=>u.side===s))throw Error('Empty side');
 return true;
}
class FormationLedger{
 #m;#defs;#store;#personnel;#command;#logistics;#transport;#equipment;#medical;#experience;#support;#extraction;#conquer;
 constructor(manifest){
  this.#m=freeze(ensureIdentities(copy(manifest)));validate(this.#m);this.#defs=new Map(this.#m.units.map(u=>[u.id,u]));
  const r={clock:{second:0}};
  for(const s of SIDES)r[acc(s)]={rp:this.#m.accounts[s],income:0,spent:0,refund:0,overflow:0};
  for(const u of this.#m.units)r[key(u.id)]={status:u.initial,revision:0,orderedAt:null,dispatchedAt:null,activeAt:u.initial==='active'?0:null,endedAt:null};
  this.#personnel=this.#m.personnel===undefined?null:new PersonnelDomain(this.#m);
  if(this.#personnel)Object.assign(r,this.#personnel.initial());
  this.#command=this.#m.command===undefined?null:new CommandDomain(this.#m);
  if(this.#command)Object.assign(r,this.#command.initial());
  this.#logistics=this.#m.logistics===undefined?null:new LogisticsDomain(this.#m);
  if(this.#logistics)Object.assign(r,this.#logistics.initial());
  this.#transport=this.#m.transport===undefined?null:new TransportDomain(this.#m,this.#logistics);
  if(this.#transport)Object.assign(r,this.#transport.initial());
  this.#equipment=this.#m.equipment===undefined?null:new EquipmentDomain(this.#m,this.#logistics);
  if(this.#equipment){Object.assign(r,this.#equipment.initial());this.#logistics.equipment=this.#equipment;}
  this.#medical=this.#m.medical===undefined?null:new MedicalDomain(this.#m,this.#personnel,this.#logistics,this.#transport);
  if(this.#medical){Object.assign(r,this.#medical.initial());this.#transport.medical=this.#medical;}
  this.#experience=this.#m.experience===undefined?null:new ExperienceDomain(this.#m,this.#personnel,this.#transport);
  if(this.#experience)Object.assign(r,this.#experience.initial());
  this.#support=this.#m.support===undefined?null:new SupportDomain(this.#m,this.#logistics,this.#transport);
  if(this.#support){Object.assign(r,this.#support.initial());this.#logistics.support=this.#support;}
  this.#extraction=this.#m.extraction===undefined?null:new ExtractionDomain(this.#m,this.#logistics,this.#transport);
  if(this.#extraction){Object.assign(r,this.#extraction.initial());this.#transport.extraction=this.#extraction;}
  this.#conquer=this.#m.conquer===undefined?null:new ConquerDomain(this.#m,this.#logistics,this.#transport);
  if(this.#conquer)Object.assign(r,this.#conquer.initial());
  this.#store=new VersionedStore(r,s=>this.#valid(s),(a,b,keys)=>this.#transition(a,b,keys));
 }
 #valid(s){
  if(Object.keys(s).length!==this.#defs.size+3+(this.#personnel?.people.size||0)+(this.#command?.count()||0)+(this.#logistics?.count()||0)+(this.#transport?.count()||0)+(this.#equipment?.count()||0)+(this.#medical?.count()||0)+(this.#experience?.count()||0)+(this.#support?.count()||0)+(this.#extraction?.count()||0)+(this.#conquer?.count()||0)||!int(s.clock?.second,0,this.#m.duration))return false;
  for(const side of SIDES){const a=s[acc(side)];if(!a||!Object.values(a).every(x=>int(x))||Object.keys(a).length!==5||a.rp>this.#m.rpCap||a.refund>a.spent||a.income!==Math.floor(s.clock.second*this.#m.rpPerMinute/60)||this.#m.accounts[side]+a.income+a.refund-a.spent-a.overflow!==a.rp)return false;}
  for(const u of this.#defs.values()){
   const v=s[key(u.id)];if(!v||!STATES.includes(v.status)||!int(v.revision)||Object.keys(v).length!==6)return false;
   for(const f of ['orderedAt','dispatchedAt','activeAt','endedAt'])if(v[f]!==null&&!int(v[f],0,s.clock.second))return false;
   if(v.status==='reserve'&&['orderedAt','dispatchedAt','activeAt','endedAt'].some(f=>v[f]!==null))return false;
   if(v.status==='ordered'&&(v.orderedAt===null||v.dispatchedAt!==null||v.activeAt!==null||v.endedAt!==null))return false;
   if(v.status==='in_transit'&&(v.dispatchedAt===null||v.orderedAt===null||v.dispatchedAt<v.orderedAt||v.activeAt!==null||v.endedAt!==null))return false;
   if(v.status==='active'&&(v.activeAt===null||v.endedAt!==null))return false;
   if(['lost','withdrawn'].includes(v.status)&&v.endedAt===null)return false;
  }
  return (!this.#personnel||this.#personnel.valid(s))&&(!this.#command||this.#command.valid(s))&&(!this.#logistics||this.#logistics.valid(s))&&(!this.#transport||this.#transport.valid(s))&&(!this.#equipment||this.#equipment.valid(s))&&(!this.#medical||this.#medical.valid(s))&&(!this.#experience||this.#experience.valid(s))&&(!this.#support||this.#support.valid(s))&&(!this.#extraction||this.#extraction.valid(s))&&(!this.#conquer||this.#conquer.valid(s));
 }
 #transition(a,b,keys){
  const allowed={reserve:['ordered'],ordered:['reserve','in_transit'],in_transit:['active','lost'],active:['withdrawn','lost'],withdrawn:[],lost:[]};
  if(b.clock.second<a.clock.second)return false;
  for(const k of keys)if(k.startsWith('kit:')){
   const x=a[k],y=b[k];if(!x||!y||!allowed[x.status].includes(y.status)||y.revision!==x.revision+(x.status==='reserve'?1:0))return false;
  }
  return (!this.#personnel||this.#personnel.transition(a,b,keys))&&(!this.#command||this.#command.transition(a,b,keys))&&(!this.#logistics||this.#logistics.transition(a,b,keys))&&(!this.#transport||this.#transport.transition(a,b,keys))&&(!this.#equipment||this.#equipment.transition(a,b,keys))&&(!this.#medical||this.#medical.transition(a,b,keys))&&(!this.#experience||this.#experience.transition(a,b,keys))&&(!this.#support||this.#support.transition(a,b,keys))&&(!this.#extraction||this.#extraction.transition(a,b,keys))&&(!this.#conquer||this.#conquer.transition(a,b,keys));
 }
 manifest(){return this.#m;}
 snapshot(){return this.#store.snapshot();}
 view(){const s=this.snapshot().records;return {second:s.clock.second,accounts:Object.fromEntries(SIDES.map(f=>[f,s[acc(f)]])),units:this.#m.units.map(u=>({...u,...s[key(u.id)]}))};}
 summary(){const v=this.view(),out={};for(const side of SIDES){const units=v.units.filter(u=>u.side===side),counts=Object.fromEntries(STATES.map(s=>[s,units.filter(u=>u.status===s).length]));out[side]={...counts,total:units.length,billets:units.reduce((n,u)=>n+u.billets,0),rp:v.accounts[side].rp};}return out;}
 #apply(id,reads,writes,apply,snapshot){return this.#store.transact(this.#store.prepare({id,reads,writes,apply},snapshot));}
 // Trusted clock; no direct player credit API. Integer accumulation avoids drift.
 advance(second){const snap=this.snapshot(),old=snap.records.clock.second;if(!int(second,old,this.#m.duration))return fail('TIME');if(second===old)return {ok:true};return this.#apply('clock:'+second,['clock',...SIDES.map(acc)],['clock',...SIDES.map(acc)],tx=>{tx.write('clock',{second});for(const side of SIDES){const a=tx.read(acc(side)),income=Math.floor(second*this.#m.rpPerMinute/60),gross=a.rp+income-a.income,rp=Math.min(this.#m.rpCap,gross);tx.write(acc(side),{...a,income,rp,overflow:a.overflow+gross-rp});}},snap);}
 #lookup(side,id,revision){const u=this.#defs.get(id);if(!u||u.side!==side)return {error:'UNKNOWN_OR_FOREIGN'};const snap=this.snapshot(),v=snap.records[key(id)];if(!int(revision)||v.revision!==revision)return {error:'STALE_REVISION'};if(snap.records.clock.second>=this.#m.duration)return {error:'MATCH_ENDED'};return {u,v,snap,now:snap.records.clock.second};}
 call(side,id,revision,destination){const q=this.#lookup(side,id,revision);if(q.error)return fail(q.error);const {u,v,snap,now}=q,a=snap.records[acc(side)];if(v.status!=='reserve')return fail('NOT_RESERVE');if(now<u.unlock)return fail('LOCKED');if(a.rp<u.cost)return fail('INSUFFICIENT_RP');const next=v.revision+1;if(!int(next))return fail('REVISION_OVERFLOW');const routing=this.#command?.route(snap.records,side,id,destination);if(routing&&!routing.ok)return routing;
  const writes=[key(id),acc(side),...(routing?['route:'+id]:[])];const reads=routing?['clock',key(id),acc(side),'route:'+id,...(destination&&snap.records['c2:'+destination]?['c2:'+destination]:[])]:['clock',key(id),acc(side)];const result=this.#apply('call:'+id+':'+next,reads,writes,tx=>{if(routing)tx.write('route:'+id,routing.record);const x=tx.read(acc(side));tx.write(acc(side),{...x,rp:x.rp-u.cost,spent:x.spent+u.cost});tx.write(key(id),{status:'ordered',revision:next,orderedAt:now,dispatchedAt:null,activeAt:null,endedAt:null});},snap);return result.ok?{...result,revision:next,token:id+'@'+next,...(routing?{route:routing.record}:{})}:result;}
 cancel(side,id,revision){const q=this.#lookup(side,id,revision);if(q.error)return fail(q.error);const {u,v,snap}=q;if(v.status!=='ordered')return fail('NOT_CANCELLABLE');const routing=this.#command?.clear(snap.records,id);const keys=['clock',key(id),acc(side),...(routing?['route:'+id]:[])];return this.#apply('cancel:'+id,keys,keys.filter(k=>k!=='clock'),tx=>{if(routing)tx.write('route:'+id,routing);const a=tx.read(acc(side)),gross=a.rp+u.cost,rp=Math.min(this.#m.rpCap,gross);tx.write(acc(side),{...a,rp,refund:a.refund+u.cost,overflow:a.overflow+gross-rp});tx.write(key(id),{status:'reserve',revision,orderedAt:null,dispatchedAt:null,activeAt:null,endedAt:null});},snap);}
 // Trusted domain events only. A real transport adapter must confirm physical arrival/loss.
 event(side,id,revision,type,outcomes,delivery){const q=this.#lookup(side,id,revision);if(q.error)return fail(q.error);const {u,v,snap,now}=q;let next;
  if(type==='dispatch'&&v.status==='ordered')next={...v,status:'in_transit',dispatchedAt:now};
  else if(type==='arrival'&&v.status==='in_transit'){if(now-v.dispatchedAt<u.travel)return fail('IN_TRANSIT');next={...v,status:'active',activeAt:now};}
  else if(type==='loss'&&['in_transit','active'].includes(v.status))next={...v,status:'lost',endedAt:now};
  else if(type==='withdraw'&&v.status==='active')next={...v,status:'withdrawn',endedAt:now};
  else return fail('ILLEGAL_TRANSITION');
  if(this.#command&&['dispatch','arrival'].includes(type)){const gate=this.#command.gate(snap.records,side,id,type,delivery);if(!gate.ok)return gate;}
  if(this.#personnel){const p=this.#personnel.kitEvent(snap.records,id,type,outcomes);if(!p.ok)return p;const changes={...p.changes,[key(id)]:next};if(this.#transport&&['loss','withdraw'].includes(type)){const t=this.#transport.terminal(snap.records,id,type,delivery?.passengers,this.#personnel,changes);if(!t.ok)return t;}if(this.#medical&&['loss','withdraw'].includes(type)){const z=this.#medical.terminal(snap.records,id,type,delivery?.patients,changes);if(!z.ok)return z;}if(this.#extraction&&['loss','withdraw'].includes(type)){const e=this.#extraction.terminal(snap.records,id,type,delivery,changes);if(!e.ok)return e;}if(this.#command&&['arrival','loss','withdraw'].includes(type)&&snap.records['route:'+id].target!==null)changes['route:'+id]=this.#command.clear(snap.records,id);return this.#commitPersonnel(type+':'+id,snap,changes);}
  return this.#apply(type+':'+id,['clock',key(id)],[key(id)],tx=>tx.write(key(id),next),snap);
 }
 // Personnel uses the same store as kits and accounts, not a second ledger.
 #commitPersonnel(id,snap,changes){if(this.#command)this.#command.reconcile(snap.records,changes);if(this.#logistics)this.#logistics.reconcile(snap.records,changes);if(this.#transport)this.#transport.reconcile(snap.records,changes);if(this.#medical)this.#medical.reconcile(snap.records,changes);const keys=Object.keys(changes);if(!keys.length)return {ok:true};return this.#apply(id,['clock',...keys],keys,tx=>{for(const k of keys)tx.write(k,changes[k]);},snap);}
 personnel(){return this.#personnel?this.#personnel.view(this.snapshot().records):[];}
 // Trusted host events: location/medical facility/physical transport checks belong to adapters.
 personEvent(side,id,revision,type,args={}){if(!this.#personnel)return fail('PERSONNEL_DISABLED');const snap=this.snapshot();if(snap.records.clock.second>=this.#m.duration)return fail('MATCH_ENDED');const med=this.#medical?.guardPerson(type);if(med&&!med.ok)return med;const exp=this.#experience?.guardPerson(snap.records,id,type,args);if(exp&&!exp.ok)return exp;const g=this.#transport?.guardPerson(snap.records,id,type,args);if(g&&!g.ok)return g;const p=this.#personnel.plan(snap.records,side,id,revision,type,args);return p.ok?this.#commitPersonnel(type+':'+id,snap,p.changes):p;}
 // AW-07: same store as kits, persons and RP.
 commandView(){return this.#command?this.#command.view(this.snapshot().records):null;}
 commandEvent(side,id,revision,type,args={}){if(!this.#command)return fail('C2_DISABLED');const snap=this.snapshot();if(snap.records.clock.second>=this.#m.duration)return fail('MATCH_ENDED');const g=this.#transport?.guardCommand(snap.records,id,type,args);if(g&&!g.ok)return g;const p=this.#command.plan(snap.records,side,id,revision,type,args);return p.ok?this.#commitPersonnel('c2:'+type+':'+id,snap,p.changes):p;}
 reroute(side,id,revision,routeRevision,destination){if(!this.#command)return fail('C2_DISABLED');const q=this.#lookup(side,id,revision);if(q.error)return fail(q.error);const {v,snap}=q;if(!['ordered','in_transit'].includes(v.status))return fail('NOT_PENDING');const old=snap.records['route:'+id];if(old.revision!==routeRevision)return fail('STALE_ROUTE');const p=this.#command.route(snap.records,side,id,destination);if(!p.ok)return p;return this.#commitPersonnel('reroute:'+id,snap,{['route:'+id]:p.record});}
 logisticsView(){return this.#logistics?this.#logistics.view(this.snapshot().records):null;}
 logisticsEvent(side,id,revision,type,args={}){if(!this.#logistics)return fail('LOGISTICS_DISABLED');const snap=this.snapshot();if(snap.records.clock.second>=this.#m.duration)return fail('MATCH_ENDED');const med=this.#medical?.guardLog(type,args);if(med&&!med.ok)return med;const g=this.#transport?.guardLog(snap.records,id,type,args);if(g&&!g.ok)return g;const p=this.#logistics.plan(snap.records,side,id,revision,type,args);return p.ok?this.#commitPersonnel('log:'+type+':'+id,snap,p.changes):p;}
 transportView(){return this.#transport?this.#transport.view(this.snapshot().records):null;}
 transportEvent(side,id,revision,type,args={}){if(!this.#transport)return fail('TRANSPORT_DISABLED');const snap=this.snapshot();if(snap.records.clock.second>=this.#m.duration)return fail('MATCH_ENDED');const p=this.#transport.plan(snap.records,side,id,revision,type,args);return p.ok?this.#commitPersonnel('transport:'+type+':'+id,snap,p.changes):p;}
 equipmentView(){return this.#equipment?this.#equipment.view(this.snapshot().records):null;}
 equipmentEvent(side,id,revision,type,args={}){if(!this.#equipment)return fail('EQUIPMENT_DISABLED');const snap=this.snapshot();if(snap.records.clock.second>=this.#m.duration)return fail('MATCH_ENDED');const p=this.#equipment.plan(snap.records,side,id,revision,type,args);return p.ok?this.#commitPersonnel('equipment:'+type+':'+id,snap,p.changes):p;}
 medicalView(){return this.#medical?this.#medical.view(this.snapshot().records):null;}
 medicalEvent(side,id,revision,type,args={}){if(!this.#medical)return fail('MEDICAL_DISABLED');const snap=this.snapshot();if(snap.records.clock.second>=this.#m.duration)return fail('MATCH_ENDED');const p=this.#medical.plan(snap.records,side,id,revision,type,args);return p.ok?this.#commitPersonnel('medical:'+type+':'+id,snap,p.changes):p;}
 experienceView(){return this.#experience?this.#experience.view(this.snapshot().records):null;}
 experienceEvent(side,id,revision,type,args={}){if(!this.#experience)return fail('EXPERIENCE_DISABLED');const snap=this.snapshot();if(snap.records.clock.second>=this.#m.duration)return fail('MATCH_ENDED');const p=this.#experience.plan(snap.records,side,id,revision,type,args);return p.ok?this.#commitPersonnel('exp:'+type+':'+id,snap,p.changes):p;}
 supportView(){return this.#support?this.#support.view(this.snapshot().records):null;}
 supportEvent(side,id,revision,type,args={}){if(!this.#support)return fail('SUPPORT_DISABLED');const snap=this.snapshot();if(snap.records.clock.second>=this.#m.duration)return fail('MATCH_ENDED');const p=this.#support.plan(snap.records,side,id,revision,type,args);return p.ok?this.#commitPersonnel('support:'+type+':'+id,snap,p.changes):p;}
 extractionView(){return this.#extraction?this.#extraction.view(this.snapshot().records):null;}
 extractionEvent(side,id,revision,type,args={}){if(!this.#extraction)return fail('EXTRACTION_DISABLED');const snap=this.snapshot();if(snap.records.clock.second>=this.#m.duration)return fail('MATCH_ENDED');const p=this.#extraction.plan(snap.records,side,id,revision,type,args);return p.ok?this.#commitPersonnel('ext:'+type+':'+id,snap,p.changes):p;}
 conquerView(){return this.#conquer?this.#conquer.view(this.snapshot().records):null;}
 conquerEvent(side,id,revision,type,args={}){if(!this.#conquer)return fail('CONQUER_DISABLED');const snap=this.snapshot();if(snap.records.clock.second>=this.#m.duration&&type!=='finalize')return fail('MATCH_ENDED');const p=this.#conquer.plan(snap.records,side,id,revision,type,args);return p.ok?this.#commitPersonnel('conq:'+type+':'+id,snap,p.changes):p;}
 // Commands from both sides have disjoint writes. Each side preserves FIFO;
 // recompute each intent on fresh state, never retry a rejected request implicitly.
 batch(commands,{reverseSides=false}={}){
  const allowed=['call','cancel','reroute','personEvent','commandEvent','logisticsEvent','transportEvent','equipmentEvent','medicalEvent','experienceEvent','supportEvent','extractionEvent','conquerEvent'];
  if(!Array.isArray(commands))throw Error('Invalid batch');const seen=new Set();
  for(const c of commands){if(!c||!SIDES.includes(c.side)||!int(c.seq,1)||!allowed.includes(c.type)||seen.has(c.side+':'+c.seq))throw Error('Invalid/duplicate command sequence');seen.add(c.side+':'+c.seq);}
  const run=c=>{
   if(c.type==='call'||c.type==='cancel')return this[c.type](c.side,c.id,c.revision,c.destination);
   if(c.type==='reroute')return this.reroute(c.side,c.id,c.revision,c.routeRevision,c.destination);
   return this[c.type](c.side,c.id,c.revision,c.event,c.args);
  };
  const out=[];for(const side of reverseSides?[...SIDES].reverse():SIDES)for(const c of commands.filter(x=>x.side===side).sort((a,b)=>a.seq-b.seq))out.push({side,seq:c.seq,...run(c)});
  return out.sort((a,b)=>SIDES.indexOf(a.side)-SIDES.indexOf(b.side)||a.seq-b.seq);
 }
}
module.exports={FormationLedger,fromLegacy,validate,STATES};
