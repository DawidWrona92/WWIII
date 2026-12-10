'use strict';
// I5: the chance that one shot hits, in basis points (0..10000). One shot is one burst or volley of the whole unit.
//
//   power x headcount x cover factor x (100 + height + crew tier + posture) / 100
//   x range factor x on-the-move factor x own-suppression factor, kept within 3% .. 85%.
//
// - power: the weapon's value against the target's class (antiInfantry, antiLight, antiArmor, antiAir);
// - headcount (soldiers only): 75% + 25% x men / 6, counted up to 10 men;
// - cover factor: 100 - 0.6 x the target's cover (at least 30), cover from MatchEngine.#coverOf;
// - height: +1% per 15 m above the target (-10 .. +15); crew tier: +0 / 5 / 10 / 15; posture: crouch +5, prone +10;
// - range: 100% up to a quarter of the weapon's range, then down to the weapon's falloffPct at full range;
// - on the move: 35% for soldiers, 50% for vehicles; own suppression: -1% per 2 points.
const MIN_HIT_BPS = 300;
const MAX_HIT_BPS = 8500;
const TIER_ACC_BONUS_PCT = Object.freeze({ green: 0, trained: 5, veteran: 10, elite: 15, uncrewed: 0 });
const POSTURE_ACC_PCT = Object.freeze({ stand: 0, crouch: 5, prone: 10, moving: 0 });
const MOVING_ACCURACY_PCT = Object.freeze({ infantry: 35, vehicle: 50 });

function coverFactorPct(cover) {
  return Math.max(30, 100 - Math.floor(cover * 0.6));
}

function headcountPct(infantry, men) {
  return infantry ? 75 + Math.floor((25 * Math.min(men || 1, 10)) / 6) : 100;
}

function rangePct(weapon, distM) {
  const near = weapon.rangeM * 0.25;
  const far = Math.max(0, Math.min(1, (distM - near) / Math.max(1, weapon.rangeM - near)));
  return 100 - Math.round((100 - (weapon.falloffPct ?? 100)) * far);
}

function hitChanceBps({ power, infantryShooter = false, men = 1, cover = 0, heightM = 0, tier = 'green', posture = 'stand', weapon, distM, onMove = null, suppression = 0 }) {
  const elevBonus = Math.max(-10, Math.min(15, Math.floor(heightM / 15)));
  const effPower = Math.max(1, Math.floor((power * headcountPct(infantryShooter, men)) / 100));
  let bps = Math.floor((effPower * coverFactorPct(cover) * (100 + elevBonus + (TIER_ACC_BONUS_PCT[tier] || 0) + (POSTURE_ACC_PCT[posture] || 0))) / 100);
  const movePct = onMove ? MOVING_ACCURACY_PCT[onMove] : 100;
  const supPct = 100 - Math.floor(suppression / 2);
  bps = Math.floor((bps * rangePct(weapon, distM) * movePct * supPct) / 1000000);
  return Math.max(MIN_HIT_BPS, Math.min(MAX_HIT_BPS, bps));
}

module.exports = { hitChanceBps, rangePct, coverFactorPct, headcountPct, MOVING_ACCURACY_PCT, TIER_ACC_BONUS_PCT, POSTURE_ACC_PCT, MIN_HIT_BPS, MAX_HIT_BPS };
