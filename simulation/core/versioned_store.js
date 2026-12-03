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
 #records=new Map();#versions=new Map();#invariant;#transition;#active=false;#snapshots=new WeakSet();#prepared=new WeakSet();
 constructor(records,invariant=()=>true,transition=()=>true){this.#invariant=invariant;this.#transition=transition;for(const [k,v] of Object.entries(records)){this.#records.set(k,freeze(clean(v)));this.#versions.set(k,1);}this.#check(this.#records);}
 #check(records){const plain=freeze(Object.fromEntries(records));if(this.#invariant(plain)!==true)throw Error('Invariant rejected');}
 version(k){if(this.#active)throw Error('Use declared read API during transaction');return this.#versions.get(k)||0;}
 snapshot(){if(this.#active)throw Error('Use declared read API during transaction');const snap=freeze({records:Object.fromEntries([...this.#records].sort(([a],[b])=>a.localeCompare(b))),versions:Object.fromEntries([...this.#versions].sort(([a],[b])=>a.localeCompare(b)))});this.#snapshots.add(snap);return snap;}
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
  const reads=new Set(intent.reads),writes=new Set(intent.writes),draft=new Map();
  for(const k of new Set([...reads,...writes]))if(intent.expected[k]!==this.version(k))return {ok:false,reason:'STALE',key:k};
  // Read only from declared keys; reads see staged writes made by this same tx.
  const access={read:k=>{if(!reads.has(k)&&!writes.has(k))throw Error('Undeclared read: '+k);return draft.has(k)?draft.get(k):this.#records.get(k);},write:(k,v)=>{if(!writes.has(k))throw Error('Undeclared write: '+k);draft.set(k,freeze(clean(v)));}};
  this.#active=true;
  try{
   const outcome=intent.apply(Object.freeze(access));if(outcome&&typeof outcome.then==='function')throw Error('Async transactions not permitted');
   if(outcome===false)return {ok:false,reason:'REJECTED'};
   const proposed=new Map(this.#records);for(const [k,v] of draft)proposed.set(k,v);this.#check(proposed);
   if(this.#transition(freeze(Object.fromEntries(this.#records)),freeze(Object.fromEntries(proposed)),Object.freeze([...draft.keys()]))!==true)throw Error('Transition rejected');
   // Atomic visibility: publish new map and versions only after all validation.
   const versions=new Map(this.#versions);for(const k of draft.keys())versions.set(k,(this.#versions.get(k)||0)+1);
   this.#records=proposed;this.#versions=versions;return {ok:true};
  }catch(e){return {ok:false,reason:'INVALID',detail:e.message};}finally{this.#active=false;}
 }
 // Same prepared snapshot for competing requests. Stale losers are rejected;
 // policy may explicitly replan next tick, never implicitly retry a failed write.
 batch(intents,{order,reverse=false}={}){if(this.#active)throw Error('Reentrant batch');if(intents.some(i=>!this.#prepared.has(i)))throw Error('Unprepared batch intent');const items=intents.map(intent=>({intent,reads:intent.reads,writes:intent.writes,apply:()=>({id:intent.id,...this.transact(intent)})}));for(const g of components(items))if(g.items.length>1){if(typeof order!=='function')throw Error('Conflicting intents need explicit arbitration');for(let i=0;i<g.items.length;i++)for(let j=i+1;j<g.items.length;j++){let a=g.items[i].intent,b=g.items[j].intent,x=order(a,b),y=order(b,a);if(!Number.isFinite(x)||!Number.isFinite(y)||!x||Math.sign(x)!==-Math.sign(y))throw Error('Arbitration must distinguish competing intents');}}return commit(items,{order:order?(a,b)=>order(a.intent,b.intent):undefined,reverse});}
}
module.exports={VersionedStore};
