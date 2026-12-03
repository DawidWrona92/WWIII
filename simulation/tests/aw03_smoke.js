'use strict';
const assert=require('node:assert/strict');
const {FormationLedger,fromLegacy}=require('../core/formation_ledger');
const {withPersonnel}=require('../core/personnel');
const data=require('../examples/reference-fixture.json'),rosters=require('../examples/personnel-rosters.json');
Object.assign(data.match_config,{reserve_personnel:rosters.reserve_personnel,reserve_pilots:rosters.reserve_pilots});
for(const u of data.units)u.roster=rosters.rosters[u.id].map(([role,count])=>({role,count}));
const m=withPersonnel(fromLegacy(data,'P1','conquer'),data),fresh=()=>new FormationLedger(m);
assert.equal(m.personnel.people.length,570);assert.equal(m.personnel.slots.length,472);
for(const type of data.units){const l=fresh();l.advance(900);const u=l.view().units.find(x=>x.type===type.id&&x.status==='reserve');assert(l.call(u.side,u.id,0).ok);assert(l.event(u.side,u.id,1,'dispatch').ok);l.advance(900+u.travel);assert(l.event(u.side,u.id,1,'arrival').ok);const slots=new Set(m.personnel.slots.filter(s=>s.unit===u.id).map(s=>s.id)),members=l.personnel().filter(p=>slots.has(p.slot));assert.equal(members.length,u.billets);assert(l.event(u.side,u.id,1,'loss',members.map((p,i)=>({id:p.id,revision:p.revision,status:i?'dead':'detached'}))).ok);assert.equal(l.personnel().find(p=>p.id===members[0].id).status,'detached');assert(!l.call(u.side,u.id,1).ok);}
const l=fresh(),id='US:us_supply:001:p:01',slot='US:us_supply:001:slot:01';
function event(type,args={}){const p=l.personnel().find(p=>p.id===id);return l.personEvent('US',id,p.revision,type,args);}
assert(event('xp',{amount:125}).ok);assert(event('wound').ok);assert(event('evacuate').ok);assert(!event('heal').ok);l.advance(60);assert(event('heal').ok);assert(event('reinforce',{slot}).ok);l.advance(80);assert(event('arrival').ok);assert.equal(l.personnel().find(p=>p.id===id).xp,125);
console.log('PASS 43/43 card lifecycle probes and veteran recovery');
