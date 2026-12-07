'use strict';
// Explicit, auditable combat & mobility profiles for all 50 AW-06 cards.
// Derived purely from card kind, roles, and AW-06 action contracts — zero hidden
// faction bonuses. Every firing action still checks LogisticsDomain.action() and
// spends finite A or X credits in VersionedStore.
const { cards } = require('../design/unit-catalog-aw06.json');

const ARMORED_IDS = new Set([
  'su_bmd1',
  'su_bmd1k',
  'su_btrd',
  'su_btrd_supply',
  'su_nona'
]);

const RECON_IDS = new Set([
  'us_scout',
  'vdv_scout',
  'us_sniper',
  'vdv_sniper',
  'us_oh58a',
  'su_uaz_recon'
]);

const ATGM_IDS = new Set(['us_dragon', 'us_tow', 'vdv_fagot']);
const GUNSHIP_IDS = new Set(['us_ah1s', 'su_mi24']);

function buildProfile(card) {
  const actions = new Set(card.actions.map(a => a.id));
  const armorClass =
    card.kind === 'air'
      ? 'air'
      : card.kind === 'vehicle'
        ? ARMORED_IDS.has(card.id)
          ? 'armored'
          : 'light'
        : 'infantry';

  const speedMps =
    card.kind === 'air'
      ? GUNSHIP_IDS.has(card.id)
        ? 55
        : 45
      : card.kind === 'vehicle'
        ? armorClass === 'armored'
          ? 12
          : 15
        : card.kind === 'towed'
          ? 1
          : card.kind === 'team'
            ? 3
            : 4;

  const visionM =
    RECON_IDS.has(card.id)
      ? 1100
      : card.kind === 'air'
        ? 950
        : actions.has('command')
          ? 750
          : card.kind === 'vehicle'
            ? 700
            : 600;

  const hullHp =
    armorClass === 'armored'
      ? 100
      : armorClass === 'air'
        ? GUNSHIP_IDS.has(card.id)
          ? 90
          : 70
        : armorClass === 'light'
          ? 55
          : 0; // Infantry durability is tracked per individual soldier in PersonnelDomain

  const weapons = [];
  if (actions.has('engage')) {
    if (GUNSHIP_IDS.has(card.id)) {
      weapons.push({ action: 'engage', rangeM: 1200, minRangeM: 100, cooldownS: 10, antiInfantry: 42, antiLight: 48, antiArmor: 28, antiAir: 20 });
    } else if (armorClass === 'armored') {
      weapons.push({ action: 'engage', rangeM: 950, minRangeM: 0, cooldownS: 10, antiInfantry: 38, antiLight: 45, antiArmor: 34, antiAir: 8 });
    } else if (card.id === 'us_sniper' || card.id === 'vdv_sniper') {
      weapons.push({ action: 'engage', rangeM: 900, minRangeM: 80, cooldownS: 10, antiInfantry: 40, antiLight: 12, antiArmor: 0, antiAir: 0 });
    } else {
      weapons.push({ action: 'engage', rangeM: 550, minRangeM: 0, cooldownS: 10, antiInfantry: 26, antiLight: 12, antiArmor: 4, antiAir: 4 });
    }
  }
  if (actions.has('support_fire')) {
    weapons.push({ action: 'support_fire', rangeM: 800, minRangeM: 0, cooldownS: 10, antiInfantry: 34, antiLight: 22, antiArmor: 6, antiAir: 14 });
  }
  if (actions.has('special')) {
    if (ATGM_IDS.has(card.id)) {
      weapons.push({ action: 'special', rangeM: 1300, minRangeM: 100, cooldownS: 15, antiInfantry: 12, antiLight: 60, antiArmor: 65, antiAir: 0 });
    } else if (GUNSHIP_IDS.has(card.id)) {
      weapons.push({ action: 'special', rangeM: 1400, minRangeM: 150, cooldownS: 15, antiInfantry: 26, antiLight: 65, antiArmor: 68, antiAir: 0 });
    } else if (armorClass === 'armored') {
      weapons.push({ action: 'special', rangeM: 1200, minRangeM: 100, cooldownS: 15, antiInfantry: 20, antiLight: 55, antiArmor: 58, antiAir: 0 });
    } else {
      weapons.push({ action: 'special', rangeM: 450, minRangeM: 0, cooldownS: 15, antiInfantry: 32, antiLight: 38, antiArmor: 34, antiAir: 0 });
    }
  }
  if (actions.has('indirect')) {
    weapons.push({ action: 'indirect', rangeM: 2200, minRangeM: 250, cooldownS: 20, antiInfantry: 36, antiLight: 28, antiArmor: 16, antiAir: 0, indirect: true });
  }
  if (actions.has('air_defense')) {
    weapons.push({ action: 'air_defense', rangeM: 1500, minRangeM: 0, cooldownS: 10, antiInfantry: 0, antiLight: 8, antiArmor: 0, antiAir: 62 });
  }

  return Object.freeze({
    id: card.id,
    faction: card.faction,
    kind: card.kind,
    armorClass,
    speedMps,
    visionM,
    hullHp,
    canCapture: actions.has('capture'),
    canExtract: actions.has('extract'),
    canObserve: actions.has('observe'),
    canCommand: actions.has('command'),
    canRepair: actions.has('repair'),
    canStabilize: actions.has('stabilize'),
    canDeliver: actions.has('deliver') || card.capacity.cargo > 0,
    passengerCap: card.capacity?.passengers || 0,
    weapons: Object.freeze(weapons.map(w => Object.freeze(w)))
  });
}

const COMBAT_PROFILES = new Map(cards.map(c => [c.id, buildProfile(c)]));

function getCombatProfile(cardId) {
  const p = COMBAT_PROFILES.get(cardId);
  if (!p) throw Error('Missing combat profile for ' + cardId);
  return p;
}

module.exports = { COMBAT_PROFILES, getCombatProfile };
