'use strict';
// I5b: tug-of-war capture of sectors and crates, field supply by truck, the AI's order cap.
const assert = require('node:assert/strict');
const { MatchEngine } = require('../engine/match_engine');
const { MAPS } = require('../engine/cli');
const { SharedAI } = require('../ai/ai_core');
const { USA_PROFILES } = require('../ai/profiles_usa');
const { COMPETENCES, PERSONALITIES } = require('../ai/personalities');

let passed = 0;
function test(name, fn) {
  fn();
  passed++;
  console.log('PASS ' + name);
}

const until = (eng, cond, steps = 80) => {
  for (let i = 0; i < steps && !cond(); i++) eng.step();
  return cond();
};

test('a sector is pulled over time; more men pull faster', () => {
  const timeTo = squadPick => {
    const eng = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', seed: 51, recordReplay: false });
    const squad = squadPick(eng.observe('US').ownUnits.filter(u => u.profile.canCapture && u.site === 'US:HOME'));
    eng.submitOrders('US', [{ type: 'move', unitId: squad.id, targetSite: 'wp-west-lz' }]);
    assert.ok(until(eng, () => eng.observe('US').ownUnits.find(u => u.id === squad.id).site === 'wp-west-lz'));
    const t0 = eng.ledger.view().second;
    const sec = () => eng.observe('US').conquer.sectors.find(s => s.site === 'wp-west-lz');
    assert.ok(until(eng, () => sec().owner === 'US'));
    return { s: eng.ledger.view().second - t0, men: squad.assigned };
  };
  const big = timeTo(l => l.sort((a, b) => b.assigned - a.assigned)[0]);
  const small = timeTo(l => l.sort((a, b) => a.assigned - b.assigned)[0]);
  assert.ok(big.men > small.men);
  assert.ok(big.s > 0 && big.s < small.s, `a bigger squad captures sooner (${big.s}s vs ${small.s}s)`);
});

test('a captured sector is first neutralized by the enemy, then turned', () => {
  const eng = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', seed: 52, recordReplay: false });
  const site = 'wp-west-lz';
  const sec = () => eng.observe('US').conquer.sectors.find(s => s.site === site);
  const us = eng.observe('US').ownUnits.find(u => u.profile.canCapture && u.site === 'US:HOME');
  eng.submitOrders('US', [{ type: 'move', unitId: us.id, targetSite: site }]);
  assert.ok(until(eng, () => sec().owner === 'US', 120));
  eng.submitOrders('US', [{ type: 'fire_mode', unitId: us.id, mode: 'cease' }, { type: 'move', unitId: us.id, targetSite: 'US:HOME' }]);
  const vdv = eng.observe('VDV').ownUnits.filter(u => u.profile.canCapture && u.site === 'VDV:HOME').sort((a, b) => b.assigned - a.assigned)[0];
  eng.submitOrders('VDV', [{ type: 'move', unitId: vdv.id, targetSite: site }]);
  const owners = new Set();
  assert.ok(until(eng, () => (owners.add(sec().owner), sec().owner === 'VDV'), 200));
  assert.ok(owners.has('neutral'), 'the bar passes through neutral on its way');
  assert.equal(sec().progress, -100);
});

test('a crate is loaded by its carrier over time and only then picked up', () => {
  const eng = new MatchEngine({ map: MAPS.waldpass, mode: 'extraction', seed: 53, recordReplay: false });
  const truck = eng.observe('US').ownUnits.find(u => u.profile.canExtract);
  const obj = eng.observe('US').extraction.objectives.find(o => o.site === 'wp-west-lz');
  eng.submitOrders('US', [{ type: 'move', unitId: truck.id, targetSite: obj.site }]);
  assert.ok(until(eng, () => eng.observe('US').ownUnits.find(u => u.id === truck.id).site === obj.site));
  const bar = () => eng.observe('US').extraction.objectives.find(o => o.id === obj.id).progress;
  assert.ok(bar() < 100);
  assert.equal(eng.submitOrders('US', [{ type: 'extract_pickup', carrierId: truck.id, objectiveId: obj.id }])[0].reason, 'LOADING');
  assert.ok(until(eng, () => bar() === 100, 20));
  assert.equal(eng.submitOrders('US', [{ type: 'extract_pickup', carrierId: truck.id, objectiveId: obj.id }])[0].ok, true);
});

test('field supply: a truck loads at its home depot and unloads fuel into itself', () => {
  const eng = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', seed: 54, recordReplay: false });
  const truck = eng.observe('US').ownUnits.find(u => u.cargoCap > 0 && u.profile.weapons.length === 0 && u.site === 'US:HOME');
  assert.ok(truck, 'a supply truck at home');
  const [ld] = eng.submitOrders('US', [{ type: 'supply_load', carrierId: truck.id, targetId: truck.id, amount: { A: 2, F: 2 } }]);
  assert.equal(ld.ok, true, JSON.stringify(ld));
  assert.ok(until(eng, () => eng.observe('US').ownUnits.find(u => u.id === truck.id).cargo?.F > 0 || eng.telemetry.resupplies.US > 0, 20));
  eng.submitOrders('US', [{ type: 'move', unitId: truck.id, targetSite: 'wp-west-lz' }]);
  assert.ok(until(eng, () => eng.observe('US').ownUnits.find(u => u.id === truck.id).site === 'wp-west-lz'));
  const before = eng.observe('US').ownUnits.find(u => u.id === truck.id).stock.F;
  const [ul] = eng.submitOrders('US', [{ type: 'supply_unload', carrierId: truck.id, targetId: truck.id, amount: { F: 1 } }]);
  assert.equal(ul.ok, true, JSON.stringify(ul));
  assert.ok(until(eng, () => eng.observe('US').ownUnits.find(u => u.id === truck.id).stock.F > before, 20));
});

test('the AI keeps within its competence\'s order cap, tactical orders included', () => {
  const eng = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', seed: 55, recordReplay: false });
  for (const [comp, pers] of [['novice', 'balanced'], ['standard', 'aggressive'], ['commander', 'aggressive']]) {
    const ai = new SharedAI({ side: 'US', profile: USA_PROFILES.mixed, competence: COMPETENCES[comp], personality: PERSONALITIES[pers], seed: 55 });
    const cap = COMPETENCES[comp].maxOrdersPerTick + PERSONALITIES[pers].orderCapDelta;
    for (let i = 0; i < 30; i++) {
      const o = ai.decide(eng.observe('US'));
      assert.ok(o.length <= cap, `${comp}: ${o.length} > ${cap}`);
      eng.step();
    }
  }
});

console.log(`\nALL ${passed} I5b BALANCE MECHANICS TESTS PASSED`);
