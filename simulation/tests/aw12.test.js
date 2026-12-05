'use strict';
const assert=require('node:assert/strict');
const {FormationLedger}=require('../core/formation_ledger');
const {compileMedical}=require('../design/compile-aw12');
const results=['company','reinforced','battalion'].flatMap(scale=>['conquer','extraction'].map(mode=>compileMedical(scale,mode)));
const m=results[4].manifest,fresh=(manifest=m)=>new FormationLedger(manifest);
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
test('six manifests preserve allocation, beds and empty patient roster',()=>{for(const r of results){const l=fresh(r.manifest);assert.equal(r.combatReady,false);assert.equal(l.medicalView().patients.length,0);assert(l.medicalView().beds.every(b=>b.used===0&&b.total===r.manifest.medical.beds));assert.equal(l.personnel().length,r.manifest.personnel.people.length);}});
test('full cycle preserves identity and XP, costs two finite M credits',()=>{
 const l=fresh(),{rifle,aid,truck}=setup(l);const q=members(l,rifle)[0];assert(pe(l,q.id,'xp',{amount:125}).ok);const old=p(l,q.id),a=log(l,aid).stock.M,b=home(l,'US').stock.M;
 assert(pe(l,q.id,'wound').ok);assert.equal(med(l,q.id).site,'game-a');reject(l,()=>pe(l,q.id,'evacuate'),'USE_MEDICAL_EVENT');
 assert(actor(l,q.id,'stabilize',aid).ok);assert.equal(log(l,aid).stock.M,a-1);assert(actor(l,q.id,'board',truck).ok);assert.equal(log(l,truck).occupancy.wounded,1);
 assert(tr(l,truck,'moveStart').ok);reject(l,()=>actor(l,q.id,'leave',truck),'MEDICAL_ACTOR_UNAVAILABLE');assert(tr(l,truck,'moveEnd',{site:'US:HOME'}).ok);
 assert(actor(l,q.id,'leave',truck).ok);assert.equal(log(l,truck).occupancy.wounded,0);assert(admit(l,q.id).ok);assert.equal(home(l,'US').stock.M,b-1);
 reject(l,()=>pe(l,q.id,'heal'),'USE_MEDICAL_EVENT');reject(l,()=>ev(l,q.id,'release'),'IN_TREATMENT');l.advance(l.view().second+l.manifest().personnel.treatmentSeconds);
 assert(ev(l,q.id,'release').ok);assert.equal(p(l,q.id).status,'available');assert.equal(p(l,q.id).xp,125);
 for(const k of ['id','firstName','lastName','rank','qualifications'])assert.deepEqual(p(l,q.id)[k],old[k]);
 assert(pe(l,q.id,'reinforce',{slot:old.slot}).ok);l.advance(l.view().second+l.manifest().personnel.travel);assert(pe(l,q.id,'arrival').ok);assert.equal(p(l,q.id).xp,125);
});
test('capacity, duplicate boarding and ownership checks',()=>{const l=fresh(),{rifle,aid,truck}=setup(l);const ids=[];for(let i=0;i<3;i++){const id=wound(l,rifle);ids.push(id);assert(actor(l,id,'stabilize',aid).ok);}assert(actor(l,ids[0],'board',truck).ok);reject(l,()=>actor(l,ids[0],'board',truck),'NOT_COLOCATED');assert(actor(l,ids[1],'board',truck).ok);reject(l,()=>actor(l,ids[2],'board',truck),'CAPACITY');assert.equal(log(l,truck).occupancy.wounded,2);const x=med(l,ids[2]);reject(l,()=>l.medicalEvent('VDV',x.id,x.revision,'locate',{}),'UNKNOWN_OR_FOREIGN_PATIENT');});
test('ordinary passenger and medical space share existing cargo limit',()=>{const l=fresh(),{rifle,aid,truck}=setup(l,'US','US:HOME');const id=wound(l,rifle);assert(actor(l,id,'stabilize',aid).ok);const a={A:11,X:0,F:0,B:0,M:0};assert(l.logisticsEvent('US',truck,log(l,truck).revision,'begin',{direction:'load',other:'US:HOME',amount:a,otherRevision:home(l,'US').revision}).ok);l.advance(l.view().second+5);const x=log(l,truck),j=x.job;assert(l.logisticsEvent('US',truck,x.revision,'complete',{confirmed:true,unitId:truck,revision:x.revision,token:j.token,other:j.other,direction:j.direction,amount:j.amount}).ok);reject(l,()=>actor(l,id,'board',truck),'CAPACITY');});
test('finite beds and stale admission revision',()=>{const copy=JSON.parse(JSON.stringify(m));copy.medical.beds=1;const l=fresh(copy),{rifle,aid}=setup(l,'VDV','VDV:HOME');const a=wound(l,rifle),b=wound(l,rifle);assert(actor(l,a,'stabilize',aid).ok);assert(actor(l,b,'stabilize',aid).ok);const rev=home(l,'VDV').revision;assert(admit(l,a).ok);reject(l,()=>admit(l,b),'NO_BED');l.advance(l.view().second+60);assert(ev(l,a,'release').ok);reject(l,()=>ev(l,b,'admit',{depotRevision:rev}),'STALE_ENDPOINT');assert(admit(l,b).ok);});
test('carrier loss requires explicit dispositions and preserves surviving ID',()=>{const l=fresh(),{rifle,aid,truck}=setup(l);const id=wound(l,rifle);assert(actor(l,id,'stabilize',aid).ok);assert(actor(l,id,'board',truck).ok);reject(l,()=>loss(l,truck,undefined),'PATIENT_DISPOSITIONS_REQUIRED');reject(l,()=>l.event('US',truck,v(l,truck).revision,'withdraw'),'PATIENTS_ABOARD');assert(loss(l,truck,[{id,revision:p(l,id).revision,status:'wounded'}]).ok);assert.equal(p(l,id).status,'wounded');assert.equal(med(l,id).carrier,null);assert.equal(med(l,id).site,null);assert.equal(log(l,truck).occupancy.wounded,0);assert(ev(l,id,'locate',{site:'game-c'}).ok);reject(l,()=>ev(l,id,'locate',{site:'US:HOME'}),'INVALID_PATIENT_SITE');});
test('death aboard frees space and cannot be reversed',()=>{const l=fresh(),{rifle,aid,truck}=setup(l);const id=wound(l,rifle);assert(actor(l,id,'stabilize',aid).ok);assert(actor(l,id,'board',truck).ok);assert(pe(l,id,'death').ok);assert.equal(log(l,truck).occupancy.wounded,0);assert.equal(p(l,id).status,'dead');reject(l,()=>pe(l,id,'evacuate'),'USE_MEDICAL_EVENT');});
test('unplaced casualty, stale confirmation and direct resource action blocked',()=>{const l=fresh(),rifle=find(l,'us_rifle'),id=wound(l,rifle);assert.equal(med(l,id).site,null);assert(ev(l,id,'locate',{site:'game-a'}).ok);const x=med(l,id);reject(l,()=>l.medicalEvent('US',id,x.revision-1,'locate',{}),'STALE_MEDICAL');reject(l,()=>ev(l,id,'locate',{confirmed:false,site:'game-b'}),'UNCONFIRMED');const aid=l.view().units.find(u=>u.type==='us_medic'&&u.status==='active')?.id||arrive(l,'us_medic');place(l,aid);reject(l,()=>l.logisticsEvent('US',aid,log(l,aid).revision,'consume',{action:'stabilize'}),'USE_MEDICAL_EVENT');});
test('air ambulance preserves patient through abstract flight',()=>{const l=fresh(),{rifle,aid}=setup(l),air=arrive(l,'us_uh60_med');place(l,air);const id=wound(l,rifle);assert(actor(l,id,'stabilize',aid).ok);assert(actor(l,id,'board',air).ok);assert(tr(l,air,'depart',{target:'US:HOME'}).ok);assert.equal(med(l,id).carrier,air);l.advance(l.view().second+10);assert(tr(l,air,'land',{site:'US:HOME'}).ok);assert(actor(l,id,'leave',air).ok);assert(admit(l,id).ok);});
test('legacy opt-out and match end',()=>{const l=fresh();l.advance(m.duration);reject(l,()=>l.medicalEvent('US','unknown',0,'locate',{}),'MATCH_ENDED');const old=JSON.parse(JSON.stringify(m));delete old.medical;const legacy=fresh(old);assert.equal(legacy.medicalView(),null);assert.equal(legacy.medicalEvent('US','unknown',0,'locate',{}).reason,'MEDICAL_DISABLED');});
test('finite medical credits cannot be spent twice or conjured',()=>{
 const l=fresh(),{rifle,aid}=setup(l,'US','US:HOME'),initial=log(l,aid).stock.M;assert.equal(initial,4);
 for(let i=0;i<initial;i++){const id=wound(l,rifle);assert(actor(l,id,'stabilize',aid).ok);reject(l,()=>actor(l,id,'stabilize',aid),'ALREADY_STABILIZED');}
 const id=wound(l,rifle);assert.equal(log(l,aid).stock.M,0);reject(l,()=>actor(l,id,'stabilize',aid),'INSUFFICIENT_RESOURCE');assert(!med(l,id).stabilized);
});
test('patient boarding retains existing healthy squad occupancy',()=>{
 const l=fresh(),{rifle,aid,truck}=setup(l);const id=wound(l,rifle);
 assert(actor(l,id,'stabilize',aid).ok);assert(tr(l,truck,'board',{passenger:rifle,passengerRevision:t(l,rifle).revision}).ok);
 assert.equal(log(l,truck).occupancy.passengers,8);assert(actor(l,id,'board',truck).ok);assert.equal(log(l,truck).occupancy.wounded,1);
 assert(tr(l,truck,'leave',{passenger:rifle,passengerRevision:t(l,rifle).revision}).ok);
 assert.equal(log(l,truck).occupancy.passengers,0);assert.equal(log(l,truck).occupancy.wounded,1);
});
console.log('RESULT '+n+'/'+n);
