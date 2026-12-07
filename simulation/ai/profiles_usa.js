'use strict';
// AW-21: USA 101st Airborne doctrinal AI profiles (preference weights only; no cheats).
const USA_PROFILES = Object.freeze({
  airmobile: Object.freeze({
    id: 'airmobile',
    faction: 'USA',
    label: '101st Airmobile',
    preferredFunctions: ['air_infra', 'recon', 'vp'],
    smokeChanceBps: 2000,
    airdropChanceBps: 2500,
    kindWeights: { air: 45, infantry: 30, vehicle: 15, team: 15 },
    buyWeights: { us_uh60: 55, us_ah1s: 60, us_oh58a: 50, us_ch47c: 45, us_scout: 40, us_rifle: 35, us_m35: 25 }
  }),
  infantry: Object.freeze({
    id: 'infantry',
    faction: 'USA',
    label: '101st Light Infantry',
    preferredFunctions: ['vp', 'supply', 'recon'],
    smokeChanceBps: 2500,
    airdropChanceBps: 1800,
    kindWeights: { infantry: 50, team: 30, vehicle: 20, air: 15 },
    buyWeights: { us_rifle: 60, us_assault: 55, us_scout: 45, us_mg: 40, us_dragon: 40, us_medic: 35, us_m35: 30 }
  }),
  support: Object.freeze({
    id: 'support',
    faction: 'USA',
    label: '101st Fire & Logistics Support',
    preferredFunctions: ['supply', 'service', 'vp'],
    smokeChanceBps: 3000,
    airdropChanceBps: 3000,
    kindWeights: { team: 45, vehicle: 35, infantry: 25, air: 25 },
    buyWeights: { us_mortar: 55, us_art: 55, us_tow: 50, us_aa: 45, us_m35_service: 40, us_engineer: 40, us_m35: 35 }
  }),
  mixed: Object.freeze({
    id: 'mixed',
    faction: 'USA',
    label: '101st Combined Arms',
    preferredFunctions: ['vp', 'air_infra', 'supply'],
    smokeChanceBps: 2000,
    airdropChanceBps: 2000,
    kindWeights: { infantry: 35, air: 30, vehicle: 25, team: 25 },
    buyWeights: { us_rifle: 45, us_uh60: 40, us_ah1s: 45, us_m35: 35, us_tow: 40, us_scout: 35 }
  })
});

module.exports = { USA_PROFILES };
