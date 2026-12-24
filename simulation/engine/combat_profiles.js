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

// Machine-gun teams (I4): the M60 and the PKM fire from the bipod, lying down or resting on cover, not from the
// shoulder. After the team stops (or ends a walk inside a site) the gun needs this long to be set up before it fires.
const MG_IDS = new Set(['us_mg', 'vdv_mg']);
const MG_SETUP_S = 10;

// Own smoke (I3e): only units that carry it. Hand smoke grenades (M18, RDG-2) screen the squad itself; the BMD-1's
// 902V dischargers fire one salvo in front of the vehicle; mortars and guns (card action 'smoke', paid in X) fire
// smoke shells at a distance. Every other unit has none.
const HAND_SMOKE_IDS = new Set([
  'us_rifle', 'us_scout', 'us_assault', 'us_engineer', 'us_cmd',
  'vdv_rifle', 'vdv_scout', 'vdv_assault', 'vdv_engineer', 'vdv_cmd'
]);
const SMOKE_DISCHARGER_IDS = new Set(['su_bmd1', 'su_bmd1k']);

// Names of the weapons behind each action, for the range rings (the actions stay the rule; the name is the label).
const WEAPON_LABELS = {
  'us_rifle:engage': 'M16A1', 'us_rifle:special': 'M203',
  'us_scout:engage': 'M16A1', 'us_assault:engage': 'M16A1', 'us_assault:special': 'M72 LAW',
  'us_mg:engage': 'M60', 'us_mg:support_fire': 'M60', 'us_sniper:engage': 'M21',
  'us_dragon:engage': 'M16A1', 'us_dragon:special': 'M47 Dragon', 'us_tow:special': 'BGM-71 TOW', 'us_tow:engage': 'M16A1',
  'us_aa:air_defense': 'FIM-92 Stinger', 'us_mortar:indirect': 'M224 60 mm', 'us_art:indirect': 'M102 105 mm',
  'us_engineer:engage': 'M16A1', 'us_cmd:engage': 'M16A1',
  'vdv_rifle:engage': 'AKS-74', 'vdv_rifle:special': 'RPG-16', 'vdv_scout:engage': 'AKS-74',
  'vdv_assault:engage': 'AKS-74', 'vdv_assault:special': 'RPG-18', 'vdv_mg:engage': 'PKM', 'vdv_mg:support_fire': 'PKM',
  'vdv_sniper:engage': 'SWD', 'vdv_fagot:special': '9K111 Fagot', 'vdv_fagot:engage': 'AKS-74',
  'vdv_aa:air_defense': '9K34 Strela-3', 'vdv_mortar:indirect': '2B14 Podnos 82 mm', 'vdv_d30:indirect': 'D-30 122 mm',
  'vdv_zu:air_defense': 'ZU-23-2', 'vdv_engineer:engage': 'AKS-74', 'vdv_cmd:engage': 'AKS-74',
  'su_bmd1:engage': 'PKT', 'su_bmd1:special': '2A28 Grom / Malyutka', 'su_bmd1k:engage': 'PKT', 'su_bmd1k:special': '2A28 Grom',
  'su_btrd:engage': 'PKT'
};
const ACTION_LABELS = {
  engage: 'broń strzelecka', special: 'broń przeciwpancerna', support_fire: 'ogień wsparcia',
  indirect: 'ogień pośredni', air_defense: 'obrona przeciwlotnicza'
};
const GUNSHIP_IDS = new Set(['us_ah1s', 'su_mi24']);
// Shells big enough to leave a crater soldiers can use: its radius in metres. A 60 or 82 mm mortar bomb only scars the turf.
const CRATER_M = Object.freeze({ us_art: 2.6, vdv_d30: 2.9, su_nona: 2.9 });

