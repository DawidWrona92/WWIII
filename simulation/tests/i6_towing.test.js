'use strict';
// I6: a truck takes a gun in tow: one gun per vehicle, crew inside, the gun in sight, and set down behind the vehicle.
const assert = require('node:assert/strict');
const { MatchEngine } = require('../engine/match_engine');
const { getCombatProfile } = require('../engine/combat_profiles');
const { MAPS } = require('../engine/cli');

let passed = 0;
function test(name, fn) {
  fn();
  passed++;
  console.log('PASS ' + name);
}

function fresh() {
  const engine = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', scale: 'battalion', seed: 3 });
  const need = { US: ['us_m35', 'us_art'], VDV: ['su_gaz', 'su_btrd', 'vdv_d30', 'vdv_zu', 'vdv_mortar'] };
  // Called one after another as points allow; looked at every few seconds only (a full observation is slow).
  for (let i = 0; i < 1800; i++) {
    if (i % 15 === 0) {
      let missing = 0;
      for (const side of ['US', 'VDV']) {
        const v = engine.observe(side);
        for (const type of need[side].filter(t => !v.ownUnits.some(u => u.type === t))) {
          missing++;
          const spare = v.ownReserve.find(u => u.type === type);
          if (spare) engine.submitOrders(side, [{ type: 'call', unitId: spare.id }]);
        }
      }
      if (!missing) break;
    }
    engine.tick(null, null);
  }
  return engine;
}
const own = (engine, side, type) => engine.observe(side).ownUnits.find(u => u.type === type);
const order = (engine, side, o) => engine.submitOrders(side, [o])[0];

const engine = fresh();

test('truck hitches a howitzer, its crew takes the seats and the gun stays in sight', () => {
  const truck = own(engine, 'US', 'us_m35'), gun = own(engine, 'US', 'us_art');
  assert.ok(truck && gun);
  const res = order(engine, 'US', { type: 'board', carrierId: truck.id, passengerId: gun.id });
  assert.ok(res.ok, res.reason);
  const loaded = own(engine, 'US', 'us_m35');
  assert.equal(loaded.towing, 'us_art');
  assert.equal(loaded.occupancy.passengers, gun.assigned);
  assert.equal(own(engine, 'US', 'us_art').phase, 'aboard');
});

test('the gun travels with the truck and is set down behind it, on the same site', () => {
  const truck = own(engine, 'US', 'us_m35');
  const target = MAPS.waldpass.sites.find(s => s.id !== truck.site && s.id !== MAPS.waldpass.spawns.VDV.homeSite);
  const res = order(engine, 'US', { type: 'move', unitId: truck.id, targetSite: target.id });
  assert.ok(res.ok, res.reason);
  engine.tick(null, null);
  assert.equal(order(engine, 'US', { type: 'leave', carrierId: truck.id, passengerId: own(engine, 'US', 'us_art').id }).ok, false);
  for (let i = 0; i < 90 && own(engine, 'US', 'us_m35').site !== target.id; i++) for (let k = 0; k < 10; k++) engine.tick(null, null);
  const there = own(engine, 'US', 'us_m35');
  assert.equal(there.site, target.id);
  assert.ok(order(engine, 'US', { type: 'leave', carrierId: truck.id, passengerId: own(engine, 'US', 'us_art').id }).ok);
  const gun = own(engine, 'US', 'us_art'), empty = own(engine, 'US', 'us_m35');
  assert.equal(gun.site, target.id);
  assert.equal(empty.towing, undefined);
  assert.equal(empty.occupancy.passengers, 0);
  const gap = Math.hypot(gun.x - empty.x, gun.y - empty.y);
  assert.ok(gap > 6 && gap < 8, 'gap ' + gap);
});

test('a mortar team rides in a truck, with its weapon ready again after it gets out', () => {
  const truck = own(engine, 'VDV', 'su_gaz'), mortar = own(engine, 'VDV', 'vdv_mortar');
  assert.ok(truck && mortar);
  const res = order(engine, 'VDV', { type: 'board', carrierId: truck.id, passengerId: mortar.id });
  assert.ok(res.ok, res.reason);
  assert.equal(own(engine, 'VDV', 'su_gaz').towing, undefined);
  assert.equal(own(engine, 'VDV', 'su_gaz').occupancy.passengers, mortar.assigned);
  assert.ok(order(engine, 'VDV', { type: 'leave', carrierId: truck.id, passengerId: mortar.id }).ok);
  assert.equal(own(engine, 'VDV', 'vdv_mortar').phase, 'stationary');
});

