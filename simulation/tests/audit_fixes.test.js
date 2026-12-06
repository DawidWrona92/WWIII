'use strict';
const assert=require('node:assert/strict');
const {FormationLedger}=require('../core/formation_ledger');
const {VersionedStore}=require('../core/versioned_store');
const {compileMedical}=require('../design/compile-aw12');

const manifest=compileMedical('company','conquer').manifest;
const fresh=()=>new FormationLedger(manifest);
const find=(l,type)=>l.view().units.find(u=>u.type===type&&u.status==='active').id;
const t=(l,id)=>l.transportView().find(u=>u.id===id);
const log=(l,id)=>l.logisticsView().units.find(u=>u.id===id);
const members=(l,id)=>l.personnel().filter(p=>p.status==='assigned'&&l.manifest().personnel.slots.some(s=>s.id===p.slot&&s.unit===id));
const tr=(l,id,event,args={})=>{const x=t(l,id);return l.transportEvent(x.side,id,x.revision,event,{confirmed:true,unitId:id,revision:x.revision,event,...args});};

let n=0;
function test(label,fn){fn();n++;console.log('PASS '+label);}

test('aboard passengers can suffer individual wound/death and reconcile carrier occupancy atomically',()=>{
 const l=fresh(),carrier=find(l,'us_m35'),squad=find(l,'us_rifle');
 assert(tr(l,carrier,'place',{site:'game-a'}).ok);
 assert(tr(l,squad,'place',{site:'game-a'}).ok);
 assert(tr(l,carrier,'board',{passenger:squad,passengerRevision:t(l,squad).revision}).ok);
 const initial=members(l,squad);
 assert.equal(log(l,carrier).occupancy.passengers,initial.length);
 // Detach remains blocked while aboard
 assert.equal(l.personEvent('US',initial[0].id,initial[0].revision,'detach').reason,'PERSON_IN_TRANSPORT');
 // Individual wound decrements carrier occupancy and creates unlocated wounded patient
 assert(l.personEvent('US',initial[0].id,initial[0].revision,'wound').ok);
 assert.equal(log(l,carrier).occupancy.passengers,initial.length-1);
 const patient=l.medicalView().patients.find(p=>p.id===initial[0].id);
 assert(patient&&patient.site===null&&patient.carrier===null&&!patient.stabilized);
 // Individual death decrements carrier occupancy again
 assert(l.personEvent('US',initial[1].id,initial[1].revision,'death').ok);
 assert.equal(log(l,carrier).occupancy.passengers,initial.length-2);
 assert.equal(l.personnel().find(p=>p.id===initial[1].id).status,'dead');
});

test('wounding every remaining member of an aboard squad cleanly clears carrier occupancy',()=>{
 const l=fresh(),carrier=find(l,'us_m35'),squad=find(l,'us_rifle');
 assert(tr(l,carrier,'place',{site:'game-a'}).ok);
 assert(tr(l,squad,'place',{site:'game-a'}).ok);
 assert(tr(l,carrier,'board',{passenger:squad,passengerRevision:t(l,squad).revision}).ok);
 for(const p of members(l,squad))assert(l.personEvent('US',p.id,p.revision,'wound').ok);
 assert.equal(log(l,carrier).occupancy.passengers,0);
 assert.equal(t(l,squad).phase,'unplaced');
 assert.equal(t(l,squad).carrier,null);
});

