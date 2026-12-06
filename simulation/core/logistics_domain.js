'use strict';
// Abstract RTS stock accounting, not a physical transport or combat simulation.
const {cards}=require('../design/unit-catalog-aw06.json');
const {evaluateAction,checkLoad}=require('../design/unit-contract');
const K=['A','X','F','B','M'],SIDES=['US','VDV'],byCard=new Map(cards.map(c=>[c.id,c]));
const zero=()=>({A:0,X:0,F:0,B:0,M:0}),total=x=>x.A+x.X+x.F+x.B+x.M;
const int=n=>Number.isSafeInteger(n)&&n>=0,vec=x=>!!x&&Object.keys(x).length===5&&int(x.A)&&int(x.X)&&int(x.F)&&int(x.B)&&int(x.M);
const add=(a,b,sign=1)=>({A:a.A+sign*b.A,X:a.X+sign*b.X,F:a.F+sign*b.F,B:a.B+sign*b.B,M:a.M+sign*b.M});
const fits=(a,b)=>a.A<=b.A&&a.X<=b.X&&a.F<=b.F&&a.B<=b.B&&a.M<=b.M,emptyLoad=()=>({passengers:0,wounded:0,objectives:0});
const uk=id=>'log:unit:'+id,dk=id=>'log:depot:'+id,ak=s=>'log:account:'+s,kit=id=>'kit:'+id;
const fail=reason=>({ok:false,reason});
const idOk=s=>typeof s==='string'&&/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}$/.test(s);
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
class LogisticsDomain{
 constructor(m){
  const p=m.logistics;if(!m.personnel||p?.schema!==1||!int(p.homeMultiplier)||p.homeMultiplier>10||!int(p.fobCount)||p.fobCount>20||!int(p.fobCapacity)||p.fobCapacity<1||p.fobCapacity>10000||!int(p.transferSeconds)||p.transferSeconds<1||p.transferSeconds>=m.duration)throw Error('Invalid logistics policy');
  this.p=p;this.units=new Map(m.units.map(u=>[u.id,u]));this.slots=new Map(m.personnel.slots.map(s=>[s.id,s]));this.people=new Map(m.personnel.people.map(p=>[p.id,p]));
  this.cards=new Map();this.depots=new Map();this.initialTotal={};
  for(const u of m.units){const c=byCard.get(u.type);if(!c||c.faction!==(u.side==='US'?'USA':'USSR')||c.headcount!==u.billets||u.kind!==(c.kind==='towed'?'team':c.kind))throw Error('Logistics card mismatch '+u.id);const slots=m.personnel.slots.filter(s=>s.unit===u.id);if(slots.length!==c.headcount||c.roles.some(role=>slots.filter(s=>s.role===role.role).length!==role.count))throw Error('Logistics roster mismatch '+u.id);this.cards.set(u.id,c);}
  for(const side of SIDES){
   const organic=[...this.units.values()].filter(u=>u.side===side).reduce((a,u)=>add(a,this.cards.get(u.id).startingResources),zero());
   const home=Object.fromEntries(K.map(k=>[k,organic[k]*p.homeMultiplier]));
   this.initialTotal[side]=add(organic,home);
   this.depots.set(side+':HOME',{side,home:true,capacity:total(home),initial:home});
   for(let i=1;i<=p.fobCount;i++)this.depots.set(side+':FOB:'+i,{side,home:false,capacity:p.fobCapacity,initial:zero()});
  }
  for(const id of this.depots.keys())if(this.units.has(id))throw Error('Reserved depot ID '+id);
 }
 initial(){
  const r={};
  for(const [id,c] of this.cards)r[uk(id)]={stock:{...c.startingResources},cargo:zero(),occupancy:emptyLoad(),job:null,revision:0};
  for(const [id,d] of this.depots)r[dk(id)]={phase:d.home?'active':'unused',site:d.home?id:null,stock:d.initial,revision:0};
  for(const side of SIDES)r[ak(side)]={consumed:zero(),lost:zero(),withdrawn:zero(),revision:0};
  return r;
 }
 count(){return this.units.size+this.depots.size+2;}
 occupants(r,id){
  const a=[];for(const [pid,p] of this.people){const st=r['person:'+pid],slot=this.slots.get(st?.slot);if(st?.status==='assigned'&&slot?.unit===id)a.push({id:pid,role:slot.role,fit:true,qualified:p.qualifications.includes(slot.qualification)});}return a;
 }
 action(r,id,name){
  const gate=this.equipment?.gate(r,id,name);if(gate&&!gate.ok)return gate;
  return evaluateAction(this.cards.get(id),{status:r[kit(id)].status,occupants:this.occupants(r,id),resources:r[uk(id)].stock},name);
 }
 loadOk(id,u){return checkLoad(this.cards.get(id),{...u.occupancy,cargo:total(u.cargo)}).ok;}
 valid(r){
  const sums={US:zero(),VDV:zero()};
  for(const [id,u] of this.units){
   const x=r[uk(id)],c=this.cards.get(id);if(!x||!int(x.revision)||!x.occupancy||Object.keys(x.occupancy).length!==3||!int(x.occupancy.objectives)||!int(x.occupancy.passengers)||!int(x.occupancy.wounded)||!vec(x.stock)||!vec(x.cargo)||!fits(x.stock,c.startingResources)||!this.loadOk(id,x))return false;
   const status=r[kit(id)].status;
   if(['lost','withdrawn'].includes(status)&&(total(x.stock)||total(x.cargo)||x.job||x.occupancy.objectives||x.occupancy.passengers||x.occupancy.wounded))return false;
   if(status!=='active'&&(total(x.cargo)||x.job||x.occupancy.objectives||x.occupancy.passengers||x.occupancy.wounded))return false;
   if(x.job){const j=x.job;if(j.token!==x.revision||!['load','unload'].includes(j.direction)||!vec(j.amount)||!total(j.amount)||!int(j.otherRevision)||!int(j.token)||j.token>x.revision||!int(j.since)||j.since>r.clock.second||!this.endpoint(u.side,j.other,j.direction))return false;}
   const s=sums[u.side];s.A+=x.stock.A+x.cargo.A;s.X+=x.stock.X+x.cargo.X;s.F+=x.stock.F+x.cargo.F;s.B+=x.stock.B+x.cargo.B;s.M+=x.stock.M+x.cargo.M;
  }
  for(const [id,d] of this.depots){
   const x=r[dk(id)];if(!x||!int(x.revision)||!vec(x.stock)||total(x.stock)>d.capacity||!['active','unused','lost'].includes(x.phase)||d.home&&x.phase!=='active'||(x.phase==='active')!==idOk(x.site)||x.phase!=='active'&&total(x.stock))return false;
   const s=sums[d.side];s.A+=x.stock.A;s.X+=x.stock.X;s.F+=x.stock.F;s.B+=x.stock.B;s.M+=x.stock.M;
  }
  for(const side of SIDES){const a=r[ak(side)];if(!a||!int(a.revision)||!vec(a.consumed)||!vec(a.lost)||!vec(a.withdrawn))return false;
   const s=sums[side],init=this.initialTotal[side],sup=this.support?.inTransitStock(r,side);
   const tA=s.A+(sup?sup.A:0),tX=s.X+(sup?sup.X:0),tF=s.F+(sup?sup.F:0),tB=s.B+(sup?sup.B:0),tM=s.M+(sup?sup.M:0);
   if(tA+a.consumed.A+a.lost.A+a.withdrawn.A!==init.A||tX+a.consumed.X+a.lost.X+a.withdrawn.X!==init.X||tF+a.consumed.F+a.lost.F+a.withdrawn.F!==init.F||tB+a.consumed.B+a.lost.B+a.withdrawn.B!==init.B||tM+a.consumed.M+a.lost.M+a.withdrawn.M!==init.M)return false;}
  return true;
 }
 transition(a,b,keys){
  for(const k of keys.filter(k=>k.startsWith('log:'))){
   if(!a[k]||!b[k]||b[k].revision!==a[k].revision+1)return false;
   if(k.startsWith('log:account:')&&['consumed','lost','withdrawn'].some(f=>!fits(a[k][f],b[k][f])))return false;
   if(k.startsWith('log:depot:')&&a[k].phase==='lost'&&b[k].phase!=='lost')return false;
  }return true;
 }
 endpoint(side,id,direction){
  const d=this.depots.get(id);if(d?.side===side)return {key:dk(id),kind:'depot',field:'stock',cap:d.capacity};
  const u=this.units.get(id);if(direction==='unload'&&u?.side===side)return {key:uk(id),kind:'unit',field:'stock',cap:this.cards.get(id).startingResources};
  return null;
 }
 ready(r,id,e){return e.kind==='depot'?r[e.key].phase==='active':r[kit(id)].status==='active';}
 account(r,changes,side,field,amount){
  const key=ak(side),a=changes[key]??r[key];changes[key]={...a,[field]:add(a[field],amount),revision:r[key].revision+1};
 }
 // Kit losses and withdrawals are reconciled in the same store transaction.
 reconcile(r,changes){
  for(const [id,u] of this.units){
   const status=changes[kit(id)]?.status;
   if(!['lost','withdrawn'].includes(status)||r[kit(id)].status===status)continue;
   const k=uk(id),x=changes[k]??r[k];this.account(r,changes,u.side,status==='lost'?'lost':'withdrawn',add(x.stock,x.cargo));
   changes[k]={stock:zero(),cargo:zero(),occupancy:emptyLoad(),job:null,revision:r[k].revision+1};
  }return changes;
 }
 // Only a trusted game host can submit confirmations; they are bound to exact IDs/revisions.
 plan(r,side,id,revision,type,args={}){
  const u=this.units.get(id),d=this.depots.get(id);
  if(!SIDES.includes(side)||u?.side!==side&&d?.side!==side)return fail('UNKNOWN_OR_FOREIGN');
  const k=u?uk(id):dk(id),x=r[k],now=r.clock.second;
  if(revision!==x.revision)return fail('STALE_LOGISTICS');
  if(!args||typeof args!=='object')return fail('INVALID_ARGS');
  if(d){
   if(type!=='destroy'||d.home||x.phase!=='active'||args.confirmed!==true||args.depotId!==id||args.revision!==revision)return fail('INVALID_DEPOT_EVENT');
   const changes={[k]:{...x,phase:'lost',site:null,stock:zero(),revision:revision+1}};this.account(r,changes,side,'lost',x.stock);return {ok:true,changes};
  }
  if(r[kit(id)].status!=='active')return fail('NOT_ACTIVE');
  const write=y=>({ok:true,changes:{[k]:{...y,revision:revision+1}}});
  if(type==='occupancy'){
   const o=args.occupancy;if(args.confirmed!==true||args.unitId!==id||args.revision!==revision||!o||Object.keys(o).sort().join(',')!=='objectives,passengers,wounded'||!this.loadOk(id,{...x,occupancy:o}))return fail('INVALID_OCCUPANCY');
   if(eq(x.occupancy,o))return {ok:true,changes:{}};
   return write({...x,occupancy:o,job:null});
  }
  if(type==='cancel'){if(!x.job)return fail('NO_JOB');return write({...x,job:null});}
  if(type==='consume'||type==='build'){
   const name=type==='build'?'build':args.action;
   if(type==='consume'&&name==='build')return fail('USE_BUILD_EVENT');
   const action=this.action(r,id,name);
   if(!action.ok)return action;
   const cost={...zero(),...Object.fromEntries(Object.entries(action.delta).map(([k,n])=>[k,-n]))};
   if(!total(cost)||args.confirmed!==true||args.unitId!==id||args.revision!==revision||args.action!==name)return fail('INVALID_ACTION_CONFIRMATION');
   const changes={[k]:{...x,stock:add(x.stock,cost,-1),job:null,revision:revision+1}};
   if(type==='build'){
    const target=this.depots.get(args.depotId),y=r[dk(args.depotId)];
    if(!target||target.side!==side||target.home||y.phase!=='unused'||args.depotRevision!==y.revision||!idOk(args.siteId)||[...this.depots.keys()].some(id=>r[dk(id)].site===args.siteId))return fail('INVALID_BUILD_SITE');
    changes[dk(args.depotId)]={...y,phase:'active',site:args.siteId,revision:y.revision+1};
   }
   this.account(r,changes,side,'consumed',cost);return {ok:true,changes};
  }
  if(type==='begin'){
   if(x.job)return fail('BUSY');
   const direction=args.direction,other=args.other,amount=args.amount,e=this.endpoint(side,other,direction);
   if(!['load','unload'].includes(direction)||!e||!vec(amount)||!total(amount)||!this.ready(r,other,e))return fail('INVALID_TRANSFER');
   const y=r[e.key];if(args.otherRevision!==y.revision)return fail('STALE_ENDPOINT');
   const action=this.action(r,id,direction);if(!action.ok)return action;
   const reason=this.transferCheck(id,x,e,y,direction,amount);if(reason)return fail(reason);
   return write({...x,job:{direction,other,amount,otherRevision:y.revision,token:revision+1,since:now}});
  }
  if(type==='complete'){
   const j=x.job;if(!j)return fail('NO_JOB');const e=this.endpoint(side,j.other,j.direction),y=r[e.key];
   if(args.confirmed!==true||args.unitId!==id||args.token!==j.token||args.other!==j.other||args.direction!==j.direction||args.revision!==revision||!eq(args.amount,j.amount))return fail('INVALID_TRANSFER_CONFIRMATION');
   if(now-j.since<this.p.transferSeconds)return fail('TRANSFER_PENDING');
   if(!this.ready(r,j.other,e))return fail('ENDPOINT_UNAVAILABLE');
   if(e.key!==k&&y.revision!==j.otherRevision)return fail('STALE_ENDPOINT');
   const action=this.action(r,id,j.direction);if(!action.ok)return action;
   const reason=this.transferCheck(id,x,e,y,j.direction,j.amount);if(reason)return fail(reason);
   const carrier={...x,cargo:add(x.cargo,j.amount,j.direction==='load'?1:-1),job:null,revision:revision+1};
   const otherStock=add(y.stock,j.amount,j.direction==='load'?-1:1);
   if(e.key===k)return {ok:true,changes:{[k]:{...carrier,stock:otherStock}}};
   return {ok:true,changes:{[k]:carrier,[e.key]:{...y,stock:otherStock,revision:y.revision+1, ...(e.kind==='unit'?{job:null}:{})}}};
  }
  return fail('UNKNOWN_LOGISTICS_EVENT');
 }
 transferCheck(id,x,e,y,direction,amount){
  if(direction==='load'){
   if(!fits(amount,y.stock))return 'INSUFFICIENT_STOCK';
   if(!this.loadOk(id,{...x,cargo:add(x.cargo,amount)}))return 'CAPACITY';
  }else{
   if(!fits(amount,x.cargo))return 'INSUFFICIENT_CARGO';
   const next=add(y.stock,amount);
   if(e.kind==='depot'?total(next)>e.cap:!fits(next,e.cap))return 'CAPACITY';
  }return null;
 }
 view(r){return {units:[...this.units].map(([id,u])=>({id,side:u.side,type:u.type,status:r[kit(id)].status,...r[uk(id)]})),depots:[...this.depots].map(([id,d])=>({id,side:d.side,home:d.home,capacity:d.capacity,...r[dk(id)]})),accounts:Object.fromEntries(SIDES.map(s=>[s,{initial:this.initialTotal[s],...r[ak(s)]}]))};}
}
module.exports={LogisticsDomain};
