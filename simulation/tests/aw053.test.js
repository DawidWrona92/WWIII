'use strict';
const assert=require('node:assert/strict');
const catalog=require('../design/vehicle-catalog-1985.json'), scenario=require('../design/scenario-1985.json'), policy=require('../design/faction-policy.json'), fixture=require('../examples/reference-fixture.json');
function validate(c,s,p,f){
const fail=m=>{throw Error(m)};
const ids=new Set(),mapped=new Set(),byId=new Map(c.vehicles.map(v=>[v.id,v])),byCard=new Map(s.cards.map(x=>[x[0],x]));
if(c.schema!==1||c.policy.combatReady!==false||c.calendar.selectedDate!==null)fail("schema");
for(const v of c.vehicles){
 if(ids.has(v.id)||!v.id||!v.platform||!v.note)fail("duplicate or incomplete "+v.id);ids.add(v.id);
 const fac=p.factions.find(x=>x.id===v.faction);
 if(!fac||!fac.origins.includes(v.origin)||v.priority!==fac.priority)fail("provenance "+v.id);
 if(!["historical","attached","design","excluded"].includes(v.classification)||!["admit","hold","exclude"].includes(v.decision)||((v.classification==="excluded")!==(v.decision==="exclude")))fail("gate "+v.id);
 if(v.quantity!==null||v.combatReady!==false||!v.sourceIds.length||v.sourceIds.some(id=>!Object.hasOwn(c.sources,id)))fail("premature spec or source "+v.id);
 if(v.decision==="admit"&&!["period","formation"].includes(v.evidence))fail("unknown evidence "+v.id);
 const pool=byId.get(v.poolId);if(!pool||pool.origin!==v.origin||pool.faction!==v.faction||pool.poolId!==pool.id)fail("pool "+v.id);
 if(v.poolId!==v.id&&v.classification!=="design")fail("non-design shared pool "+v.id);
 if(v.decision==="admit"&&pool.decision!=="admit")fail("blocked pool "+v.id);
 for(const id of v.linkedCards){const row=byCard.get(id);if(!row||row[2]!==v.origin||mapped.has(id))fail("invalid or duplicate link "+id);mapped.add(id);
 if(row[4]==="hold"&&v.decision!=="hold"||row[4]==="blocked"&&v.decision!=="exclude")fail("prior gate weakened "+id);
 if(row[4]==="core"&&v.decision!=="admit")fail("core mismatch "+id);
 }
}
const required=[...f.units.filter(u=>["vehicle","air"].includes(u.kind)).map(u=>u.id),"us_c2_air","us_heavy_lift","us_medevac_air","vdv_c2_vehicle","vdv_armored_supply","vdv_recovery","vdv_uaz_medic","vdv_uaz_recon","vdv_mobile_aa","vdv_bmd1_base","at_recon","at_apc","at_tank","at_jagdpz","at_art","at_aa","it_recon"];
for(const id of required)if(!mapped.has(id))fail("uncovered "+id);
for(const id of ["su_bmd2","su_bremd","us_hmmwv","us_apache","at_m60a3"])if(byId.get(id)?.decision!=="exclude")fail("exclusion "+id);
for(const id of ["su_bmd1p","su_btrrd","su_nona","su_btrzd","us_m113","us_m151_tow","it_ar76","it_bv206"])if(byId.get(id)?.decision!=="hold")fail("hold "+id);
for(const faction of p.factions)if(!c.vehicles.some(v=>v.faction===faction.id&&v.category==="truck"&&v.decision==="admit"))fail("no basic truck "+faction.id);
if(c.adjacentAssets.some(x=>mapped.has(x.id)))fail("double count adjacent assets");
return {vehicles:ids.size,covered:mapped.size,required:required.length};
}
const mutations=[c=>c.vehicles.push(c.vehicles[0]),c=>c.vehicles[0].quantity=1,c=>c.vehicles[0].combatReady=true,c=>c.vehicles.find(v=>v.id==="su_bmd2").decision="admit",c=>c.vehicles.find(v=>v.id==="su_bmd1p").decision="admit",c=>c.vehicles[0].sourceIds=["missing"],c=>c.vehicles[0].origin="CS22",c=>c.vehicles.find(v=>v.id==="us_uh60_c2").poolId="su_mi8",c=>c.vehicles.splice(c.vehicles.findIndex(v=>v.id==="us_oh58a"),1)];
const result=validate(catalog,scenario,policy,fixture);for(const mutate of mutations){const x=JSON.parse(JSON.stringify(catalog));mutate(x);assert.throws(()=>validate(x,scenario,policy,fixture));}
console.log('PASS vehicle catalogue',result,'negative cases',mutations.length);

const {buildCatalog,vehicleDesignScope}=require('../design/compile1985');
const scope=vehicleDesignScope(catalog);assert.equal(scope.primaryIds.length,24);assert.equal(scope.deferredIds.length,11);assert.deepEqual(buildCatalog().vehicleDesignScope,scope);for(const id of scope.primaryIds)assert(['USA','USSR'].includes(catalog.vehicles.find(v=>v.id===id).faction));for(const id of scope.deferredIds)assert(['CSLA','ALPINE'].includes(catalog.vehicles.find(v=>v.id===id).faction));console.log('PASS AW-06 vehicle design scope');
