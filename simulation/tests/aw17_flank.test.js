'use strict';
// Etap 6 Waldpass: balance of the measured map and infantry flanking through waypoints.
const assert = require('node:assert/strict');
const waldpass = require('../design/maps/waldpass.json');
const { swapMapPositions } = require('../design/map_contract');
const { SURFACE_SPEED_PCT } = require('../engine/terrain_los');
const { MatchEngine } = require('../engine/match_engine');
const { SharedAI } = require('../ai/ai_core');

let n = 0;
function test(label, fn) {
  fn();
  n++;
  console.log('PASS ' + label);
}

test('Waldpass Extraction objectives split evenly between the two halves', () => {
  const half = waldpass.dimensions.widthM / 2;
  const objectives = waldpass.sites.filter(s => s.extractionObjectiveId);
  const west = objectives.filter(s => s.x < half - 50).length;
  const east = objectives.filter(s => s.x > half + 50).length;
  assert.equal(west, east, `west ${west} vs east ${east}`);
});

// Travel time in metres of road-equivalent: each route is slowed by its surface as the engine does.
function travel(map, from, { vehicleOnly = false } = {}) {
  const cost = new Map([[from, 0]]);
  const open = [from];
  while (open.length) {
    open.sort((a, b) => cost.get(a) - cost.get(b));
    const at = open.shift();
    for (const r of map.routes) {
      if (vehicleOnly && !r.vehiclePassable) continue;
      const next = r.from === at ? r.to : r.to === at ? r.from : null;
      if (!next) continue;
      const c = cost.get(at) + (r.distanceM * 100) / SURFACE_SPEED_PCT[r.surface];
      if (c < (cost.get(next) ?? Infinity)) {
        cost.set(next, c);
        open.push(next);
      }
    }
  }
  return cost;
}

test('Both spawns reach the south forest and their own staging area by vehicle within 10% of the same time', () => {
  const us = travel(waldpass, 'US:HOME', { vehicleOnly: true });
  const vdv = travel(waldpass, 'VDV:HOME', { vehicleOnly: true });
  for (const [a, b] of [[us.get('wp-south-forest'), vdv.get('wp-south-forest')],
                        [us.get('wp-west-staging'), vdv.get('wp-east-staging')]]) {
    assert(Math.abs(a - b) <= 0.1 * Math.min(a, b), `US ${Math.round(a)} vs VDV ${Math.round(b)}`);
  }
});

test('Move orders accept a waypoint and travel through it', () => {
  const match = new MatchEngine({ map: waldpass, mode: 'conquer', recordReplay: false });
  const squad = match.observe('US').ownUnits.find(u => u.kind === 'infantry' && u.type === 'us_rifle');
  const bad = match.submitOrders('US', [{ type: 'move', unitId: squad.id, targetSite: 'wp-pass-village', viaSite: 'nowhere' }]);
  assert.equal(bad[0].reason, 'INVALID_VIA_SITE');
  const [ok] = match.submitOrders('US', [{ type: 'move', unitId: squad.id, targetSite: 'wp-pass-village', viaSite: 'wp-riedweg-edge' }]);
  assert(ok.ok, JSON.stringify(ok));
  const via = waldpass.sites.find(s => s.id === 'wp-riedweg-edge');
  let visited = false;
  let closest = Infinity;
  for (let i = 0; i < 900 && !visited; i++) {
    match.step();
    const u = match.observe('US').ownUnits.find(x => x.id === squad.id);
    closest = Math.min(closest, Math.hypot(u.x - via.x, u.y - via.y));
    visited = closest <= 15;
  }
  assert(visited, `squad never passed the waypoint (closest ${Math.round(closest)} m)`);
});

function observation(map, side, enemyNearTarget) {
  const match = new MatchEngine({ map, mode: 'conquer', recordReplay: false });
  const obs = match.observe(side);
  const village = map.sites.find(s => s.id === 'wp-pass-village');
  return {
    ...obs,
    rp: 0,
    ownReserve: [],
    supportMissions: [],
    ownUnits: obs.ownUnits.filter(u => u.type.endsWith('_rifle')).slice(0, 1).map(u => ({ ...u, site: 'wp-pass-village' === u.site ? null : u.site })),
    visibleEnemies: enemyNearTarget ? [{ id: 'e1', side: side === 'US' ? 'VDV' : 'US', kind: 'infantry', site: village.id, x: village.x, y: village.y, elevationM: village.elevationM }] : []
  };
}

test('SharedAI flanks through a covered waypoint only when the target is watched', () => {
  for (const map of [waldpass, swapMapPositions(waldpass)]) {
    for (const side of ['US', 'VDV']) {
      let flanks = 0;
      let quiet = 0;
      for (let seed = 1; seed <= 20; seed++) {
        const ai = new SharedAI({ side, profile: { id: 't', buyWeights: {}, kindWeights: {} }, seed,
          personality: { id: 'p', aggression: 70, reserveBufferRp: 0, orderCapDelta: 0 } });
        const moves = ai.decide(observation(map, side, true)).filter(o => o.type === 'move');
        flanks += moves.filter(o => o.viaSite).length;
        const calm = new SharedAI({ side, profile: { id: 't', buyWeights: {}, kindWeights: {} }, seed });
        quiet += calm.decide(observation(map, side, false)).filter(o => o.viaSite).length;
      }
      assert(flanks >= 6, `${side}: only ${flanks} flanks in 20 watched advances`);
      assert.equal(quiet, 0, `${side}: flanked without a threat`);
    }
  }
});

console.log(`aw17_flank: ${n} tests passed`);
