'use strict';
const {FormationLedger,validate}=require('../core/formation_ledger');
const {withPersonnel}=require('../core/personnel');
const {ensureIdentities}=require('../core/person_identity');
const plan=require('./formations.json');
const fixture=require('../examples/reference-fixture.json');
const rosters=require('../examples/personnel-rosters.json');
const SIDES=['US','VDV'];
const TRAVEL={infantry:20,team:25,vehicle:30,air:45};
const sum=(a,i)=>a.slice(0,i+1).reduce((x,y)=>x+y,0);
const copy=x=>JSON.parse(JSON.stringify(x));
function compile(scale,mode,seed=1985,design=plan,source=fixture,sourceRosters=rosters){
 if(design.schema!==1||JSON.stringify(design.scales)!==JSON.stringify(plan.scales)||new Set(design.groups).size!==design.groups.length)throw Error('Invalid design schema');
 const i=design.scales.indexOf(scale),d=copy(source),c=d.match_config,rules=c.modes[mode];
 if(i<0||!rules||!Number.isInteger(seed)||seed<0||seed>0xffffffff)throw Error('Invalid scale/mode/seed');
 for(const u of d.units)u.roster=sourceRosters.rosters[u.id].map(([role,count])=>({role,count}));
 c.reserve_personnel=0;c.reserve_pilots=0;
 const m={schema:1,id:'aw04-'+scale+'-'+mode,classification:'fictional_unbalanced_projection',duration:rules.duration_s,rpCap:c.rp_cap,rpPerMinute:rules.rp_per_min,accounts:copy(c.rp_initial_by_faction),groups:[],units:[]};
 const pending=[],budget={},excluded=new Set(design.excludedLegacy),seen=new Set();
 const triple=a=>Array.isArray(a)&&a.length===3&&a.every(x=>Number.isSafeInteger(x)&&x>=0&&x<=1000);
 for(const side of SIDES){const p=design[side];m.groups.push({id:side,side,parent:null,label:p.label});
  for(const g of design.groups){m.groups.push({id:side+':'+g,side,parent:side,label:g});for(let j=0;j<=i;j++)m.groups.push({id:side+':'+g+':'+design.scales[j],side,parent:side+':'+g,label:design.scales[j]+' allocation'});}
  for(const [g,type,counts,starts,unlock] of p.entries){const u=d.units.find(u=>u.id===type&&u.faction===side);
   if(!u||!design.groups.includes(g)||excluded.has(type)||seen.has(type)||!triple(counts)||!triple(starts)||starts.some((x,j)=>x>counts[j])||(unlock!==null&&(!Number.isSafeInteger(unlock)||unlock<0||unlock>86400)))throw Error('Invalid card '+type);
   seen.add(type);let n=0;for(let j=0;j<=i;j++)for(let k=0;k<counts[j];k++){
    const id=side+':'+type+':'+String(++n).padStart(3,'0');m.units.push({id,side,group:side+':'+g+':'+design.scales[j],type,label:u.name,kind:u.kind,initial:k<starts[j]?'active':'reserve',cost:u.cost_rp,unlock:unlock??Math.max(u.unlock_s||0,c.phase_unlock_s[u.phase-1]),travel:TRAVEL[u.kind],billets:u.headcount,asset:u.kind==='infantry'?null:'equipment:'+id});
   }
  }
  for(const [g,type,counts,role] of p.pending){if(seen.has(type)||d.units.some(u=>u.id===type)||!design.groups.includes(g)||!triple(counts)||typeof role!=='string')throw Error('Invalid pending '+type);seen.add(type);pending.push({side,group:g,type,count:sum(counts,i),role,status:'blocked_AW05_AW06'});}
  budget[side]=Object.fromEntries(Object.entries(p.supportBudget).map(([k,a])=>{if(!triple(a))throw Error('Invalid budget');return [k,a[i]];}));
  const active=m.units.filter(u=>u.side===side&&u.initial==='active');if(!active.some(u=>u.type===(side==='US'?'us_supply':'vdv_supply'))||!active.some(u=>u.type===(side==='US'?'us_cmd':'vdv_cmd')))throw Error('Missing common foundation');
  if(active.some(u=>u.unlock!==0))throw Error('Initial unit locked');
 }
 for(const u of d.units)if(!seen.has(u.id)&&!excluded.has(u.id))throw Error('Unclassified legacy card '+u.id);
 validate(m);const full=withPersonnel(m,d);full.personnel.identitySeed=seed;
 // Names created at default seed by withPersonnel; regenerate at the requested seed.
 for(const p of full.personnel.people)for(const k of ['firstName','lastName','rank'])delete p[k];
 for(const side of SIDES){const own=new Set(full.units.filter(u=>u.side===side).map(u=>u.id));const available=new Set(full.personnel.slots.filter(s=>own.has(s.unit)).map(s=>s.qualification));const pools=new Set();for(const [pool,counts,qs] of design[side].reservePools){if(pools.has(pool)||!triple(counts)||!Array.isArray(qs)||!qs.length)throw Error('Invalid reserve pool '+pool);pools.add(pool);const eligible=qs.filter(q=>available.has(q));if(!eligible.length&&sum(counts,i)>0)throw Error('Empty reserve qualification pool '+pool);for(let n=0;n<sum(counts,i);n++)full.personnel.people.push({id:side+':reserve:'+pool+':'+String(n+1).padStart(3,'0'),side,initialSlot:null,qualifications:[eligible[n%eligible.length]]});}}
 ensureIdentities(full);new FormationLedger(full);return {manifest:full,pending,supportBudget:budget};
}
function summarize(result){const {manifest:m,pending,supportBudget}=result;return Object.fromEntries(SIDES.map(side=>{const units=m.units.filter(u=>u.side===side),people=m.personnel.people.filter(p=>p.side===side);return [side,{total:units.length,active:units.filter(u=>u.initial==='active').length,reserve:units.filter(u=>u.initial==='reserve').length,billets:units.reduce((s,u)=>s+u.billets,0),people:people.length,personnelReserve:people.filter(p=>p.initialSlot===null).length,vehicles:units.filter(u=>u.kind==='vehicle').length,air:units.filter(u=>u.kind==='air').length,truck:units.filter(u=>u.type===(side==='US'?'us_supply':'vdv_supply')).length,pending:pending.filter(p=>p.side===side).reduce((s,p)=>s+p.count,0),support:supportBudget[side]}];}));}
module.exports={compile,summarize};
if(require.main===module){const fs=require('node:fs'),path=require('node:path'),out=process.argv[2]||path.join(__dirname,'../generated');fs.mkdirSync(out,{recursive:true});let rows=[];for(const scale of plan.scales)for(const mode of ['conquer','extraction']){const r=compile(scale,mode);fs.writeFileSync(path.join(out,scale+'-'+mode+'.json'),JSON.stringify(r,null,2)+'\n');rows.push({scale,mode,...summarize(r)});}fs.writeFileSync(path.join(out,'summary.json'),JSON.stringify(rows,null,2)+'\n');console.log(JSON.stringify(rows,null,2));}
