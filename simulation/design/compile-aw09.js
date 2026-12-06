'use strict';
const {compileEconomy}=require('./compile-aw08');
const {FormationLedger}=require('../core/formation_ledger');
const policy=require('./logistics-aw09.json');
function compileLogistics(scale,mode,seed=1985){
 const result=compileEconomy(scale,mode,seed,undefined,{includeReport:false}),m=JSON.parse(JSON.stringify(result.manifest));
 const config=policy.scales[scale];if(!config)throw Error('Unknown scale');
 m.id='aw09-'+scale+'-'+mode;m.logistics={schema:1,...config,homeMultiplier:policy.homeMultiplier,transferSeconds:policy.transferSeconds};
 const l=new FormationLedger(m);return {...result,manifest:m,logistics:l.logisticsView(),combatReady:false};
}
module.exports={compileLogistics};
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),out=process.argv[2]||path.join(__dirname,'../generatedAW09');fs.mkdirSync(out,{recursive:true});
 for(const scale of ['company','reinforced','battalion'])for(const mode of ['conquer','extraction']){
  const r=compileLogistics(scale,mode);fs.writeFileSync(path.join(out,scale+'-'+mode+'.json'),JSON.stringify(r,null,2)+'\n');
 }
}
