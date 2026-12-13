'use strict';
// Integration stage I2: the Godot bridge plays the same matches as Simulation Lab.
const assert = require('node:assert/strict');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const { MAPS } = require('../engine/cli');
const { verifyReplayDeterminism } = require('../lab/runner');

const BRIDGE = path.join(__dirname, '../tools/godot_bridge.js');
let n = 0;
function test(label, fn) {
  fn();
  n++;
  console.log('PASS ' + label);
}

// Runs a whole conversation through a real bridge process, as Godot does: one JSON line per request.
function converse(requests) {
  const input = requests.map((r, i) => JSON.stringify({ id: i + 1, ...r })).join('\n') + '\n';
  const out = spawnSync(process.execPath, [BRIDGE], { input, encoding: 'utf8', maxBuffer: 512 * 1024 * 1024 });
  assert.equal(out.status, 0, out.stderr);
  const replies = out.stdout.trim().split('\n').map(line => JSON.parse(line));
  replies.forEach((r, i) => assert.equal(r.id, i + 1));
  return replies;
}

for (const mode of ['conquer', 'extraction']) {
  test(`AI kontra AI (${mode}, seed 1985) through the bridge has the Simulation Lab replay hash`, () => {
    const lab = verifyReplayDeterminism({ map: MAPS.waldpass, mode, seed: 1985 });
    const steps = Array.from({ length: 6 }, () => ({ cmd: 'step', count: 100 }));
    const replies = converse([{ cmd: 'start', kind: 'ai_vs_ai', map: 'waldpass', mode, seed: 1985 }, ...steps, { cmd: 'hash' }]);
    replies.forEach(r => assert.ok(r.ok, r.error));
    const last = replies[replies.length - 1];
    assert.ok(replies[replies.length - 2].view.finished, 'match must be over after 600 steps');
    assert.equal(last.frames, lab.frames);
    assert.equal(last.replaySha256, lab.replaySha256);
    assert.equal(last.telemetrySha256, lab.telemetrySha256);
  });
}

test('Gra pojedyncza: the player sees own units and only spotted enemies, and orders go through MatchEngine', () => {
  const [hello, started] = converse([{ cmd: 'hello' }, { cmd: 'start', kind: 'single', side: 'VDV', map: 'waldpass', mode: 'conquer', seed: 7 }]);
  assert.equal(hello.protocol, 1);
  const obs = started.view.observe;
  assert.equal(obs.side, 'VDV');
  assert.ok(obs.ownUnits.every(u => u.side === 'VDV'));
  assert.ok(obs.visibleEnemies.every(u => u.side === 'US'));
  const reserve = obs.ownReserve.find(u => u.cost <= obs.rp && u.unlock <= obs.second);
  assert.ok(reserve, 'a reserve unit the player can afford');
  const replies = converse([
    { cmd: 'start', kind: 'single', side: 'VDV', map: 'waldpass', mode: 'conquer', seed: 7 },
    { cmd: 'orders', orders: [{ type: 'call', unitId: reserve.id }] },
    { cmd: 'step', count: 3 },
    { cmd: 'orders', orders: [{ type: 'move', unitId: 'no-such-unit', targetSite: 'wp-pass-village' }] }
  ]);
  assert.ok(replies[1].results[0].ok, JSON.stringify(replies[1].results[0]));
  assert.equal(replies[2].frames.length, 3);
  assert.equal(replies[3].results[0].ok, false);
});

test('Orders are refused in AI kontra AI, unknown commands are reported, not fatal', () => {
  const replies = converse([
    { cmd: 'view' },
    { cmd: 'start', kind: 'ai_vs_ai', map: 'waldpass', mode: 'conquer', seed: 3 },
    { cmd: 'orders', orders: [] },
    { cmd: 'teleport' },
    { cmd: 'step', count: 1 }
  ]);
  assert.equal(replies[0].ok, false);
  assert.equal(replies[2].ok, false);
  assert.equal(replies[3].ok, false);
  assert.ok(replies[4].ok);
});

