'use strict';
const {checkCatalog,evaluateAction,checkLoad}=require('../design/unit-contract');
function runChecks(c,v,s){
 const assert=(cond,msg)=>{if(!cond)throw Error(msg)},stats=checkCatalog(c,v,s);let probes=0;
 const fresh=x=>({status:"active",occupants:x.roles.flatMap(r=>Array.from({length:r.count},(_,i)=>({id:r.role+":"+i,role:r.role,qualified:true,fit:true}))),resources:{...x.startingResources}});
 const by=id=>c.cards.find(x=>x.id===id),empty={passengers:0,wounded:0,cargo:0,objectives:0};
 for(const x of c.cards){
  for(const a of x.actions){const state=fresh(x),before=JSON.stringify(state);assert(evaluateAction(x,state,a.id).ok,x.id+" full "+a.id);probes++;
   assert(!evaluateAction(x,{...state,occupants:[]},a.id).ok,x.id+" empty "+a.id);probes++;
   assert(!evaluateAction(x,{...state,occupants:state.occupants.map(p=>({...p,qualified:false}))},a.id).ok,"unqualified");probes++;
   assert(!evaluateAction(x,{...state,occupants:state.occupants.map(p=>({...p,fit:false}))},a.id).ok,"unfit");probes++;
   assert(!evaluateAction(x,{...state,status:"lost"},a.id).ok,"lost");probes++;
   for(const k of Object.keys(a.cost)){assert(!evaluateAction(x,{...state,resources:{...state.resources,[k]:0}},a.id).ok,"depleted");probes++;}
   assert(JSON.stringify(state)===before,"mutated input");
  }
  assert(checkLoad(x,empty).ok,"empty load");probes++;
  for(const k of Object.keys(empty)){assert(!checkLoad(x,{...empty,[k]:x.capacity[k]+1}).ok,"overflow "+k);probes++;}
 }
 const bh=by("us_uh60"),bmd=by("su_bmd1"),btr=by("su_btrd"),truck=by("us_m35");
 assert(checkLoad(bh,{...empty,passengers:by("us_rifle").headcount}).ok,"full US squad");probes++;
 assert(!checkLoad(bmd,{...empty,passengers:by("vdv_rifle").headcount}).ok,"no phantom BMD seats");probes++;
 assert(checkLoad(btr,{...empty,passengers:by("vdv_rifle").headcount}).ok,"full VDV squad");probes++;
 assert(!checkLoad(truck,{...empty,passengers:12,cargo:12}).ok,"shared cargo");probes++;
 assert(checkLoad(truck,{...empty,cargo:8,objectives:2}).ok,"mixed objective cargo");probes++;
 assert(!checkLoad(bh,{...empty,objectives:1}).ok,"air extraction");probes++;
 const state=fresh(bmd);state.occupants=state.occupants.filter(p=>p.role!=="Driver");assert(!evaluateAction(bmd,state,"drive").ok&&evaluateAction(bmd,state,"engage").ok,"independent stations");probes++;
 const med=by("us_uh60_med"),ms=fresh(med);ms.occupants=ms.occupants.filter(p=>p.role!=="Medic");assert(evaluateAction(med,ms,"fly").ok&&!evaluateAction(med,ms,"stabilize").ok,"independent med");probes++;
 const c2=by("us_uh60_c2"),cs=fresh(c2);cs.occupants=cs.occupants.filter(p=>p.role!=="Radio");assert(evaluateAction(c2,cs,"fly").ok&&!evaluateAction(c2,cs,"command").ok,"independent command");probes++;
 const ds=fresh(bmd);ds.occupants.push(ds.occupants[0]);assert(!evaluateAction(bmd,ds,"drive").ok,"duplicate person");probes++;
 assert(!evaluateAction(bmd,{...fresh(bmd),resources:{...bmd.startingResources,F:999}}, "drive").ok,"stock inflation");probes++;
 for(const mutate of [x=>x.cards.pop(),x=>x.cards[0].combatReady=true,x=>x.cards[0].partners=["no_unit"],x=>x.cards.find(a=>a.id==="us_uh60").capacity.objectives=1,x=>x.cards.find(a=>a.id==="su_btrd").vehiclePool="su_gaz",x=>x.cards[0].actions[0].requireAny=[[{role:"ghost",count:1}]]]){
  const clone=JSON.parse(JSON.stringify(c));mutate(clone);let rejected=false;try{checkCatalog(clone,v,s)}catch(e){rejected=true;}assert(rejected,"bad data accepted");probes++;
 }
 return {...stats,probes};
}
console.log('PASS AW-06',runChecks(require('../design/unit-catalog-aw06.json'),require('../design/vehicle-catalog-1985.json'),require('../design/scenario-1985.json')));
