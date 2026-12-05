'use strict';
const assert=require('node:assert/strict');
const {FormationLedger}=require('../core/formation_ledger');
const {compileMedical}=require('../design/compile-aw12');
const results=['company','reinforced','battalion'].flatMap(scale=>['conquer','extraction'].map(mode=>compileMedical(scale,mode)));
const m=results[0].manifest,fresh=(manifest=m)=>new FormationLedger(manifest);
const v=(l,id)=>l.view().units.find(u=>u.id===id);
const p=(l,id)=>l.personnel().find(x=>x.id===id);
const t=(l,id)=>l.transportView().find(u=>u.id===id);
const log=(l,id)=>l.logisticsView().units.find(u=>u.id===id);
const med=(l,id)=>l.medicalView().patients.find(x=>x.id===id);
const home=(l,side)=>l.logisticsView().depots.find(d=>d.id===side+':HOME');
const find=(l,type)=>l.view().units.find(u=>u.type===type&&u.status==='active').id;
const members=(l,id)=>l.personnel().filter(x=>x.status==='assigned'&&l.manifest().personnel.slots.some(s=>s.id===x.slot&&s.unit===id));
function reject(l,f,reason){const before=l.snapshot(),r=f();assert(!r.ok);if(reason)assert.equal(r.reason,reason);assert.deepEqual(l.snapshot(),before);}
function tr(l,id,event,args={}){const x=t(l,id);return l.transportEvent(x.side,id,x.revision,event,{confirmed:true,unitId:id,revision:x.revision,event,...args});}
function place(l,id,site='game-a'){assert(tr(l,id,'place',{site}).ok);}
function pe(l,id,event,args={}){const x=p(l,id);return l.personEvent(x.side,id,x.revision,event,args);}
function ev(l,id,event,args={}){const x=med(l,id);return l.medicalEvent(x.side,id,x.revision,event,{confirmed:true,personId:id,personRevision:x.personRevision,revision:x.revision,event,...args});}
function actor(l,id,event,unit){return ev(l,id,event,{actor:unit,actorRevision:log(l,unit).revision});}
function wound(l,unit){const q=members(l,unit)[0];assert(q);assert(pe(l,q.id,'wound').ok);return q.id;}
function arrive(l,type){
 const u=l.view().units.find(u=>u.type===type&&u.status==='reserve');assert(u,type);
 if(u.unlock>l.view().second)l.advance(u.unlock);
 const a=l.call(u.side,u.id,u.revision,u.side==='US'?'HOME_US':'HOME_VDV');assert(a.ok);
 const ack=event=>({confirmed:true,unitId:u.id,kitRevision:a.revision,event,target:a.route.target,epoch:a.route.epoch,revision:a.route.revision});
 assert(l.event(u.side,u.id,a.revision,'dispatch',undefined,ack('dispatch')).ok);l.advance(l.view().second+u.travel);assert(l.event(u.side,u.id,a.revision,'arrival',undefined,ack('arrival')).ok);return u.id;
}
function setup(l,side='US',site='game-a'){
 const rifle=find(l,side==='US'?'us_rifle':'vdv_rifle'),aid=l.view().units.find(u=>u.type===(side==='US'?'us_medic':'vdv_medic')&&u.status==='active')?.id||arrive(l,side==='US'?'us_medic':'vdv_medic'),truck=find(l,side==='US'?'us_m35':'su_gaz');
 place(l,rifle,site);place(l,aid,site);place(l,truck,site);return {rifle,aid,truck};
}
function admit(l,id){return ev(l,id,'admit',{depotRevision:home(l,p(l,id).side).revision});}
function loss(l,id,patients){const u=v(l,id);return l.event(u.side,id,u.revision,'loss',members(l,id).map(x=>({id:x.id,revision:x.revision,status:'detached'})),{patients});}
let n=0;function test(label,fn){fn();n++;console.log('PASS '+label);}

