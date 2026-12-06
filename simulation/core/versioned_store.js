'use strict';
/* Strict atomic store for AW-02/AW-03. No direct access to mutable live records.
 * This is a new-system reference kernel, not a claim that legacy Sim state has
 * already migrated to it. Records must be JSON values with finite numbers.
 */
const {commit,components}=require('./transaction');
function clean(v){
 if(v===null||typeof v==='string'||typeof v==='boolean')return v;
 if(typeof v==='number'&&Number.isFinite(v))return v;
 if(Array.isArray(v))return v.map(clean);
 if(v&&Object.getPrototypeOf(v)===Object.prototype){return Object.fromEntries(Object.entries(v).map(([k,x])=>[k,clean(x)]));}
 throw Error('Record must contain finite JSON values');
}
function freeze(v){if(v&&typeof v==='object'){for(const x of Object.values(v))freeze(x);Object.freeze(v)}return v;}
class VersionedStore {
 #records=new Map();#versions=new Map();#invariant;#transition;#active=false;#snapshots=new WeakSet();#prepared=new WeakSet();#plain=null;#versionsObj=null;#snap=null;
 constructor(records,invariant=()=>true,transition=()=>true){
  this.#invariant=invariant;this.#transition=transition;
  const entries=Object.entries(records).sort(([a],[b])=>a.localeCompare(b));
  const plain={},vers={};
  for(const [k,v] of entries){const fv=freeze(clean(v));this.#records.set(k,fv);this.#versions.set(k,1);plain[k]=fv;vers[k]=1;}
  this.#plain=Object.freeze(plain);this.#versionsObj=Object.freeze(vers);
  this.#check(this.#plain);
 }
 #check(plain){if(this.#invariant(plain)!==true)throw Error('Invariant rejected');}
 version(k){if(this.#active)throw Error('Use declared read API during transaction');return this.#versions.get(k)||0;}
 snapshot(){if(this.#active)throw Error('Use declared read API during transaction');if(this.#snap)return this.#snap;const snap=Object.freeze({records:this.#plain,versions:this.#versionsObj});this.#snapshots.add(snap);this.#snap=snap;return snap;}
 prepare({id,reads,writes,apply},snapshot=this.snapshot()){
  if(this.#active||!this.#snapshots.has(snapshot))throw Error('Snapshot not issued by this store');
  if(!id||!Array.isArray(reads)||!Array.isArray(writes)||typeof apply!=='function')throw Error('Invalid intent');
  for(const k of [...reads,...writes])if(typeof k!=='string'||!k||k==='*')throw Error('Explicit record keys required');
  const r=[...new Set(reads)],w=[...new Set(writes)];const expected=Object.fromEntries([...new Set([...r,...w])].map(k=>[k,Object.hasOwn(snapshot.versions,k)?snapshot.versions[k]:0]));
  const intent=Object.freeze({id,reads:Object.freeze(r),writes:Object.freeze(w),expected:Object.freeze(expected),apply});this.#prepared.add(intent);return intent;
 }
 transact(intent){
  if(this.#active)return {ok:false,reason:'REENTRANT'};
  if(!this.#prepared.has(intent))return {ok:false,reason:'UNPREPARED'};
  for(const k of Object.keys(intent.expected))if(intent.expected[k]!==(this.#versions.get(k)||0))return {ok:false,reason:'STALE',key:k};
  const reads=new Set(intent.reads),writes=new Set(intent.writes),draft=new Map();
  // Read only from declared keys; reads see staged writes made by this same tx.
  const access={read:k=>{if(!reads.has(k)&&!writes.has(k))throw Error('Undeclared read: '+k);return draft.has(k)?draft.get(k):this.#records.get(k);},write:(k,v)=>{if(!writes.has(k))throw Error('Undeclared write: '+k);draft.set(k,freeze(clean(v)));}};
  this.#active=true;
  try{
   const outcome=intent.apply(Object.freeze(access));if(outcome&&typeof outcome.then==='function')throw Error('Async transactions not permitted');
   if(outcome===false)return {ok:false,reason:'REJECTED'};
   let proposedPlain=this.#plain,addedKey=false;
   if(draft.size>0){
    const next={...this.#plain};
    for(const [k,v] of draft){if(!this.#records.has(k))addedKey=true;next[k]=v;}
    proposedPlain=Object.freeze(next);
   }
   this.#check(proposedPlain);
   if(this.#transition(this.#plain,proposedPlain,Object.freeze([...draft.keys()]))!==true)throw Error('Transition rejected');
   // Atomic visibility: publish new state and versions only after all validation.
   if(draft.size>0){
    if(addedKey){
     for(const [k,v] of draft){this.#records.set(k,v);this.#versions.set(k,(this.#versions.get(k)||0)+1);}
     const keys=[...this.#records.keys()].sort((a,b)=>a.localeCompare(b));
     const plain={},vers={};for(const k of keys){plain[k]=this.#records.get(k);vers[k]=this.#versions.get(k);}
     this.#plain=Object.freeze(plain);this.#versionsObj=Object.freeze(vers);
    }else{
     const vers={...this.#versionsObj};
     for(const [k,v] of draft){this.#records.set(k,v);const nv=(this.#versions.get(k)||0)+1;this.#versions.set(k,nv);vers[k]=nv;}
     this.#plain=proposedPlain;this.#versionsObj=Object.freeze(vers);
    }
    this.#snap=null;
   }
   return {ok:true};
  }catch(e){return {ok:false,reason:'INVALID',detail:e.message};}finally{this.#active=false;}
 }
 // Same prepared snapshot for competing requests. Stale losers are rejected;
 // policy may explicitly replan next tick, never implicitly retry a failed write.
 batch(intents,{order,reverse=false}={}){if(this.#active)throw Error('Reentrant batch');if(intents.some(i=>!this.#prepared.has(i)))throw Error('Unprepared batch intent');const items=intents.map(intent=>({intent,reads:intent.reads,writes:intent.writes,apply:()=>({id:intent.id,...this.transact(intent)})}));for(const g of components(items))if(g.items.length>1){if(typeof order!=='function')throw Error('Conflicting intents need explicit arbitration');for(let i=0;i<g.items.length;i++)for(let j=i+1;j<g.items.length;j++){let a=g.items[i].intent,b=g.items[j].intent,x=order(a,b),y=order(b,a);if(!Number.isFinite(x)||!Number.isFinite(y)||!x||Math.sign(x)!==-Math.sign(y))throw Error('Arbitration must distinguish competing intents');}}return commit(items,{order:order?(a,b)=>order(a.intent,b.intent):undefined,reverse});}
}
module.exports={VersionedStore};
