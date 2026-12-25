'use strict';
// The AI tows its guns to a quiet place and drives waiting weapon teams to the front (Conquer).
const assert = require('node:assert/strict');
const { MatchEngine } = require('../engine/match_engine');
const { MAPS } = require('../engine/cli');
const { SharedAI } = require('../ai/ai_core');
const { USA_PROFILES } = require('../ai/profiles_usa');
const { VDV_PROFILES } = require('../ai/profiles_vdv');

let passed = 0;
function test(name, fn) {
  fn();
  passed++;
  console.log('PASS ' + name);
}

// The gun is called by hand as soon as it can be and the AI buys nothing but a tractor; everything else is up to the AI of its side.
function tow(side, gunType, seed) {
  const engine = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', scale: 'reinforced', seed, recordReplay: false });
  const us = new SharedAI({ side: 'US', profile: USA_PROFILES.mixed, seed });
  const vdv = new SharedAI({ side: 'VDV', profile: VDV_PROFILES.mixed, seed });
  const ai = side === 'US' ? us : vdv;
  let gunHome = false;
  const decide = ai.decide.bind(ai);
  ai.decide = obs => decide(obs).filter(o => o.type !== 'call' || (gunHome && /_supply:/.test(o.unitId)));
  const home = engine.observe(side).map.spawns[side].homeSite;
  let hitched = 0;
  for (let i = 0; i < 1400; i++) {
    engine.tick(us, vdv);
    if (i % 5) continue;
    const v = engine.observe(side);
    const spare = v.ownReserve.find(u => u.type === gunType);
    const gun = v.ownUnits.find(u => u.type === gunType);
    if (!gun && spare && spare.unlock <= v.second && v.rp >= spare.cost) engine.submitOrders(side, [{ type: 'call', unitId: spare.id }]);
    gunHome = Boolean(gun && gun.site === home);
    if (gun && gun.phase === 'aboard') hitched = hitched || v.second;
    if (gun && gun.phase === 'stationary' && gun.site !== home) return { hitched, down: v.second, stats: ai.stats };
  }
  return { hitched, down: 0, stats: ai.stats };
}

const CASES = [['US', 'us_art', 5], ['VDV', 'vdv_zu', 3]];
for (const [side, gun, seed] of CASES) {
  test(`the ${side} AI tows ${gun} away from home and sets it down`, () => {
    const res = tow(side, gun, seed);
    assert.ok(res.hitched > 0, 'never hitched');
    assert.ok(res.down > res.hitched, 'never set down');
    assert.ok(res.stats.tows >= 1);
  });
}

console.log(`AI transport: ${passed} tests passed`);
