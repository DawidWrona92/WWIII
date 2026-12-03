'use strict';
const assert=require('node:assert/strict');
const {FormationLedger,fromLegacy}=require('../core/formation_ledger');
const {withPersonnel}=require('../core/personnel');
const {RANKS}=require('../core/person_identity');
const data=require('../examples/reference-fixture.json'),rosters=require('../examples/personnel-rosters.json');
Object.assign(data.match_config,{reserve_personnel:rosters.reserve_personnel,reserve_pilots:rosters.reserve_pilots});
for(const u of data.units)u.roster=rosters.rosters[u.id].map(([role,count])=>({role,count}));
const m=withPersonnel(fromLegacy(data,'P1','conquer'),data),l=new FormationLedger(m);
assert.equal(l.personnel().length,570);
for(const p of l.personnel()){assert(p.firstName&&p.lastName&&Object.hasOwn(RANKS[p.side],p.rank));assert.equal(p.rankLabel,RANKS[p.side][p.rank]);}
const id='US:us_supply:001:p:01',slot='US:us_supply:001:slot:01',p=()=>l.personnel().find(x=>x.id===id),identity=()=>[p().firstName,p().lastName,p().rank],before=identity();
function event(type,args={}){assert(l.personEvent('US',id,p().revision,type,args).ok,type);assert.deepEqual(identity(),before);}
event('xp',{amount:125});event('wound');event('evacuate');l.advance(60);event('heal');event('reinforce',{slot});l.advance(80);event('arrival');assert.equal(p().xp,125);event('death');assert.equal(p().status,'dead');
const old=JSON.parse(JSON.stringify(m));delete old.personnel.identitySeed;delete old.personnel.identityVersion;for(const x of old.personnel.people)for(const k of ['firstName','lastName','rank'])delete x[k];assert.deepEqual(new FormationLedger(old).manifest(),m);
console.log('PASS 570 identities, persistence across full veteran lifecycle, legacy migration');
