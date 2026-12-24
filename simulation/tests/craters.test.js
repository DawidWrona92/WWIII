'use strict';
// Craters: big shells leave holes that soldiers can use as cover.
const assert = require('node:assert/strict');
const { MatchEngine } = require('../engine/match_engine');
const { MAPS } = require('../engine/cli');
const { getCombatProfile } = require('../engine/combat_profiles');

let passed = 0;
function test(name, fn) {
  fn();
  passed++;
  console.log('PASS ' + name);
}

const make = (craters = [], seed = 3) => new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', seed, craters });
const openSpot = engine => {
  for (let x = 700; x < 1300; x += 8) for (let y = 300; y < 1000; y += 8) {
    if ([-8, 0, 8].every(d => engine.vis.kindAt(x + d, y) === 0 && engine.vis.kindAt(x, y + d) === 0)) return { x, y };
  }
};

test('only big shells leave a crater', () => {
  const craterOf = id => getCombatProfile(id).weapons.find(w => w.indirect).craterM;
  assert.ok(craterOf('us_art') > 2 && craterOf('vdv_d30') > 2);
  assert.equal(craterOf('us_mortar'), 0);
  assert.equal(craterOf('vdv_mortar'), 0);
});

test('a halted squad in a crater is better covered than in the open, on every side; two craters cover more; a vehicle gains nothing', () => {
  const spot = openSpot(make());
  const coverAt = (craters, type) => {
    const engine = make(craters);
    const unit = engine.observe('US').ownUnits.find(u => u.type === type || (!type && u.kind === 'infantry'));
    const ph = engine.phys.get(unit.id);
    ph.x = spot.x;
    ph.y = spot.y;
    ph.posture = 'prone';
    engine.sitesById.get(unit.site).cover = 10;
    ph.coverFacing = { x: 1, y: 0 };
    return engine.observe('US').ownUnits.find(u => u.id === unit.id).coverPct;
  };
  const at = (dx, dy) => ({ x: spot.x + dx, y: spot.y + dy, radiusM: 2.6 });
  assert.equal(coverAt([]), 30);
  assert.equal(coverAt([at(0, 0)]), 60);
  assert.equal(coverAt([at(-3, 0), at(3, 0)]), 70);
  assert.equal(coverAt([at(12, 0)]), 30, 'too far to lie in');
  const vehicle = make().observe('US').ownUnits.find(u => u.kind === 'vehicle').type;
  assert.equal(coverAt([at(0, 0)], vehicle), coverAt([], vehicle));
});

test('in a fight a squad lies down in the open and kneels in a crater', () => {
  const spot = openSpot(make());
  const postureAt = craters => {
    const engine = make(craters);
    const ph = engine.phys.get(engine.observe('US').ownUnits.find(u => u.type === 'us_rifle').id);
    Object.assign(ph, { ...spot, underFireAt: engine.ledger.view().second });
    engine.tick(null, null);
    return ph.posture;
  };
  assert.equal(postureAt([]), 'prone');
  assert.equal(postureAt([{ ...spot, radiusM: 2.6 }]), 'crouch');
});

test('craters are dug only in the open and in scrub, never on top of one another', () => {
  const engine = make();
  const spot = openSpot(engine);
  let wood;
  for (let x = 100; x < 1900 && !wood; x += 8) for (let y = 100; y < 1200 && !wood; y += 8) if (engine.vis.kindAt(x, y) === 2) wood = { x, y };
  const dug = make([{ ...spot, radiusM: 2.6 }, { x: spot.x + 2, y: spot.y, radiusM: 2.6 }, { ...wood, radiusM: 2.6 }, { x: -5, y: 10, radiusM: 2.6 }]).craters;
  assert.deepEqual(dug, [{ ...spot, radiusM: 2.6 }]);
});

test('a howitzer digs craters where its shells fall, the same with the same seed, and both sides see them', () => {
  const shell = () => {
    const engine = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', scale: 'reinforced', seed: 7, recordReplay: false });
    const gun = engine.ledger.view().units.find(u => u.type === 'us_art');
    const active = () => engine.observe('US').ownUnits.some(u => u.id === gun.id && u.phase === 'stationary');
    for (let i = 0; i < 250 && !active(); i++) {
      if (engine.ledger.view().second >= gun.unlock) engine.submitOrders('US', [{ type: 'call', unitId: gun.id }]);
      engine.tick(null, null);
    }
    assert.ok(active(), 'the howitzer is on the map');
    const spot = openSpot(engine);
    const target = engine.observe('VDV').ownUnits.find(u => u.kind === 'infantry');
    const scout = engine.observe('US').ownUnits.find(u => u.kind === 'infantry');
    engine.submitOrders('US', [{ type: 'fire_mode', unitId: scout.id, mode: 'hold' }]);
    engine.submitOrders('VDV', [{ type: 'fire_mode', unitId: target.id, mode: 'hold' }]);
    const at = engine.phys.get(gun.id);
    Object.assign(at, { x: spot.x - 700, y: spot.y });
    Object.assign(engine.phys.get(target.id), spot);
    Object.assign(engine.phys.get(scout.id), { x: spot.x + 30, y: spot.y });
    const falls = [];
    for (let i = 0; i < 60; i++) {
      engine.tick(null, null);
      for (const f of engine.fireEvents) if (f.from === gun.id) falls.push(f.fall);
    }
    assert.ok(falls.length >= 2, 'it fired');
    assert.ok(engine.craters.length > 0);
    for (const c of engine.craters) assert.ok(falls.some(f => f.x === c.x && f.y === c.y), 'a crater lies where a shell fell');
    assert.deepEqual(engine.observe('US').craters, engine.observe('VDV').craters);
    return engine.craters;
  };
  assert.deepEqual(shell(), shell());
});

console.log(`RESULT ${passed}/${passed}`);