test('Move order: route "fastest" follows roads, default is the shortest way, both drawn from observe.route', () => {
  const { MatchEngine } = require('../engine/match_engine');
  const { shortestPathSites } = require('../engine/terrain_los');
  const map = MAPS.waldpass;
  const shortest = shortestPathSites(map, 'wp-east-staging', 'wp-holzplatz', { vehicleOnly: true });
  const fastest = shortestPathSites(map, 'wp-east-staging', 'wp-holzplatz', { vehicleOnly: true, metric: 'time' });
  assert.notDeepEqual(shortest, fastest);
  const length = path => path.slice(1).reduce((sum, id, i) => sum + map.routes.find(r =>
    (r.from === path[i] && r.to === id) || (r.to === path[i] && r.from === id)).distanceM, 0);
  assert.ok(length(shortest) < length(fastest));
  const engine = new MatchEngine({ map, mode: 'conquer', seed: 5, recordReplay: false });
  const unit = engine.observe('US').ownUnits.find(u => u.kind === 'infantry' && u.phase === 'stationary');
  assert.ok(unit, 'a stationary US squad');
  assert.equal(engine.submitOrders('US', [{ type: 'move', unitId: unit.id, targetSite: 'wp-pass-village', route: 'sideways' }])[0].reason, 'BAD_ROUTE_CHOICE');
  assert.ok(engine.submitOrders('US', [{ type: 'move', unitId: unit.id, targetSite: 'wp-pass-village', route: 'fastest' }])[0].ok);
  const moving = engine.observe('US').ownUnits.find(u => u.id === unit.id);
  assert.equal(moving.route[0], unit.site);
  assert.equal(moving.route[moving.route.length - 1], 'wp-pass-village');
});

test('Player orders on the road (I3e): redirect turns back or carries on from where the unit is; retreat goes home', () => {
  const { MatchEngine } = require('../engine/match_engine');
  const engine = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', seed: 5, recordReplay: false });
  const unit = engine.observe('US').ownUnits.find(u => u.kind === 'infantry' && u.phase === 'stationary');
  const home = unit.site;
  assert.equal(engine.submitOrders('US', [{ type: 'retreat', unitId: unit.id }])[0].reason, 'ALREADY_HOME');
  assert.ok(engine.submitOrders('US', [{ type: 'move', unitId: unit.id, targetSite: 'wp-pass-village' }])[0].ok);
  for (let i = 0; i < 6; i++) engine.tick(null, null);
  const before = engine.observe('US').ownUnits.find(u => u.id === unit.id);
  assert.equal(before.phase, 'moving');
  // Without redirect (the AI's way) a moving unit still refuses a new move.
  assert.equal(engine.submitOrders('US', [{ type: 'move', unitId: unit.id, targetSite: home }])[0].reason, 'BUSY_MOVING');
  const turned = engine.submitOrders('US', [{ type: 'move', unitId: unit.id, targetSite: home, redirect: true }])[0];
  assert.ok(turned.ok, JSON.stringify(turned));
  const after = engine.observe('US').ownUnits.find(u => u.id === unit.id);
  assert.deepEqual([after.x, after.y], [before.x, before.y], 'the unit does not jump');
  assert.equal(after.route[after.route.length - 1], home);
  assert.equal(after.route[0], before.route[1], 'turned back: the edge is walked the other way');
  // Back on the way out, then retreat from the middle of the road.
  for (let i = 0; i < 40; i++) engine.tick(null, null);
  assert.ok(engine.submitOrders('US', [{ type: 'move', unitId: unit.id, targetSite: 'wp-pass-village' }])[0].ok);
  for (let i = 0; i < 6; i++) engine.tick(null, null);
  const retreat = engine.submitOrders('US', [{ type: 'retreat', unitId: unit.id }])[0];
  assert.ok(retreat.ok, JSON.stringify(retreat));
  for (let i = 0; i < 60; i++) engine.tick(null, null);
  const back = engine.observe('US').ownUnits.find(u => u.id === unit.id);
  assert.equal(back.phase, 'stationary');
  assert.equal(back.site, home);
});

test('Single-player bridge filters step hits by Fog of War', () => {
  const reqs = [{ cmd: 'start', kind: 'single', side: 'US', map: 'waldpass', mode: 'conquer', seed: 1985 }];
  for (let i = 0; i < 40; i++) reqs.push({ cmd: 'step', count: 1 });
  const replies = converse(reqs);
  replies.forEach(r => assert.ok(r.ok, r.error));
  let prevVisible = new Set([
    ...replies[0].view.observe.ownUnits,
    ...replies[0].view.observe.visibleEnemies
  ].map(u => u.id));
  for (let i = 1; i < replies.length; i++) {
    const obs = replies[i].view.observe;
    const nowVisible = new Set([...obs.ownUnits, ...obs.visibleEnemies].map(u => u.id));
    for (const h of replies[i].hits) {
      assert.ok(prevVisible.has(h.to) || nowVisible.has(h.to),
        `hit on hidden unit ${h.to} leaked at step ${i}`);
    }
    prevVisible = nowVisible;
  }
});

console.log(`i2_bridge: ${n} tests passed`);
