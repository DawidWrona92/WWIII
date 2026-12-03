'use strict';
const {ensureV2,labelV2}=require('./person_identity_v2');
// Fictional display identities only; independent of simulation RNG and combat rules.
const NAMES={
 US:{first:'James John Robert Michael William David Richard Thomas Charles Daniel Matthew Mark Steven Paul Andrew Joseph Kevin Brian Timothy Scott Eric Jeffrey Patrick Gregory Anthony Christopher Kenneth Jason Ronald Edward Gary Larry Stephen Douglas Frank Martin Peter George Raymond Dennis'.split(' '),last:'Miller Davis Wilson Moore Taylor Anderson Thomas Jackson White Harris Martin Thompson Garcia Martinez Robinson Clark Lewis Lee Walker Hall Allen Young King Wright Scott Green Adams Baker Nelson Hill Mitchell Carter Roberts Turner Phillips Campbell Parker Evans Edwards Collins Stewart Brooks Reed Morgan'.split(' ')},
 VDV:{first:'Aleksandr Aleksey Andrey Anton Anatoliy Boris Vadim Valentin Valeriy Vasiliy Viktor Vitaliy Vladimir Vyacheslav Gennadiy Georgiy Grigoriy Denis Dmitriy Evgeniy Ivan Igor Ilya Kirill Konstantin Leonid Maksim Mikhail Nikolay Oleg Pavel Pyotr Roman Sergey Stanislav Semyon Yaroslav Yuriy Zakhar Artyom'.split(' '),last:'Ivanov Petrov Sidorov Smirnov Kuznetsov Popov Sokolov Lebedev Kozlov Novikov Morozov Volkov Solovyov Vasilyev Zaytsev Pavlov Semyonov Golubev Vinogradov Bogdanov Vorobyov Fyodorov Mikhailov Belyaev Tarasov Belov Komarov Orlov Kiselev Makarov Andreev Kovalyov Ilyin Gusev Titov Kuzmin Kudryavtsev Baranov Kalinin Frolov'.split(' ')}
};
const RANKS=Object.freeze({US:Object.freeze({PVT:'Private',PFC:'Private First Class',SPC:'Specialist',CPL:'Corporal',SGT:'Sergeant',SSG:'Staff Sergeant','1LT':'First Lieutenant',CW2:'Chief Warrant Officer 2'}),VDV:Object.freeze({RYAD:'Рядовой',EFR:'Ефрейтор',ML_SERZH:'Младший сержант',SERZH:'Сержант',ST_SERZH:'Старший сержант',LEYT:'Лейтенант',ST_LEYT:'Старший лейтенант'})});
function hash(s){let h=2166136261;for(let i=0;i<s.length;i++)h=Math.imul(h^s.charCodeAt(i),16777619)>>>0;h=Math.imul(h^(h>>>16),0x85ebca6b);h=Math.imul(h^(h>>>13),0xc2b2ae35);return (h^(h>>>16))>>>0;}
function rankFor(side,role,h){
 if(side==='US'){
  if(role==='Officer')return '1LT';if(['Pilot','Copilot'].includes(role))return 'CW2';if(role==='SL')return 'SSG';if(['TL','Lead','NCO','Commander'].includes(role))return 'SGT';if(['Gunner','Driver','Medic','Engineer','Crew chief','Radio','Observer','Marksman'].includes(role))return 'SPC';return h%3===0?'PVT':'PFC';
 }
 if(role==='Officer'||['Pilot','Copilot'].includes(role))return 'ST_LEYT';if(['SL','Commander','NCO'].includes(role))return 'ST_SERZH';if(['TL','Lead'].includes(role))return 'SERZH';if(['Gunner','Driver','Medic','Sapper','Crew chief','Radio','Observer','Marksman'].includes(role))return 'EFR';return 'RYAD';
}
function rankLabel(side,rank,nation){return nation?labelV2(nation,rank):RANKS[side]?.[rank];}
function validName(s){return typeof s==='string'&&s.length>=1&&s.length<=60&&s===s.trim()&&/^\p{L}+(?:[ '-]\p{L}+)*$/u.test(s);}
// Mutates only the caller's fresh manifest copy. Old manifests without identities
// are upgraded deterministically; explicitly provided identities are preserved.
function ensureIdentities(manifest){
 const p=manifest.personnel;if(p===undefined)return manifest;
 if(!p||!Array.isArray(p.people)||!Array.isArray(p.slots))throw Error('Invalid personnel manifest');
 const seed=p.identitySeed??1985,version=p.identityVersion??1;
 if(version===2)return ensureV2(manifest);
 if(!Number.isInteger(seed)||seed<0||seed>0xffffffff||version!==1)throw Error('Unsupported identity generator');
 p.identitySeed=seed;p.identityVersion=version;
 const slots=new Map(p.slots.map(s=>[s.id,s]));
 for(const d of p.people){
  if(!d||typeof d.id!=='string'||!Object.hasOwn(NAMES,d.side)||!Array.isArray(d.qualifications))throw Error('Invalid identity source');
  const fields=['firstName','lastName','rank'],count=fields.filter(k=>Object.hasOwn(d,k)).length;
  if(count===0){const base=seed+'|'+d.side+'|'+d.id+'|',n=NAMES[d.side];const role=slots.get(d.initialSlot)?.role??String(d.qualifications[0]??'').split(':').at(-1);
   d.firstName=n.first[hash(base+'first')%n.first.length];d.lastName=n.last[hash(base+'last')%n.last.length];d.rank=rankFor(d.side,role,hash(base+'rank'));
  }
  if(!validName(d.firstName)||!validName(d.lastName)||typeof d.rank!=='string'||!Object.hasOwn(RANKS[d.side],d.rank))throw Error('Invalid person identity '+d.id);
 }
 return manifest;
}
module.exports={ensureIdentities,rankLabel,RANKS};