// I5: how each weapon behaves beyond its bare numbers.
// - falloffPct: its accuracy at the far end of its range, against 100 at a quarter of the range and closer (rifles
//   scatter, a guided missile hardly; indirect fire is aimed at a point and does not fall off).
// - suppress: how hard a shot at a unit presses it down (hit or miss), see MatchEngine SUPPRESSION_*.
// - casualties: up to how many soldiers one hit can take out (grenades, shells and rockets have a blast).
// - onMove: fires on the move, at MOVING_ACCURACY_PCT (vehicles' mounted guns, soldiers' rifles; never a missile, a
//   mortar, a gun or a machine gun that has to be set up).
function weaponTraits(card, armorClass, w) {
  const atgm = ATGM_IDS.has(card.id) && w.action === 'special';
  const sniper = card.id === 'us_sniper' || card.id === 'vdv_sniper';
  const gunship = GUNSHIP_IDS.has(card.id);
  if (w.indirect) return { falloffPct: 100, suppress: 30, casualties: 3, onMove: false };
  if (w.action === 'air_defense') return { falloffPct: 80, suppress: 4, casualties: 1, onMove: false };
  if (atgm) return { falloffPct: 90, suppress: 6, casualties: 1, onMove: false };
  if (w.action === 'special') {
    if (gunship) return { falloffPct: 65, suppress: 22, casualties: 2, onMove: true };
    if (armorClass === 'armored') return { falloffPct: 60, suppress: 15, casualties: 2, onMove: false };
    return { falloffPct: 35, suppress: 12, casualties: 2, onMove: false };
  }
  if (w.action === 'support_fire') return { falloffPct: 50, suppress: 25, casualties: 1, onMove: false };
  if (sniper) return { falloffPct: 75, suppress: 6, casualties: 1, onMove: true };
  if (gunship) return { falloffPct: 60, suppress: 22, casualties: 2, onMove: true };
  if (armorClass === 'armored' || armorClass === 'light') return { falloffPct: 55, suppress: 18, casualties: 1, onMove: true };
  if (MG_IDS.has(card.id)) return { falloffPct: 50, suppress: 18, casualties: 1, onMove: false };
  return { falloffPct: 40, suppress: 10, casualties: 1, onMove: true };
}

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
            ? 5
            : 6;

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
    weapons.push({ action: 'indirect', rangeM: 2200, minRangeM: 250, cooldownS: 20, antiInfantry: 36, antiLight: 28, antiArmor: 16, antiAir: 0, indirect: true, craterM: CRATER_M[card.id] || 0 });
  }
  if (actions.has('air_defense')) {
    weapons.push({ action: 'air_defense', rangeM: 1500, minRangeM: 0, cooldownS: 10, antiInfantry: 0, antiLight: 8, antiArmor: 0, antiAir: 62 });
  }

  const smoke = actions.has('smoke')
    ? { kind: 'shell', reachM: 2200, minReachM: 250, radiusM: 120, durationS: 60, charges: null, cooldownS: 30 }
    : HAND_SMOKE_IDS.has(card.id)
      ? { kind: 'grenade', reachM: 40, minReachM: 0, radiusM: 35, durationS: 35, charges: 2, cooldownS: 20 }
      : SMOKE_DISCHARGER_IDS.has(card.id)
        ? { kind: 'launcher', reachM: 60, minReachM: 0, radiusM: 60, durationS: 30, charges: 1, cooldownS: 0 }
        : null;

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
    smoke: smoke ? Object.freeze(smoke) : null,
    weapons: Object.freeze(weapons.map(w => Object.freeze({ ...w, ...weaponTraits(card, armorClass, w), setupS: MG_IDS.has(card.id) ? MG_SETUP_S : 0, label: WEAPON_LABELS[card.id + ':' + w.action] || ACTION_LABELS[w.action] || w.action })))
  });
}

const COMBAT_PROFILES = new Map(cards.map(c => [c.id, buildProfile(c)]));

function getCombatProfile(cardId) {
  const p = COMBAT_PROFILES.get(cardId);
  if (!p) throw Error('Missing combat profile for ' + cardId);
  return p;
}

module.exports = { COMBAT_PROFILES, getCombatProfile };