test('one gun per vehicle, and only behind a vehicle with a hook', () => {
  const gaz = own(engine, 'VDV', 'su_gaz'), btr = own(engine, 'VDV', 'su_btrd');
  const d30 = own(engine, 'VDV', 'vdv_d30'), zu = own(engine, 'VDV', 'vdv_zu');
  assert.ok(gaz && btr && d30 && zu);
  assert.ok(order(engine, 'VDV', { type: 'board', carrierId: gaz.id, passengerId: d30.id }).ok);
  assert.equal(order(engine, 'VDV', { type: 'board', carrierId: gaz.id, passengerId: zu.id }).reason, 'ALREADY_TOWING');
  assert.ok(order(engine, 'VDV', { type: 'board', carrierId: btr.id, passengerId: zu.id }).ok);
  const squad = engine.observe('VDV').ownUnits.find(u => u.kind === 'infantry' && u.phase === 'stationary' && u.site === gaz.site && u.assigned <= 6);
  if (squad) assert.ok(order(engine, 'VDV', { type: 'board', carrierId: gaz.id, passengerId: squad.id }).ok);
  assert.ok(order(engine, 'VDV', { type: 'leave', carrierId: gaz.id, passengerId: d30.id }).ok);
  const other = engine.observe('VDV').ownUnits.find(u => u.kind === 'vehicle' && u.phase === 'stationary' && u.site === d30.site && !['su_gaz', 'su_btrd'].includes(u.type));
  if (other) assert.equal(order(engine, 'VDV', { type: 'board', carrierId: other.id, passengerId: d30.id }).reason, 'INVALID_PASSENGER');
});

test('a gun on the hook slows the vehicle down', () => {
  const pair = ['su_btrd', 'su_gaz'], start = pair.map(type => own(engine, 'VDV', type));
  assert.deepEqual(start.map(u => u.towing), ['vdv_zu', undefined]);
  assert.equal(start[0].site, start[1].site);
  const near = s => Math.hypot(s.x - start[0].x, s.y - start[0].y);
  const goal = MAPS.waldpass.sites.filter(s => s.id !== start[0].site && s.vehiclePassable).sort((a, b) => near(a) - near(b))[0];
  for (const u of start) assert.ok(order(engine, 'VDV', { type: 'move', unitId: u.id, targetSite: goal.id }).ok);
  const last = start.slice(), far = [0, 0];
  for (let i = 0; i < 10; i++) {
    engine.tick(null, null);
    pair.forEach((type, k) => {
      const now = own(engine, 'VDV', type);
      far[k] += Math.hypot(now.x - last[k].x, now.y - last[k].y);
      last[k] = now;
    });
  }
  const share = far[0] / getCombatProfile('su_btrd').speedMps / (far[1] / getCombatProfile('su_gaz').speedMps);
  assert.ok(share > 0.65 && share < 0.85, 'share ' + share);
  for (let i = 0; i < 90 && !own(engine, 'VDV', 'su_btrd').site; i++) for (let k = 0; k < 10; k++) engine.tick(null, null);
});

test('a destroyed tractor takes the gun with it and the match goes on', () => {
  const btr = own(engine, 'VDV', 'su_btrd'), zu = own(engine, 'VDV', 'vdv_zu');
  assert.equal(zu.phase, 'aboard');
  const u = engine.ledger.view().units.find(x => x.id === btr.id);
  const people = id => { const slots = new Set(engine.ledger.manifest().personnel.slots.filter(s => s.unit === id).map(s => s.id)); return engine.ledger.personnel().filter(p => p.status === 'assigned' && slots.has(p.slot)).map(p => ({ id: p.id, revision: p.revision, status: 'dead' })); };
  assert.ok(engine.ledger.event('VDV', btr.id, u.revision, 'loss', people(btr.id), { passengers: [{ id: zu.id, people: people(zu.id) }], patients: [], objectiveSite: btr.site }).ok);
  assert.ok(!engine.observe('VDV').ownUnits.some(x => x.id === zu.id || x.id === btr.id));
  for (let i = 0; i < 5; i++) engine.tick(null, null);
});

console.log(`I6 towing: ${passed} tests passed`);
