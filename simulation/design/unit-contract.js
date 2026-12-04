'use strict';
// Pure game design checks: no mutations, no physics and no authoritative execution.
function checkCatalog(c,v,s){
 const fail=m=>{throw Error(m)},vs=v.vehicles.filter(x=>x.priority==="primary"&&x.decision==="admit"),links=new Set(vs.flatMap(x=>x.linkedCards)),fs=s.cards.filter(x=>["US101","USATT","SU106","SUATT"].includes(x[2])&&["core","aw06"].includes(x[4])&&!links.has(x[0])),expected=[...vs.map(x=>x.id),...fs.map(x=>x[0])].sort(),byId=new Map(c.cards.map(x=>[x.id,x])),resources=["A","X","F","B","M"];
 if(JSON.stringify([...byId.keys()].sort())!==JSON.stringify(expected)||byId.size!==c.cards.length)fail("scope");
 for(const x of c.cards){
  const y=vs.find(v=>v.id===x.id),z=fs.find(v=>v[0]===x.id);if(x.combatReady!==false||x.callable!==false||x.origin!==(y?.origin??z?.[2])||x.vehiclePool!==(y?.poolId??null)||x.classification!==(y?.classification??z?.[1]))fail("gate/provenance "+x.id);
  if(!x.roles.length||new Set(x.roles.map(r=>r.role)).size!==x.roles.length||x.roles.some(r=>!Number.isSafeInteger(r.count)||r.count<1)||x.headcount!==x.roles.reduce((n,r)=>n+r.count,0))fail("roster "+x.id);
  if(x.personalPolicy.length!==x.roles.length||!x.equipmentFamilies.length||!x.rolePurpose||!x.limitations||!x.partners.length||x.partners.some(id=>id===x.id||byId.get(id)?.faction!==x.faction))fail("design "+x.id);
  if(JSON.stringify(Object.keys(x.startingResources).sort())!==JSON.stringify([...resources].sort())||Object.values(x.startingResources).some(n=>!Number.isSafeInteger(n)||n<0))fail("resource "+x.id);
  if(Object.keys(x.capacity).sort().join(",")!=="cargo,objectives,passengers,space,wounded"||Object.values(x.capacity).some(n=>!Number.isSafeInteger(n)||n<0)||x.capacity.passengers>x.capacity.space||x.capacity.wounded*2>x.capacity.space||x.capacity.cargo>x.capacity.space||x.capacity.objectives*2>x.capacity.space)fail("capacity "+x.id);
  if(new Set(x.actions.map(a=>a.id)).size!==x.actions.length||!x.actions.length)fail("actions "+x.id);
  for(const a of x.actions){if(!a.adapter||!a.requireAny.length||a.requireAny.some(alt=>!alt.length||new Set(alt.map(r=>r.role)).size!==alt.length||alt.some(r=>!Number.isSafeInteger(r.count)||r.count<1||r.count>(x.roles.find(q=>q.role===r.role)?.count??0)))||Object.entries(a.cost).some(([k,n])=>!resources.includes(k)||!Number.isSafeInteger(n)||n<1||n>x.startingResources[k]))fail("action "+x.id+"/"+a.id);}
  if((x.kind==="air"&&(x.capacity.objectives||x.actions.some(a=>a.id==="extract"||a.id==="drive")))||(x.kind!=="vehicle"&&x.actions.some(a=>a.id==="extract"))||((x.capacity.objectives>0)!==x.actions.some(a=>a.id==="extract")))fail("extraction "+x.id);
  if(x.kind==="vehicle"&&!x.actions.some(a=>a.id==="drive")||x.kind==="air"&&!x.actions.some(a=>a.id==="fly")||x.kind==="towed"&&x.actions.some(a=>a.id==="drive"||a.id==="fly"))fail("movement "+x.id);
 }
 return {cards:c.cards.length,vehicles:vs.length,nonVehicles:fs.length,actions:c.cards.reduce((n,x)=>n+x.actions.length,0)};
}

function evaluateAction(card,state,id){
 const a=card.actions.find(x=>x.id===id);if(!a)return {ok:false,reason:"UNSUPPORTED"};
 if(!state||state.status!=="active")return {ok:false,reason:"NOT_ACTIVE"};
 if(!Array.isArray(state.occupants)||!state.resources)return {ok:false,reason:"INVALID_STATE"};
 const ids=new Set(),counts=new Map();
 for(const p of state.occupants){
  if(!p||typeof p.id!=="string"||!p.id||ids.has(p.id)||!card.roles.some(r=>r.role===p.role)||typeof p.qualified!=="boolean"||typeof p.fit!=="boolean")return {ok:false,reason:"INVALID_OCCUPANT"};
  ids.add(p.id);const cnt=counts.get(p.role)??{all:0,fit:0};cnt.all++;if(p.qualified&&p.fit)cnt.fit++;counts.set(p.role,cnt);
  if(cnt.all>card.roles.find(r=>r.role===p.role).count)return {ok:false,reason:"INVALID_OCCUPANT"};
 }
 for(const k of Object.keys(card.startingResources))if(!Number.isSafeInteger(state.resources[k])||state.resources[k]<0||state.resources[k]>card.startingResources[k])return {ok:false,reason:"INVALID_STOCK"};
 if(Object.keys(state.resources).some(k=>!Object.hasOwn(card.startingResources,k)))return {ok:false,reason:"INVALID_STOCK"};
 if(!a.requireAny.some(alt=>alt.every(r=>(counts.get(r.role)?.fit??0)>=r.count)))return {ok:false,reason:"MISSING_CREW"};
 for(const [k,n] of Object.entries(a.cost))if(state.resources[k]<n)return {ok:false,reason:"INSUFFICIENT_RESOURCE"};
 return {ok:true,delta:Object.fromEntries(Object.entries(a.cost).map(([k,n])=>[k,-n])),adapter:a.adapter};
}

function checkLoad(card,load){
 if(!load||typeof load!=="object"||Object.keys(load).sort().join(",")!=="cargo,objectives,passengers,wounded")return {ok:false,reason:"INVALID_LOAD"};
 for(const k of ["passengers","wounded","cargo","objectives"]){if(!Number.isSafeInteger(load[k])||load[k]<0)return {ok:false,reason:"INVALID_LOAD"};if(load[k]>card.capacity[k])return {ok:false,reason:"TYPE_LIMIT",key:k};}
 const space=load.passengers+2*load.wounded+load.cargo+2*load.objectives;
 if(space>card.capacity.space)return {ok:false,reason:"SHARED_SPACE"};
 return {ok:true,space,free:card.capacity.space-space};
}
module.exports={checkCatalog,evaluateAction,checkLoad};
