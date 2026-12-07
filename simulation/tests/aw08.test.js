'use strict';
const assert=require('node:assert/strict');
const {compileEconomy}=require('../design/compile-aw08');
const {FormationLedger}=require('../core/formation_ledger');
const {compile1985}=require('../design/compile1985');
const policy=require('../design/economy-aw08.json');
const {cards}=require('../design/unit-catalog-aw06.json');
const {vehicles}=require('../design/vehicle-catalog-1985.json');
const scales=['company','reinforced','battalion'],modes=['conquer','extraction'],sides=['US','VDV'];
const results=scales.flatMap(s=>modes.map(mode=>({scale:s,mode,...compileEconomy(s,mode)})));
let n=0;function test(label,fn){fn();n++;console.log('PASS '+label);}
test('all six manifests instantiate with C2',()=>{for(const r of results){const l=new FormationLedger(r.manifest);assert(l.commandView().nodes.length>=2);assert.equal(r.combatReady,false);}});
test('full AW06 catalogue represented at largest scale',()=>{const r=results.find(r=>r.scale==='battalion');assert.deepEqual([...new Set(r.manifest.units.map(u=>u.type))].sort(),cards.map(c=>c.id).sort());});
test('pool conservation and unique physical assets',()=>{for(const {manifest:m} of results){const assets=m.units.filter(u=>u.asset).map(u=>u.asset);assert.equal(assets.length,new Set(assets).size);for(const [pool,n] of Object.entries(m.economy.poolCaps))assert.equal(m.units.filter(u=>u.vehiclePool===pool).length,n);for(const u of m.units.filter(u=>u.vehiclePool)){const v=vehicles.find(v=>v.id===u.type);assert(v.decision==='admit'&&v.poolId===u.vehiclePool);}}});
test('no unapproved change in initial units or reserve personnel count',()=>{for(const r of results){const old=compile1985(r.scale,r.mode).manifest,m=r.manifest;for(const side of sides){const expected=old.units.filter(u=>u.initial==='active'&&u.side===side).map(u=>u.id);for(const sw of policy.startingActiveSwaps||[]){if(sw.side!==side)continue;const i=expected.findIndex(id=>id.includes(':'+sw.fromActive+':'));const repl=old.units.find(u=>u.side===side&&u.type===sw.toActive&&u.initial==='reserve');if(i>=0&&repl)expected[i]=repl.id;}assert.deepEqual(m.units.filter(u=>u.initial==='active'&&u.side===side).map(u=>u.id).sort(),expected.sort());assert.equal(m.personnel.people.filter(p=>p.side===side&&p.initialSlot===null).length,old.personnel.people.filter(p=>p.side===side&&p.initialSlot===null).length);}}});
test('no duplicate people or invalid staffing',()=>{for(const {manifest:m} of results){const ids=m.personnel.people.map(p=>p.id);assert.equal(ids.length,new Set(ids).size);assert.equal(m.personnel.slots.length,m.units.reduce((n,u)=>n+u.billets,0));assert(m.personnel.people.every(p=>p.firstName&&p.lastName&&p.rank));}});
test('mode changes timing but not allocation or identities',()=>{for(const s of scales){const a=results.find(r=>r.scale===s&&r.mode==='conquer').manifest,b=results.find(r=>r.scale===s&&r.mode==='extraction').manifest;assert.deepEqual(a.units,b.units);assert.deepEqual(a.personnel,b.personnel);assert(a.duration>b.duration);}});
test('scales retain physical kit identity and assigned configuration',()=>{for(let i=1;i<scales.length;i++){const a=results.find(r=>r.scale===scales[i-1]).manifest,b=results.find(r=>r.scale===scales[i]).manifest;for(const u of a.units)assert.deepEqual(b.units.find(v=>v.id===u.id),u);}});
test('economic capacity rises with scale, not simulated victory',()=>{for(const side of sides)for(const mode of modes){const a=results.filter(r=>r.mode===mode).map(r=>r.report[side]);assert(a[0].budget<a[1].budget&&a[1].budget<a[2].budget);assert(a[0].illustrativeOrders<a[1].illustrativeOrders&&a[1].illustrativeOrders<a[2].illustrativeOrders);for(const x of a)assert(x.illustrativeOrders<=x.cheapestUpperBound&&x.cheapestUpperBound<=x.reserve);}});
test('finite orders never manufacture an extra kit',()=>{const m=results[0].manifest,l=new FormationLedger(m),u=m.units.find(u=>u.initial==='reserve'&&u.side==='US'&&u.unlock===0);assert(l.call('US',u.id,0,'HOME_US').ok);const before=l.snapshot();assert(!l.call('US',u.id,1,'HOME_US').ok);assert.deepEqual(l.snapshot(),before);});
test('invalid economy and shared pool conversion rejected',()=>{for(const mutate of [p=>p.scales.company.income=-1,p=>p.configurationByOrdinal.us_m35['1']='us_m35_c2',p=>p.configurationByOrdinal.us_m35['2']='su_gaz_service',p=>p.additional.push({...p.additional[0]})]){const p=JSON.parse(JSON.stringify(policy));mutate(p);assert.throws(()=>compileEconomy('company','conquer',1985,p));}});
test('all 50 cards complete domain delivery and irreversible loss',()=>{
 const source=results.find(r=>r.scale==='battalion'&&r.mode==='conquer').manifest;
 for(const c of cards){
  const m=JSON.parse(JSON.stringify(source)),u=m.units.find(u=>u.type===c.id&&u.initial==='reserve');assert(u,c.id);
  const l=new FormationLedger(m);l.advance(u.unlock);const home=u.side==='US'?'HOME_US':'HOME_VDV',a=l.call(u.side,u.id,0,home);assert(a.ok,c.id);
  const ack=event=>({confirmed:true,unitId:u.id,kitRevision:a.revision,event,target:a.route.target,epoch:a.route.epoch,revision:a.route.revision});
  assert(l.event(u.side,u.id,a.revision,'dispatch',undefined,ack('dispatch')).ok);
  l.advance(u.unlock+u.travel);assert(l.event(u.side,u.id,a.revision,'arrival',undefined,ack('arrival')).ok);
  const slots=new Set(m.personnel.slots.filter(s=>s.unit===u.id).map(s=>s.id)),people=l.personnel().filter(p=>slots.has(p.slot)&&p.status==='assigned');
  assert.equal(people.length,u.billets);
  assert(l.event(u.side,u.id,a.revision,'loss',people.map(p=>({id:p.id,revision:p.revision,status:'detached'}))).ok);
  const before=l.snapshot();assert(!l.call(u.side,u.id,a.revision,home).ok);assert.deepEqual(l.snapshot(),before);
 }
});
test('RP conservation, capped income and cancellation in all scales and modes',()=>{
 for(const {manifest:m} of results){
  const l=new FormationLedger(m);
  const check=()=>{for(const side of sides){const a=l.view().accounts[side];assert.equal(m.accounts[side]+a.income+a.refund-a.spent-a.overflow,a.rp);assert(a.rp<=m.rpCap&&a.rp>=0);}};
  l.advance(Math.floor(m.duration/2));check();for(const side of sides){
   const u=m.units.find(u=>u.side===side&&u.initial==='reserve'&&u.unlock<=l.view().second&&u.cost<=l.view().accounts[side].rp);
   const a=l.call(side,u.id,0,side==='US'?'HOME_US':'HOME_VDV');assert(a.ok);check();assert(l.cancel(side,u.id,a.revision).ok);check();
  }
  l.advance(m.duration);check();for(const side of sides){assert(l.view().accounts[side].overflow>0);const u=m.units.find(u=>u.side===side&&u.initial==='reserve');assert.equal(l.call(side,u.id,l.view().units.find(k=>k.id===u.id).revision,side==='US'?'HOME_US':'HOME_VDV').reason,'MATCH_ENDED');}
 }
});
test('old pool sizes are not increased by variants and prices follow explicit rule',()=>{
 const {manifest:m}=results.find(r=>r.scale==='battalion'&&r.mode==='conquer'),old=compile1985('battalion','conquer').manifest;
 const byLegacy=new Map(cards.flatMap(c=>c.legacyCardIds.map(id=>[id,c])));
 for(const original of old.units){const c=byLegacy.get(original.type),u=m.units.find(u=>u.id===original.id),next=cards.find(c=>c.id===u.type);
  assert.equal(u.vehiclePool,c.vehiclePool);assert.equal(u.cost,original.cost+(c.id===next.id?0:18*Math.max(0,next.headcount-c.headcount)));
  assert.equal(u.unlock,original.unlock);assert.equal(u.asset,original.asset);
 }
 for(const [pool,cap] of Object.entries(m.economy.poolCaps)){
  const inherited=old.units.filter(u=>byLegacy.get(u.type).vehiclePool===pool).length;
  const additional=policy.additional.filter(a=>cards.find(c=>c.id===a.id).vehiclePool===pool).reduce((n,a)=>n+a.counts.reduce((x,y)=>x+y,0),0);
  assert.equal(cap,inherited+additional);
 }
});
console.log('RESULT '+n+'/'+n);
console.log(JSON.stringify(results.map(r=>({scale:r.scale,mode:r.mode,...r.report}))));
