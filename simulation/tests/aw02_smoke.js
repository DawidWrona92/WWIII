'use strict';
const assert=require('node:assert/strict');
const {FormationLedger,fromLegacy}=require('../core/formation_ledger');
const data=require('../examples/reference-fixture.json');
const m=fromLegacy(data,'P1','conquer');
assert.equal(m.units.length,121);
assert.equal(new Set(m.units.map(u=>u.type)).size,43);
for(const type of data.units){
 const l=new FormationLedger(m);l.advance(900);
 const u=l.view().units.find(x=>x.type===type.id&&x.status==='reserve');
 assert(u);const before=l.summary()[u.side].reserve;
 const order=l.call(u.side,u.id,0);assert(order.ok);
 assert(l.event(u.side,u.id,order.revision,'dispatch').ok);
 assert(!l.event(u.side,u.id,order.revision,'arrival').ok);
 l.advance(900+u.travel);assert(l.event(u.side,u.id,order.revision,'arrival').ok);
 assert(l.event(u.side,u.id,order.revision,'loss').ok);
 const snapshot=l.snapshot();assert(!l.call(u.side,u.id,order.revision).ok);
 assert.deepEqual(l.snapshot(),snapshot);assert.equal(l.summary()[u.side].reserve,before-1);
}
console.log('PASS 43/43 reference card lifecycle probes');
