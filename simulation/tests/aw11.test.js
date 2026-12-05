'use strict';
const assert=require('node:assert/strict');
const {FormationLedger}=require('../core/formation_ledger');
const {compileEquipment}=require('../design/compile-aw11');
const {vehicles}=require('../design/vehicle-catalog-1985.json');
const results=['company','reinforced','battalion'].flatMap(scale=>['conquer','extraction'].map(mode=>compileEquipment(scale,mode)));
const m=results[4].manifest,fresh=()=>new FormationLedger(m);
const v=(l,id)=>l.view().units.find(u=>u.id===id);
const e=(l,id)=>l.equipmentView().find(u=>u.id===id);
const t=(l,id)=>l.transportView().find(u=>u.id===id);
const log=(l,id)=>l.logisticsView().units.find(u=>u.id===id);
const find=(l,type)=>l.view().units.find(u=>u.type===type&&u.status==='active').id;
const act=(l,id,event,args)=>{const x=t(l,id);return l.transportEvent(x.side,id,x.revision,event,{confirmed:true,unitId:id,revision:x.revision,event,...args});};
const place=(l,id,site='game-a')=>assert(act(l,id,'place',{site}).ok);
const ev=(l,id,event,channel,args={})=>{const x=e(l,id);return l.equipmentEvent(x.side,id,x.condition.revision,event,{confirmed:true,unitId:id,revision:x.condition.revision,event,channel,...args});};
const ready=(l,id,action)=>e(l,id).actions.find(a=>a.id===action).ready;
const repair=(l,id,channel,actor)=>ev(l,id,'repair',channel,{actor,actorRevision:log(l,actor).revision});
function reject(l,f,reason){const before=l.snapshot(),r=f();assert(!r.ok);if(reason)assert.equal(r.reason,reason);assert.deepEqual(l.snapshot(),before);}
function arrive(l,type){
 const u=l.view().units.find(u=>u.type===type&&u.status==='reserve');assert(u,type);
 if(u.unlock>l.view().second)l.advance(u.unlock);
 const a=l.call(u.side,u.id,u.revision,u.side==='US'?'HOME_US':'HOME_VDV');assert(a.ok);
 const ack=event=>({confirmed:true,unitId:u.id,kitRevision:a.revision,event,target:a.route.target,epoch:a.route.epoch,revision:a.route.revision});
 assert(l.event(u.side,u.id,a.revision,'dispatch',undefined,ack('dispatch')).ok);l.advance(l.view().second+u.travel);assert(l.event(u.side,u.id,a.revision,'arrival',undefined,ack('arrival')).ok);return u.id;
}
let n=0;function test(label,fn){fn();n++;console.log('PASS '+label);}
test('all six manifests, approved vehicle cards and finite assets',()=>{for(const r of results){const l=new FormationLedger(r.manifest);assert.equal(r.combatReady,false);assert.equal(l.equipmentView().filter(x=>x.condition).length,r.manifest.units.filter(u=>u.asset!==null).length);for(const u of r.manifest.units.filter(u=>['vehicle','air'].includes(u.kind)))assert(vehicles.some(x=>x.id===u.type&&x.decision==='admit'&&x.poolId===u.vehiclePool));}});
test('fault does not destroy kit or modify crew, resources or RP',()=>{const l=fresh(),id=find(l,'us_m35');place(l,id);const before=l.view(),p=l.personnel(),stock=log(l,id);assert(ev(l,id,'fault','mobility').ok);assert.deepEqual(l.view(),before);assert.deepEqual(l.personnel(),p);assert.deepEqual(log(l,id),stock);assert(!ready(l,id,'drive'));assert(ready(l,id,'load'));reject(l,()=>act(l,id,'moveStart',{}),'EQUIPMENT_UNAVAILABLE');});
test('repair requires existing materials, correct site and revisions',()=>{const l=fresh(),id=find(l,'us_m35'),eng=find(l,'us_engineer');place(l,id);place(l,eng,'game-b');assert(ev(l,id,'fault','mobility').ok);reject(l,()=>repair(l,id,'mobility',eng),'SERVICE_UNAVAILABLE');assert(act(l,eng,'moveStart',{}).ok);assert(act(l,eng,'moveEnd',{site:'game-a'}).ok);const b=log(l,eng).stock.B;assert(repair(l,id,'mobility',eng).ok);assert.equal(log(l,eng).stock.B,b-1);assert(ready(l,id,'drive'));reject(l,()=>repair(l,id,'mobility',eng),'ALREADY_AVAILABLE');assert(act(l,id,'moveStart',{}).ok);});
test('operation fault blocks transfer via old logistics interface',()=>{const l=fresh(),id=find(l,'us_m35');place(l,id,'US:HOME');const d=l.logisticsView().depots.find(d=>d.id==='US:HOME'),amount={A:1,X:0,F:0,B:0,M:0};assert(ev(l,id,'fault','operation').ok);assert(ready(l,id,'drive'));assert(!ready(l,id,'load'));reject(l,()=>l.logisticsEvent('US',id,log(l,id).revision,'begin',{direction:'load',other:d.id,amount,otherRevision:d.revision}),'EQUIPMENT_UNAVAILABLE');});
test('communication fault closes C2 and repair does not reactivate it',()=>{const l=fresh(),id=arrive(l,'us_m35_c2'),eng=find(l,'us_engineer');place(l,id);place(l,eng);const ce=(type,args)=>l.commandEvent('US',id,l.commandView().nodes.find(n=>n.id===id).revision,type,args);assert(ce('site',{siteId:'game-a',eligible:true,stationary:true,landed:true}).ok);assert(ce('deploy').ok);l.advance(l.view().second+10);assert(ce('activate').ok);assert(ev(l,id,'fault','communication').ok);assert(!l.commandView().nodes.find(n=>n.id===id).ready);assert(repair(l,id,'communication',eng).ok);assert(!l.commandView().nodes.find(n=>n.id===id).ready);});
test('existing abstract air-defense cards report readiness only',()=>{const l=fresh();for(const type of ['us_aa','vdv_aa','vdv_zu']){const id=arrive(l,type);assert(!ready(l,id,'air_defense'));place(l,id);assert(ready(l,id,'air_defense'));assert(ev(l,id,'fault','operation').ok);assert(!ready(l,id,'air_defense'));assert.equal(e(l,id).actions.find(a=>a.id==='air_defense').reason,'EQUIPMENT_UNAVAILABLE');}});
test('flight completion remains possible after a generic mobility fault',()=>{const l=fresh(),id=arrive(l,'us_uh60');place(l,id);assert(act(l,id,'depart',{target:'game-b'}).ok);assert(ev(l,id,'fault','mobility').ok);l.advance(l.view().second+10);assert(act(l,id,'land',{site:'game-b'}).ok);reject(l,()=>act(l,id,'depart',{target:'game-c'}),'EQUIPMENT_UNAVAILABLE');});
test('confirmation, revision, owner and terminal guards',()=>{const l=fresh(),id=find(l,'su_gaz');place(l,id);reject(l,()=>ev(l,id,'fault','mobility',{confirmed:false}),'UNCONFIRMED');reject(l,()=>l.equipmentEvent('US',id,0,'fault',{}),'UNKNOWN_OR_FOREIGN_EQUIPMENT');assert(ev(l,id,'fault','mobility').ok);reject(l,()=>l.equipmentEvent('VDV',id,0,'fault',{}),'STALE_EQUIPMENT');reject(l,()=>ev(l,id,'fault','mobility'),'ALREADY_UNAVAILABLE');assert(l.event('VDV',id,v(l,id).revision,'withdraw').ok);reject(l,()=>ev(l,id,'repair','mobility'),'NOT_ACTIVE');});
test('legacy opt-out and end-of-match guard',()=>{const l=fresh(),id=find(l,'us_m35');l.advance(m.duration);reject(l,()=>ev(l,id,'fault','mobility'),'MATCH_ENDED');const old=JSON.parse(JSON.stringify(m));delete old.equipment;const legacy=new FormationLedger(old);assert.equal(legacy.equipmentView(),null);assert.equal(legacy.equipmentEvent('US',id,0,'fault',{}).reason,'EQUIPMENT_DISABLED');});
console.log('RESULT '+n+'/'+n);
