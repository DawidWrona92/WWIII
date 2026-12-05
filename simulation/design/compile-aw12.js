'use strict';
const {compileEquipment}=require('./compile-aw11');
const {FormationLedger}=require('../core/formation_ledger');
function compileMedical(scale,mode,seed=1985){
 const result=compileEquipment(scale,mode,seed),m=JSON.parse(JSON.stringify(result.manifest));
 m.id='aw12-'+scale+'-'+mode;m.equipment={schema:1,repairSeconds:15,airEncounters:true};m.medical={schema:1,beds:{company:4,reinforced:8,battalion:12}[scale],fieldBeds:2,aboardCasualties:true};m.personnel.fieldClinicInterrupt=true;
 const l=new FormationLedger(m);return {...result,manifest:m,equipment:l.equipmentView(),medical:l.medicalView(),combatReady:false};
}
module.exports={compileMedical};
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),out=process.argv[2]||path.join(__dirname,'../generatedAW12');fs.mkdirSync(out,{recursive:true});
 for(const scale of ['company','reinforced','battalion'])for(const mode of ['conquer','extraction'])fs.writeFileSync(path.join(out,scale+'-'+mode+'.json'),JSON.stringify(compileMedical(scale,mode),null,2)+'\n');
}
