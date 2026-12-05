'use strict';
const {compileTransport}=require('./compile-aw10');
const {FormationLedger}=require('../core/formation_ledger');
function compileEquipment(scale,mode,seed=1985){
 const result=compileTransport(scale,mode,seed),m=JSON.parse(JSON.stringify(result.manifest));
 m.id='aw11-'+scale+'-'+mode;m.equipment={schema:1};
 const l=new FormationLedger(m);return {...result,manifest:m,equipment:l.equipmentView(),combatReady:false};
}
module.exports={compileEquipment};
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),out=process.argv[2]||path.join(__dirname,'../generatedAW11');fs.mkdirSync(out,{recursive:true});
 for(const scale of ['company','reinforced','battalion'])for(const mode of ['conquer','extraction'])fs.writeFileSync(path.join(out,scale+'-'+mode+'.json'),JSON.stringify(compileEquipment(scale,mode),null,2)+'\n');
}
