'use strict';
const {compileLogistics}=require('./compile-aw09');
const {FormationLedger}=require('../core/formation_ledger');
function compileTransport(scale,mode,seed=1985){
 const result=compileLogistics(scale,mode,seed),m=JSON.parse(JSON.stringify(result.manifest));
 m.id='aw10-'+scale+'-'+mode;m.transport={schema:1,flightSeconds:10};
 const l=new FormationLedger(m);return {...result,manifest:m,transport:l.transportView(),combatReady:false};
}
module.exports={compileTransport};
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),out=process.argv[2]||path.join(__dirname,'../generatedAW10');fs.mkdirSync(out,{recursive:true});
 for(const scale of ['company','reinforced','battalion'])for(const mode of ['conquer','extraction'])fs.writeFileSync(path.join(out,scale+'-'+mode+'.json'),JSON.stringify(compileTransport(scale,mode),null,2)+'\n');
}
