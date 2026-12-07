'use strict';
// AW-22: USSR VDV doctrinal AI profiles (preference weights only; no cheats).
const VDV_PROFILES = Object.freeze({
  mechanized: Object.freeze({
    id: 'mechanized',
    faction: 'USSR',
    label: 'VDV Mechanized Assault',
    preferredFunctions: ['service', 'vp', 'supply'],
    smokeChanceBps: 2000,
    airdropChanceBps: 1500,
    kindWeights: { vehicle: 50, infantry: 30, team: 15, air: 20 },
    buyWeights: { su_bmd1: 65, su_btrd: 55, su_bmd1k: 50, su_gaz: 40, su_btrd_supply: 40, vdv_assault: 45, vdv_rifle: 40 }
  }),
  infantry: Object.freeze({
    id: 'infantry',
    faction: 'USSR',
    label: 'VDV Desantniki Infantry',
    preferredFunctions: ['vp', 'recon', 'supply'],
    smokeChanceBps: 2500,
    airdropChanceBps: 1500,
    kindWeights: { infantry: 50, team: 30, vehicle: 25, air: 10 },
    buyWeights: { vdv_rifle: 60, vdv_assault: 55, vdv_scout: 45, vdv_mg: 40, vdv_fagot: 40, vdv_medic: 35, su_gaz: 35 }
  }),
  artillery: Object.freeze({
    id: 'artillery',
    faction: 'USSR',
    label: 'VDV Organic Fire Support',
    preferredFunctions: ['supply', 'recon', 'vp'],
    smokeChanceBps: 3000,
    airdropChanceBps: 2000,
    kindWeights: { team: 45, vehicle: 35, infantry: 25, air: 20 },
    buyWeights: { vdv_mortar: 55, vdv_d30: 55, vdv_zu: 50, vdv_fagot: 45, su_nona: 60, vdv_scout: 45, su_gaz: 35 }
  }),
  mixed: Object.freeze({
    id: 'mixed',
    faction: 'USSR',
    label: 'VDV Combined Arms',
    preferredFunctions: ['vp', 'service', 'supply'],
    smokeChanceBps: 2000,
    airdropChanceBps: 1500,
    kindWeights: { vehicle: 35, infantry: 35, team: 25, air: 20 },
    buyWeights: { su_bmd1: 50, vdv_rifle: 45, su_mi24: 45, su_gaz: 35, vdv_fagot: 40, vdv_aa: 35 }
  })
});

module.exports = { VDV_PROFILES };
