'use strict';
const assert=require('node:assert/strict');
const a=require('../design/historical-audit.json');
const f=require('../examples/reference-fixture.json');
const p=require('../design/formations.json');
const expected=[...f.units.map(u=>u.id),...['US','VDV'].flatMap(s=>p[s].pending.map(x=>x[1]))].sort();
assert.equal(expected.length,52);
assert.deepEqual(a.rows.map(x=>x.id).sort(),expected);
assert.equal(new Set(a.rows.map(x=>x.id)).size,52);
for(const r of a.rows){assert(['retain','rename','restricted','exclude','candidate'].includes(r.decision));for(const id of r.sourceIds)assert(Object.hasOwn(a.sources,id));}
assert.deepEqual(a.rows.filter(r=>r.decision==='candidate').map(r=>r.id).sort(),['US','VDV'].flatMap(s=>p[s].pending.map(x=>x[1])).sort());
assert.deepEqual(a.rows.filter(r=>r.decision==='exclude').map(r=>r.id).sort(),[...p.excludedLegacy].sort());
assert.equal(a.policy.noNewExecutableCards,true);
assert.equal(a.policy.noStatChanges,true);
assert.equal(a.rows.find(r=>r.id==='vdv_bmd2').decision,'restricted');
assert(a.rows.find(r=>r.id==='vdv_recovery').label.startsWith('GAZ-66'));
assert(a.additionalDecisions.some(r=>r.id==='BREM-D'&&r.decision==='exclude'));
console.log('PASS AW-05 audit coverage: 52 cards, pending gates, source references');