const eq=(l,id)=>l.equipmentView().find(u=>u.id===id);
function repair(l,id,event,channel,actor){
 const x=eq(l,id);
 return l.equipmentEvent(x.side,id,x.condition.revision,event,{confirmed:true,unitId:id,revision:x.condition.revision,event,channel,actor,actorRevision:actor?log(l,actor).revision:undefined});
}
function cargo(l,id,direction,other,amount){
 const x=log(l,id),d=l.logisticsView().depots.find(d=>d.id===other);
 assert(l.logisticsEvent(x.side,id,x.revision,'begin',{direction,other,amount,otherRevision:d.revision}).ok);
 assert(l.advance(l.view().second+5).ok);
 const y=log(l,id),j=y.job;
 assert(l.logisticsEvent(y.side,id,y.revision,'complete',{confirmed:true,unitId:id,revision:y.revision,token:j.token,other:j.other,direction:j.direction,amount:j.amount}).ok);
}
function move(l,id,site){assert(tr(l,id,'moveStart').ok);assert(tr(l,id,'moveEnd',{site}).ok);}
function field(l){
 const {rifle,aid,truck}=setup(l,'US','US:HOME'),eng=find(l,'us_engineer'),site='clinic-site',f='US:FOB:1';
 place(l,eng,site);
 const b=l.logisticsView().depots.find(d=>d.id===f),x=log(l,eng);
 assert(l.logisticsEvent('US',eng,x.revision,'build',{confirmed:true,unitId:eng,revision:x.revision,action:'build',depotId:f,depotRevision:b.revision,siteId:site}).ok);
 const a={A:0,X:0,F:0,B:0,M:3};cargo(l,truck,'load','US:HOME',a);move(l,truck,site);cargo(l,truck,'unload',f,a);move(l,aid,site);move(l,rifle,site);
 return {rifle,aid,truck,eng,site,f};
}
function fieldAdmit(l,id,f,aid){const d=l.logisticsView().depots.find(d=>d.id===f);return ev(l,id,'admit',{facility:f,depotRevision:d.revision,actor:aid,actorRevision:log(l,aid).revision});}
test('six closure manifests and opt-in parameters',()=>{for(const r of results){const l=fresh(r.manifest);assert.equal(r.manifest.equipment.repairSeconds,15);assert.equal(r.manifest.medical.fieldBeds,2);assert.equal(l.medicalView().facilities.length,2);assert(l.equipmentView().filter(x=>x.condition).every(x=>x.condition.job===null));}});
test('timed repair cannot be completed early or bypassed, charges only once',()=>{
 const l=fresh(),id=find(l,'us_m35'),eng=find(l,'us_engineer');place(l,id);place(l,eng);
 assert(repair(l,id,'fault','mobility').ok);const b=log(l,eng).stock.B;
 reject(l,()=>repair(l,id,'repair','mobility',eng),'USE_TIMED_REPAIR');
 assert(repair(l,id,'beginRepair','mobility',eng).ok);assert.equal(log(l,eng).stock.B,b);
 reject(l,()=>repair(l,id,'completeRepair','mobility',eng),'REPAIR_PENDING');
 l.advance(l.view().second+15);assert(repair(l,id,'completeRepair','mobility',eng).ok);assert.equal(log(l,eng).stock.B,b-1);assert(eq(l,id).condition.mobility);
 reject(l,()=>repair(l,id,'completeRepair','mobility',eng),'NO_REPAIR');
});
test('movement and crew loss interrupt repair without charging materials',()=>{
 const l=fresh(),id=find(l,'us_m35'),eng=find(l,'us_engineer');place(l,id);place(l,eng);
 assert(repair(l,id,'fault','mobility').ok);const b=log(l,eng).stock.B;
 assert(repair(l,id,'beginRepair','mobility',eng).ok);move(l,eng,'other');assert.equal(eq(l,id).condition.job,null);assert.equal(log(l,eng).stock.B,b);
 move(l,eng,'game-a');assert(repair(l,id,'beginRepair','mobility',eng).ok);
 const slots=l.manifest().personnel.slots.filter(s=>s.unit===eng&&s.role==='Engineer');
 for(const s of slots){const q=l.personnel().find(p=>p.slot===s.id);assert(pe(l,q.id,'wound').ok);}
 assert.equal(eq(l,id).condition.job,null);assert.equal(log(l,eng).stock.B,b);
});
test('field clinic consumes delivered M, requires staff and preserves XP',()=>{
 const l=fresh(),{rifle,aid,f}=field(l),q=members(l,rifle)[0];assert(pe(l,q.id,'xp',{amount:125}).ok);assert(pe(l,q.id,'wound').ok);assert(actor(l,q.id,'stabilize',aid).ok);
 const d=()=>l.logisticsView().depots.find(d=>d.id===f);
 reject(l,()=>ev(l,q.id,'admit',{facility:f,depotRevision:d().revision}),'NO_CLINIC_STAFF');
 assert(fieldAdmit(l,q.id,f,aid).ok);assert.equal(d().stock.M,2);
 l.advance(l.view().second+60);assert(ev(l,q.id,'release').ok);assert.equal(p(l,q.id).xp,125);assert.equal(p(l,q.id).status,'available');
});
test('field clinic beds are finite and destruction interrupts treatment atomically',()=>{
 const l=fresh(),{rifle,aid,f,site}=field(l),ids=[];
 for(let i=0;i<3;i++){const id=wound(l,rifle);ids.push(id);assert(actor(l,id,'stabilize',aid).ok);}
 assert(fieldAdmit(l,ids[0],f,aid).ok);assert(fieldAdmit(l,ids[1],f,aid).ok);
 reject(l,()=>fieldAdmit(l,ids[2],f,aid),'NO_BED');
 const d=l.logisticsView().depots.find(d=>d.id===f);
 assert(l.logisticsEvent('US',f,d.revision,'destroy',{confirmed:true,depotId:f,revision:d.revision}).ok);
 assert(!l.medicalView().facilities.some(x=>x.id===f));
 for(const id of ids.slice(0,2)){assert.equal(p(l,id).status,'wounded');assert.equal(med(l,id).site,site);assert(!med(l,id).stabilized);}
 assert.equal(l.logisticsView().accounts.US.lost.M,1);
});
test('wound aboard retains occupied seat until individual disembarkation',()=>{
 const l=fresh(),{rifle,aid,truck}=setup(l),id=members(l,rifle)[0].id;
 assert(tr(l,truck,'board',{passenger:rifle,passengerRevision:t(l,rifle).revision}).ok);
 assert(tr(l,truck,'moveStart').ok);assert(pe(l,id,'wound').ok);assert.equal(med(l,id).seat,'passenger');assert.equal(med(l,id).carrier,truck);assert.equal(log(l,truck).occupancy.passengers,9);
 assert(tr(l,truck,'moveEnd',{site:'game-b'}).ok);
 assert(actor(l,id,'leave',truck).ok);assert.equal(log(l,truck).occupancy.passengers,8);assert.equal(med(l,id).site,'game-b');assert.equal(med(l,id).carrier,null);
});
test('injured driver remains in crew seat until helper removes him',()=>{
 const l=fresh(),{aid,truck}=setup(l),slot=m.personnel.slots.find(s=>s.unit===truck&&s.role==='Driver'),id=l.personnel().find(p=>p.slot===slot.id).id;
 assert(tr(l,truck,'moveStart').ok);assert(pe(l,id,'wound').ok);assert.equal(med(l,id).seat,'crew');assert.equal(med(l,id).crewSlot,slot.id);assert(tr(l,truck,'moveEnd',{site:'game-a'}).ok);
 const r=l.personnel().find(p=>p.side==='US'&&p.status==='available'&&p.qualifications.includes(slot.qualification));if(r)reject(l,()=>pe(l,r.id,'reinforce',{slot:slot.id}),'OCCUPIED_CASUALTY_SEAT');
 assert(ev(l,id,'leave',{actor:truck,actorRevision:log(l,truck).revision,helper:aid,helperRevision:log(l,aid).revision}).ok);
 assert.equal(med(l,id).crewSlot,null);assert.equal(med(l,id).site,'game-a');
});
test('individual death aboard frees seat, including last passenger',()=>{
 const l=fresh(),{rifle,truck}=setup(l);assert(tr(l,truck,'board',{passenger:rifle,passengerRevision:t(l,rifle).revision}).ok);
 for(const q of members(l,rifle))assert(pe(l,q.id,'death').ok);
 assert.equal(log(l,truck).occupancy.passengers,0);assert.equal(v(l,rifle).status,'lost');
});
test('departure of last field medic interrupts treatment, no free healing',()=>{
 const l=fresh(),{rifle,aid,f}=field(l),id=wound(l,rifle);assert(actor(l,id,'stabilize',aid).ok);assert(fieldAdmit(l,id,f,aid).ok);
 move(l,aid,'other');assert.equal(p(l,id).status,'wounded');assert(!med(l,id).stabilized);assert(!l.medicalView().facilities.find(x=>x.id===f).staffed);
});
test('fictional air encounter settles resource and effect once, does not create kills',()=>{
 const l=fresh(results[4].manifest),aa=arrive(l,'vdv_aa'),air=arrive(l,'us_ah1s');place(l,aa);place(l,air);assert(tr(l,air,'depart',{target:'game-b'}).ok);
 const event=outcome=>{const x=eq(l,aa),y=eq(l,air);return {confirmed:true,unitId:aa,revision:x.condition.revision,event:'airEncounter',target:air,targetRevision:y.condition.revision,actorRevision:log(l,aa).revision,outcome};};
 const use=args=>l.equipmentEvent('VDV',aa,args.revision,'airEncounter',args),x=log(l,aa).stock.X,people=l.personnel();
 reject(l,()=>l.logisticsEvent('VDV',aa,log(l,aa).revision,'consume',{action:'air_defense'}),'USE_AIR_ENCOUNTER');
 const a=event('no_effect');assert(use(a).ok);assert.equal(log(l,aa).stock.X,x-1);assert(eq(l,air).condition.operation);
 reject(l,()=>use(a),'INVALID_ENCOUNTER');const b=event('interrupted');assert(use(b).ok);assert(!eq(l,air).condition.operation);
 assert.deepEqual(l.personnel(),people);assert.equal(v(l,air).status,'active');reject(l,()=>tr(l,air,'support',{action:'engage'}),'EQUIPMENT_UNAVAILABLE');
});
test('one technician cannot open concurrent repairs, cancel is lossless',()=>{
 const l=fresh(),id=find(l,'us_m35'),eng=find(l,'us_engineer'),other=arrive(l,'us_m151');place(l,id);place(l,eng);place(l,other);
 assert(repair(l,id,'fault','operation').ok);assert(repair(l,other,'fault','mobility').ok);
 const b=log(l,eng).stock.B;assert(repair(l,id,'beginRepair','operation',eng).ok);
 reject(l,()=>repair(l,other,'beginRepair','mobility',eng),'ACTOR_BUSY');assert(repair(l,id,'cancelRepair','operation',eng).ok);
 assert.equal(log(l,eng).stock.B,b);assert(repair(l,other,'beginRepair','mobility',eng).ok);
 l.advance(l.view().second+15);assert(repair(l,other,'completeRepair','mobility',eng).ok);assert.equal(log(l,eng).stock.B,b-1);
});
test('integrated recovery scenario uses same repaired truck and same veteran',()=>{
 const l=fresh(),{rifle,aid,truck,eng,site,f}=field(l),q=members(l,rifle)[0];
 assert(pe(l,q.id,'xp',{amount:125}).ok);assert(pe(l,q.id,'wound').ok);assert(actor(l,q.id,'stabilize',aid).ok);assert(actor(l,q.id,'board',truck).ok);
 assert(repair(l,truck,'fault','mobility').ok);reject(l,()=>tr(l,truck,'moveStart'),'EQUIPMENT_UNAVAILABLE');
 assert(repair(l,truck,'beginRepair','mobility',eng).ok);l.advance(l.view().second+15);assert(repair(l,truck,'completeRepair','mobility',eng).ok);
 move(l,truck,'US:HOME');move(l,truck,site);assert(actor(l,q.id,'leave',truck).ok);assert(fieldAdmit(l,q.id,f,aid).ok);
 l.advance(l.view().second+60);assert(ev(l,q.id,'release').ok);assert.equal(p(l,q.id).xp,125);
 assert(pe(l,q.id,'reinforce',{slot:q.slot}).ok);l.advance(l.view().second+l.manifest().personnel.travel);assert(pe(l,q.id,'arrival').ok);
 assert.equal(p(l,q.id).slot,q.slot);assert.equal(p(l,q.id).xp,125);assert.equal(v(l,truck).status,'active');assert.equal(v(l,truck).asset,m.units.find(u=>u.id===truck).asset);
});
console.log('RESULT '+n+'/'+n);
