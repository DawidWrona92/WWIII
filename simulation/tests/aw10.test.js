'use strict';
const assert=require('node:assert/strict');
const {FormationLedger}=require('../core/formation_ledger');
const {compileTransport}=require('../design/compile-aw10');
const {cards}=require('../design/unit-catalog-aw06.json');
const results=['company','reinforced','battalion'].flatMap(scale=>['conquer','extraction'].map(mode=>({scale,mode,...compileTransport(scale,mode)})));
const m=results.find(r=>r.scale==='battalion'&&r.mode==='conquer').manifest;
const fresh=()=>new FormationLedger(m);
const t=(l,id)=>l.transportView().find(u=>u.id===id);
const log=(l,id)=>l.logisticsView().units.find(u=>u.id===id);
const u=(l,id)=>l.view().units.find(u=>u.id===id);
const find=(l,type)=>l.view().units.find(u=>u.type===type&&u.status==='active').id;
const tick=(l,n)=>assert(l.advance(l.view().second+n).ok);
function ev(l,id,event,args={}){const x=t(l,id);return l.transportEvent(x.side,id,x.revision,event,{confirmed:true,unitId:id,revision:x.revision,event,...args});}
function le(l,id,type,args){const x=log(l,id);return l.logisticsEvent(x.side,id,x.revision,type,args);}
function reject(l,f,reason){const before=l.snapshot(),r=f();assert(!r.ok);if(reason)assert.equal(r.reason,reason);assert.deepEqual(l.snapshot(),before);}
function place(l,id,site='game-a'){assert(ev(l,id,'place',{site}).ok);}
function board(l,id,p){return ev(l,id,'board',{passenger:p,passengerRevision:t(l,p).revision});}
function leave(l,id,p){return ev(l,id,'leave',{passenger:p,passengerRevision:t(l,p).revision});}
function arrive(l,type){
 const v=l.view().units.find(u=>u.type===type&&u.status==='reserve');assert(v,type);
 if(v.unlock>l.view().second)l.advance(v.unlock);
 const a=l.call(v.side,v.id,v.revision,v.side==='US'?'HOME_US':'HOME_VDV');assert(a.ok,type);
 const ack=event=>({confirmed:true,unitId:v.id,kitRevision:a.revision,event,target:a.route.target,epoch:a.route.epoch,revision:a.route.revision});
 assert(l.event(v.side,v.id,a.revision,'dispatch',undefined,ack('dispatch')).ok);tick(l,v.travel);
 assert(l.event(v.side,v.id,a.revision,'arrival',undefined,ack('arrival')).ok);return v.id;
}
function dispositions(l,id){const slots=new Set(m.personnel.slots.filter(s=>s.unit===id).map(s=>s.id));return l.personnel().filter(p=>slots.has(p.slot)&&p.status==='assigned').map(p=>({id:p.id,revision:p.revision,status:'detached'}));}
function loss(l,id,passengers){const v=u(l,id);return l.event(v.side,id,v.revision,'loss',dispositions(l,id),{passengers});}
const vec=(k,n)=>Object.fromEntries(['A','X','F','B','M'].map(x=>[x,x===k?n:0]));
function load(l,id,n){const home=u(l,id).side+':HOME',d=l.logisticsView().depots.find(d=>d.id===home),a=vec('A',n);assert(le(l,id,'begin',{direction:'load',other:home,amount:a,otherRevision:d.revision}).ok);tick(l,5);const x=log(l,id),j=x.job;assert(le(l,id,'complete',{confirmed:true,unitId:id,revision:x.revision,token:j.token,other:j.other,direction:j.direction,amount:j.amount}).ok);}
let n=0;function test(label,fn){fn();n++;console.log('PASS '+label);}
test('six manifests opt in with unchanged finite allocations',()=>{for(const r of results){const l=new FormationLedger(r.manifest);assert.equal(l.transportView().length,r.manifest.units.length);assert(l.transportView().every(x=>x.phase==='unplaced'));assert.equal(r.combatReady,false);}});
test('host confirmation and placement cannot be replayed',()=>{const l=fresh(),id=find(l,'us_rifle');reject(l,()=>ev(l,id,'place',{confirmed:false,site:'game-a'}),'UNCONFIRMED');place(l,id);reject(l,()=>ev(l,id,'place',{site:'game-b'}),'INVALID_SITE');reject(l,()=>l.transportEvent('US',id,0,'moveStart',{}),'STALE_TRANSPORT');});
test('ground transport keeps exact squad and enforces co-location',()=>{const l=fresh(),id=find(l,'us_m35'),p=find(l,'us_rifle');place(l,id);place(l,p,'game-b');reject(l,()=>board(l,id,p),'INVALID_PASSENGER');assert(ev(l,p,'moveStart').ok);assert(ev(l,p,'moveEnd',{site:'game-a'}).ok);const people=dispositions(l,p);assert(board(l,id,p).ok);assert.equal(log(l,id).occupancy.passengers,people.length);reject(l,()=>board(l,id,p),'INVALID_PASSENGER');assert(ev(l,id,'moveStart').ok);reject(l,()=>leave(l,id,p),'INVALID_PASSENGER');assert(ev(l,id,'moveEnd',{site:'game-c'}).ok);assert(leave(l,id,p).ok);assert.equal(t(l,p).site,'game-c');assert.deepEqual(dispositions(l,p),people);});
test('shared cargo space and passenger identities are not duplicated',()=>{const l=fresh(),id=find(l,'us_m35'),p=find(l,'us_rifle');place(l,id,'US:HOME');place(l,p,'US:HOME');load(l,id,4);reject(l,()=>board(l,id,p),'CAPACITY');assert.equal(log(l,id).cargo.A,4);reject(l,()=>le(l,id,'occupancy',{}),'USE_TRANSPORT_EVENT');});
test('air mission spends finite movement credit and cannot land early or at wrong site',()=>{const l=fresh(),id=arrive(l,'us_uh60'),p=find(l,'us_rifle');place(l,id);place(l,p);assert(board(l,id,p).ok);const f=log(l,id).stock.F;assert(ev(l,id,'depart',{target:'game-b'}).ok);assert.equal(log(l,id).stock.F,f-1);reject(l,()=>ev(l,id,'land',{site:'game-b'}),'INVALID_ARRIVAL');reject(l,()=>leave(l,id,p),'INVALID_PASSENGER');tick(l,10);reject(l,()=>ev(l,id,'land',{site:'game-c'}),'INVALID_ARRIVAL');assert(ev(l,id,'land',{site:'game-b'}).ok);assert(leave(l,id,p).ok);assert.equal(t(l,p).site,'game-b');});
test('logistics cannot bypass place or movement, and no direct movement debit',()=>{const l=fresh(),id=find(l,'us_m35');reject(l,()=>le(l,id,'begin',{}),'NOT_STATIONARY');place(l,id);reject(l,()=>le(l,id,'begin',{other:'US:HOME'}),'NOT_COLOCATED');reject(l,()=>le(l,id,'consume',{action:'drive'}),'USE_TRANSPORT_EVENT');assert(ev(l,id,'moveStart').ok);reject(l,()=>le(l,id,'begin',{}),'NOT_STATIONARY');});
test('C2 closes atomically on departure, cannot reopen in flight',()=>{const l=fresh(),id=arrive(l,'us_uh60_c2');place(l,id);const ce=(type,args)=>l.commandEvent('US',id,l.commandView().nodes.find(n=>n.id===id).revision,type,args);assert(ce('site',{siteId:'game-a',eligible:true,stationary:true,landed:true}).ok);assert(ce('deploy').ok);tick(l,10);assert(ce('activate').ok);assert(l.commandView().nodes.find(n=>n.id===id).ready);assert(ev(l,id,'depart',{target:'game-b'}).ok);assert(!l.commandView().nodes.find(n=>n.id===id).ready);reject(l,()=>ce('site',{siteId:'game-a',eligible:true,stationary:true,landed:true}),'NOT_STATIONARY');});
test('loaded carrier loss needs explicit passenger dispositions and commits once',()=>{const l=fresh(),id=find(l,'us_m35'),p=find(l,'us_rifle');place(l,id);place(l,p);assert(board(l,id,p).ok);reject(l,()=>loss(l,id,undefined),'PASSENGER_DISPOSITIONS_REQUIRED');reject(l,()=>l.event('US',id,u(l,id).revision,'withdraw'),'PASSENGERS_ABOARD');const people=dispositions(l,p);assert(loss(l,id,[{id:p,people}]).ok);assert.equal(u(l,p).status,'lost');assert.equal(u(l,id).status,'lost');assert.equal(t(l,p).carrier,null);assert.equal(log(l,id).occupancy.passengers,0);for(const q of people)assert.equal(l.personnel().find(x=>x.id===q.id).status,'detached');});
test('passenger loss clears occupancy without resetting movement time',()=>{const l=fresh(),id=arrive(l,'us_uh60'),p=find(l,'us_rifle');place(l,id);place(l,p);assert(board(l,id,p).ok);assert(ev(l,id,'depart',{target:'game-b'}).ok);const since=t(l,id).since;tick(l,3);assert(loss(l,p).ok);assert.equal(log(l,id).occupancy.passengers,0);assert.equal(t(l,id).since,since);tick(l,7);assert(ev(l,id,'land',{site:'game-b'}).ok);});
test('personnel cannot be reassigned out of a boarded squad',()=>{const l=fresh(),id=find(l,'us_m35'),p=find(l,'us_rifle');place(l,id);place(l,p);assert(board(l,id,p).ok);const q=dispositions(l,p)[0];reject(l,()=>l.personEvent('US',q.id,q.revision,'detach'),'PERSON_IN_TRANSPORT');});
test('air support is abstract and finite, not an automatic effect',()=>{const l=fresh(),id=arrive(l,'us_ah1s');place(l,id);reject(l,()=>ev(l,id,'support',{action:'engage'}),'INVALID_SUPPORT');assert(ev(l,id,'depart',{target:'game-b'}).ok);const f=log(l,id).stock.A,st=t(l,id).since;assert(ev(l,id,'support',{action:'engage'}).ok);assert.equal(log(l,id).stock.A,f-1);assert.equal(t(l,id).since,st);for(let i=1;i<f;i++)assert(ev(l,id,'support',{action:'engage'}).ok);reject(l,()=>ev(l,id,'support',{action:'engage'}),'INSUFFICIENT_RESOURCE');});
test('legacy opt-out and match end',()=>{const l=fresh(),id=find(l,'us_m35');l.advance(m.duration);reject(l,()=>ev(l,id,'place',{site:'game-a'}),'MATCH_ENDED');const old=JSON.parse(JSON.stringify(m));delete old.transport;const legacy=new FormationLedger(old);assert.equal(legacy.transportView(),null);assert.equal(legacy.transportEvent('US',id,0,'place',{}).reason,'TRANSPORT_DISABLED');});
console.log('RESULT '+n+'/'+n);