test('extended batch() supports all domain commands and commutes across opposite sides',()=>{
 const a=fresh(),b=fresh();
 const usTruck=find(a,'us_m35'),vdvTruck=find(a,'su_gaz');
 const usCmd=find(a,'us_cmd'),vdvCmd=find(a,'vdv_cmd');
 const usRes=a.view().units.find(u=>u.side==='US'&&u.status==='reserve'&&u.unlock===0);
 const vdvRes=a.view().units.find(u=>u.side==='VDV'&&u.status==='reserve'&&u.unlock===0);
 const cmds=[
  {side:'US',seq:1,type:'transportEvent',id:usTruck,revision:0,event:'place',args:{confirmed:true,unitId:usTruck,revision:0,event:'place',site:'game-us'}},
  {side:'US',seq:2,type:'equipmentEvent',id:usTruck,revision:0,event:'fault',args:{confirmed:true,unitId:usTruck,revision:0,event:'fault',channel:'mobility'}},
  {side:'US',seq:3,type:'transportEvent',id:usCmd,revision:0,event:'place',args:{confirmed:true,unitId:usCmd,revision:0,event:'place',site:'cmd-us'}},
  {side:'US',seq:4,type:'commandEvent',id:usCmd,revision:0,event:'site',args:{siteId:'cmd-us',eligible:true,stationary:true,landed:true}},
  {side:'US',seq:5,type:'call',id:usRes.id,revision:0,destination:'HOME_US'},
  {side:'VDV',seq:1,type:'transportEvent',id:vdvTruck,revision:0,event:'place',args:{confirmed:true,unitId:vdvTruck,revision:0,event:'place',site:'game-vdv'}},
  {side:'VDV',seq:2,type:'equipmentEvent',id:vdvTruck,revision:0,event:'fault',args:{confirmed:true,unitId:vdvTruck,revision:0,event:'fault',channel:'mobility'}},
  {side:'VDV',seq:3,type:'transportEvent',id:vdvCmd,revision:0,event:'place',args:{confirmed:true,unitId:vdvCmd,revision:0,event:'place',site:'cmd-vdv'}},
  {side:'VDV',seq:4,type:'commandEvent',id:vdvCmd,revision:0,event:'site',args:{siteId:'cmd-vdv',eligible:true,stationary:true,landed:true}},
  {side:'VDV',seq:5,type:'call',id:vdvRes.id,revision:0,destination:'HOME_VDV'}
 ];
 const r1=a.batch(cmds,{reverseSides:false});
 const r2=b.batch(cmds,{reverseSides:true});
 assert.deepEqual(r1,r2);
 assert(r1.every(x=>x.ok));
 assert.deepEqual(a.snapshot(),b.snapshot());
});

test('VersionedStore cached snapshot stays immutable, sorted on key addition and invalidated on commit',()=>{
 const store=new VersionedStore({b:{v:1},a:{v:2}});
 const s1=store.snapshot(),s2=store.snapshot();
 assert.strictEqual(s1,s2);
 assert.deepEqual(Object.keys(s1.records),['a','b']);
 assert(Object.isFrozen(s1)&&Object.isFrozen(s1.records)&&Object.isFrozen(s1.records.a));
 // Rejected transaction keeps snapshot unchanged
 const bad=store.prepare({id:'bad',reads:['a'],writes:['a'],apply:()=>false},s1);
 assert.equal(store.transact(bad).reason,'REJECTED');
 assert.strictEqual(store.snapshot(),s1);
 // Adding a new key invalidates cache and preserves sorted key order
 const add=store.prepare({id:'add',reads:['a'],writes:['aa'],apply:tx=>tx.write('aa',{v:3})},s1);
 assert(store.transact(add).ok);
 const s3=store.snapshot();
 assert.notStrictEqual(s3,s1);
 assert.deepEqual(Object.keys(s3.records),['a','aa','b']);
 assert.deepEqual(Object.keys(s3.versions),['a','aa','b']);
});

test('person_identity_v2 expanded pools reduce battalion name collisions',()=>{
 const big=compileMedical('battalion','conquer').manifest;
 const vdvNames=big.personnel.people.filter(p=>p.side==='VDV').map(p=>p.firstName+' '+p.lastName);
 const uniqueRatio=new Set(vdvNames).size/vdvNames.length;
 assert(uniqueRatio>0.75,'Expected >75% unique names in battalion VDV roster, got '+(uniqueRatio*100).toFixed(1)+'%');
});

console.log('RESULT '+n+'/'+n);
