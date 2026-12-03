/* AW-01E: deterministic conflict components and atomic external orders.
 * Pure scheduler: declared reads/writes; '*' conservatively conflicts with all.
 * No claim that legacy callbacks are themselves rollback-safe. */
(function(root){
'use strict';
function intersects(a,b){return a.has('*')&&b.size>0||b.has('*')&&a.size>0||[...a].some(x=>b.has(x));}
function conflict(a,b){return intersects(a.w,b.w)||intersects(a.w,b.r)||intersects(a.r,b.w);}
function components(items){
 const groups=[];
 for(const item of items){
  if(!Array.isArray(item.reads)||!Array.isArray(item.writes)||typeof item.apply!=='function')throw new Error('Invalid transaction declaration');
  const g={r:new Set(item.reads),w:new Set(item.writes),items:[item]};
  for(const old of groups.filter(o=>conflict(g,o))){for(const k of old.r)g.r.add(k);for(const k of old.w)g.w.add(k);g.items.push(...old.items);groups.splice(groups.indexOf(old),1);}
  groups.push(g);
 }
 return groups;
}
function commit(items,{order=()=>0,reverse=false,observe=null}={}){
 if(!items.length)return [];
 const groups=components(items),results=[];
 for(const g of reverse?[...groups].reverse():groups){
  for(const item of g.items.sort(order)){if(observe)observe(item);results.push(item.apply());}
 }
 return results;
}
// Graph clone for speculative external commands. Preserves aliases, typed arrays,
// Set/Map and undefined values; static definitions may explicitly be shared.
function cloneGraph(value,shared=new Set(),memo=new Map()){
 if(value===null||typeof value!=='object'||shared.has(value))return value;
 if(memo.has(value))return memo.get(value);
 let result;
 if(ArrayBuffer.isView(value)){result=new value.constructor(value);memo.set(value,result);return result;}
 if(value instanceof Set){result=new Set();memo.set(value,result);for(const x of value)result.add(cloneGraph(x,shared,memo));return result;}
 if(value instanceof Map){result=new Map();memo.set(value,result);for(const [k,v] of value)result.set(cloneGraph(k,shared,memo),cloneGraph(v,shared,memo));return result;}
 result=Array.isArray(value)?[]:Object.create(Object.getPrototypeOf(value));memo.set(value,result);
 for(const k of Object.keys(value))result[k]=cloneGraph(value[k],shared,memo);
 return result;
}
root.AFTransaction={components,commit,cloneGraph};if(typeof module!=='undefined')module.exports=root.AFTransaction;
})(typeof globalThis!=='undefined'?globalThis:this);
