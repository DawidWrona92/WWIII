'use strict';
// Integration stage I3f: sight zones from the baked visibility grid, standing places inside a site,
// own smoke (I3e) and fire discipline. The game draws exactly what these rules decide.
const assert = require('node:assert/strict');
const { MAPS } = require('../engine/cli');
const { MatchEngine } = require('../engine/match_engine');
const { VisibilityGrid, KIND } = require('../engine/visibility_grid');
const { getCombatProfile } = require('../engine/combat_profiles');

let n = 0;
function test(label, fn) {
  fn();
  n++;
  console.log('PASS ' + label);
}

const grid = VisibilityGrid.forMap(MAPS.waldpass);

// A building core cell on level ground and the cells straight across it, east and west, at the given distance.
function acrossBuilding(distanceM) {
  const d = grid.data;
  for (let i = 0; i < d.kind.length; i++) {
    if (d.kind[i] !== KIND.building) continue;
    const x = (i % d.columns + 0.5) * d.cellM;
    const y = (Math.floor(i / d.columns) + 0.5) * d.cellM;
    const west = { x: x - distanceM, y };
    const east = { x: x + distanceM, y };
    if (grid.kindAt(west.x, west.y) === KIND.open && grid.kindAt(east.x, east.y) === KIND.open
      && Math.abs(grid.groundM(west.x, west.y) - grid.groundM(east.x, east.y)) < 2
      && grid.groundM(x, y) - Math.min(grid.groundM(west.x, west.y), grid.groundM(east.x, east.y)) < 1) {
      return { house: { x, y }, west, east };
    }
  }
  throw Error('no free-standing building found');
}

test('Waldpass has a baked visibility grid; maps without one keep the coarse rules', () => {
  assert.ok(grid, 'waldpass.visibility.json');
  assert.equal(grid.data.columns * grid.data.rows, grid.data.kind.length);
  assert.equal(VisibilityGrid.forMap(MAPS['lab-conquer']), null);
  assert.equal(new MatchEngine({ map: MAPS['lab-conquer'], seed: 1, recordReplay: false }).vis, null);
});

test('A house hides what is behind it, even at 40 m; with nothing between, the same distance is clear', () => {
  const { west, east } = acrossBuilding(20);
  const blocked = grid.sightLine(west, east);
  assert.equal(blocked.visible, false);
  assert.equal(blocked.by, 'building');
  const beside = { x: west.x, y: west.y - 40 };
  if (grid.kindAt(beside.x, beside.y) === KIND.open) assert.equal(grid.sightLine(west, beside).visible, true);
});

test('Woods: a squad at the edge is seen, three cells of trees hide everything behind', () => {
  const d = grid.data;
  // Walk east from open ground into a wood until the trees are deep.
  let found = null;
  for (let row = 0; row < d.rows && !found; row += 3) {
    for (let col = 2; col < d.columns - 12 && !found; col++) {
      const at = c => d.kind[row * d.columns + c];
      if (at(col - 1) === KIND.open && at(col - 2) === KIND.open && [0, 1, 2, 3, 4, 5, 6, 7, 8].every(k => at(col + k) === KIND.forest)) {
        found = { row, col };
      }
    }
  }
  assert.ok(found, 'a wood edge');
  const y = (found.row + 0.5) * d.cellM;
  const eye = { x: (found.col - 1.5) * d.cellM, y };
  const edge = { x: (found.col + 0.5) * d.cellM, y };
  const deep = { x: (found.col + 8.5) * d.cellM, y };
  assert.equal(grid.sightLine(eye, edge).visible, true);
  const behind = grid.sightLine(eye, deep);
  assert.equal(behind.visible, false);
});

test('Concealment by cell: open ground is spotted at full vision, a building only at the last moment', () => {
  const rifle = getCombatProfile('us_rifle');
  const target = getCombatProfile('vdv_rifle');
  const { house, west } = acrossBuilding(20);
  const openRange = grid.detectionRangeM(west, rifle, west, target);
  assert.ok(openRange >= rifle.visionM * 0.85, `open ${openRange}`);
  const houseRange = grid.detectionRangeM(west, rifle, house, target);
  assert.ok(houseRange <= 70, `building ${houseRange}`);
  const fired = grid.detectionRangeM(west, rifle, house, target, { targetFired: true });
  assert.ok(fired > houseRange * 4, 'shooting gives the position away');
});

test('Units stand at real places inside the site: the AI takes cover, the player picks the spot', () => {
  const engine = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', seed: 5, recordReplay: false });
  const village = engine.map.sites.find(s => s.id === 'wp-pass-village');
  const squads = engine.observe('US').ownUnits.filter(u => u.kind === 'infantry' && u.phase === 'stationary').slice(0, 2);
  assert.equal(squads.length, 2);
  const spot = { x: village.x - 40, y: village.y + 30 };
  assert.ok(engine.submitOrders('US', [{ type: 'move', unitId: squads[0].id, targetSite: village.id, spot }])[0].ok);
  assert.ok(engine.submitOrders('US', [{ type: 'move', unitId: squads[1].id, targetSite: village.id }])[0].ok);
  for (let i = 0; i < 120; i++) engine.tick(null, null);
  const [a, b] = squads.map(s => engine.observe('US').ownUnits.find(u => u.id === s.id));
  assert.equal(a.phase, 'stationary');
  assert.deepEqual([a.x, a.y], [spot.x, spot.y], 'the player\'s spot');
  assert.equal(b.site, village.id);
  assert.ok(Math.hypot(b.x - village.x, b.y - village.y) <= village.radiusM, 'inside the site');
  assert.ok([KIND.buildingEdge, KIND.forest, KIND.foliage].includes(grid.kindAt(b.x, b.y)), 'the AI place hides the squad');
  // Same site, new spot: the squad walks over.
  const next = { x: village.x + 30, y: village.y - 20 };
  assert.ok(engine.submitOrders('US', [{ type: 'move', unitId: a.id, targetSite: village.id, spot: next }])[0].ok);
  for (let i = 0; i < 20; i++) engine.tick(null, null);
  const moved = engine.observe('US').ownUnits.find(u => u.id === a.id);
  assert.deepEqual([moved.x, moved.y], [next.x, next.y]);
});

test('Bridge: los and viewshed answer with the rules of the match', () => {
  const engine = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', seed: 5, recordReplay: false });
  const { west, east } = acrossBuilding(20);
  assert.equal(engine.lineOfSight(west, east).visible, false);
  const unit = engine.observe('US').ownUnits.find(u => u.kind === 'infantry');
  const shed = engine.viewshed('US', unit.id, west);
  assert.ok(shed.ok);
  const cells = Buffer.from(shed.cells, 'base64');
  assert.equal(cells.length, shed.columns * shed.rows);
  const cellOf = p => (Math.floor(p.y / shed.cellM) - shed.row0) * shed.columns + Math.floor(p.x / shed.cellM) - shed.col0;
  assert.equal(cells[cellOf(east)], 0, 'behind the house: out of sight');
  assert.equal(cells[cellOf(grid ? { x: west.x, y: west.y } : west)], 2, 'own cell, open: an enemy here is spotted');
  // Every visible cell agrees with lineOfSight.
  for (let i = 0; i < cells.length; i += 97) {
    const p = { x: (shed.col0 + (i % shed.columns) + 0.5) * shed.cellM, y: (shed.row0 + Math.floor(i / shed.columns) + 0.5) * shed.cellM };
    if (Math.hypot(p.x - west.x, p.y - west.y) > shed.radiusM) continue;
    assert.equal(cells[i] > 0, engine.lineOfSight(west, p).visible, `cell ${i}`);
  }
});

test('Own smoke (I3e): only units with a kit; grenades count down and reload', () => {
  const engine = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', seed: 5, recordReplay: false });
  const own = engine.observe('US').ownUnits;
  const rifle = own.find(u => u.type === 'us_rifle');
  assert.equal(rifle.smokeLeft, 2);
  const truck = own.find(u => !u.profile.smoke);
  if (truck) assert.equal(engine.submitOrders('US', [{ type: 'unit_smoke', unitId: truck.id, x: truck.x, y: truck.y }])[0].reason, 'NO_SMOKE_KIT');
  const first = engine.submitOrders('US', [{ type: 'unit_smoke', unitId: rifle.id, x: rifle.x + 200, y: rifle.y }])[0];
  assert.ok(first.ok, JSON.stringify(first));
  assert.ok(Math.hypot(first.cloud.x - rifle.x, first.cloud.y - rifle.y) <= 40 + 115 * 0.7 + 1, 'thrown, not fired');
  assert.equal(engine.submitOrders('US', [{ type: 'unit_smoke', unitId: rifle.id, x: rifle.x, y: rifle.y }])[0].reason, 'SMOKE_RELOADING');
  assert.equal(engine.observe('US').ownUnits.find(u => u.id === rifle.id).smokeLeft, 1);
  assert.equal(getCombatProfile('us_dragon').smoke, null);
  assert.equal(getCombatProfile('su_bmd1').smoke.kind, 'launcher');
  assert.equal(getCombatProfile('us_mortar').smoke.kind, 'shell');
});

test('Fire discipline: hold never fires, return fires only once found, free fires at sight', () => {
  const shotsBy = mode => {
    const engine = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', seed: 11, recordReplay: false });
    const { SharedAI } = require('../ai/ai_core');
    const { VDV_PROFILES } = require('../ai/profiles_vdv');
    const ai = new SharedAI({ side: 'VDV', profile: VDV_PROFILES.mixed, seed: 11 });
    const ids = engine.observe('US').ownUnits.filter(u => u.kind !== 'air').map(u => u.id);
    const orders = ids.map(id => ({ type: 'fire_mode', unitId: id, mode }));
    assert.ok(engine.submitOrders('US', orders).every(r => r.ok));
    for (const id of ids) engine.submitOrders('US', [{ type: 'move', unitId: id, targetSite: 'wp-pass-village' }]);
    let shots = 0;
    let unprovoked = 0;
    for (let i = 0; i < 260 && !engine.isFinished(); i++) {
      engine.tick(null, ai);
      for (const f of engine.fireEvents) {
        if (f.side !== 'US' || !ids.includes(f.from)) continue;
        shots++;
        const ph = engine.phys.get(f.from);
        if (!engine.spotted.VDV.has(f.from) && !(ph.underFireAt !== undefined && engine.ledger.view().second - ph.underFireAt <= 20)) unprovoked++;
      }
    }
    return { shots, unprovoked };
  };
  assert.equal(engine0FireMode(), 'free');
  assert.equal(shotsBy('hold').shots, 0);
  const ret = shotsBy('return');
  assert.equal(ret.unprovoked, 0, 'return fire never opens fire first');
  const free = shotsBy('free');
  assert.ok(free.shots > 0, 'free fire engages');
  assert.equal(new MatchEngine({ map: MAPS.waldpass, seed: 1, recordReplay: false }).submitOrders('US', [{ type: 'fire_mode', unitId: 'nope', mode: 'hold' }])[0].reason, 'NOT_ACTIVE');
});

test('I4: every soldier killed in the match comes with a death event naming his place in the squad', () => {
  const { SharedAI } = require('../ai/ai_core');
  const { USA_PROFILES } = require('../ai/profiles_usa');
  const { VDV_PROFILES } = require('../ai/profiles_vdv');
  for (const seed of [1985, 7]) {
    const engine = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', seed, recordReplay: true });
    const a = new SharedAI({ side: 'US', profile: USA_PROFILES.mixed, seed });
    const b = new SharedAI({ side: 'VDV', profile: VDV_PROFILES.mixed, seed });
    let dead = 0;
    while (!engine.isFinished()) {
      engine.tick(a, b);
      for (const h of engine.hitEvents) {
        if (h.kind === 'death') {
          dead++;
          assert.ok(h.member >= 0, 'member index');
        }
        if (h.kind === 'destroyed') dead += h.crewDead + h.passengersDead;
      }
    }
    assert.equal(dead, engine.ledger.personnel().filter(p => p.status === 'dead').length, `seed ${seed}`);
    assert.ok(engine.replay.every(f => !('hits' in f)), 'hits stay out of the replay');
  }
});

test('I4: a machine gun fires only once it has been set up (10 s still after the move)', () => {
  const { SharedAI } = require('../ai/ai_core');
  const { USA_PROFILES } = require('../ai/profiles_usa');
  const { VDV_PROFILES } = require('../ai/profiles_vdv');
  const { getCombatProfile } = require('../engine/combat_profiles');
  assert.equal(getCombatProfile('us_mg').weapons.every(w => w.setupS === 10), true);
  assert.equal(getCombatProfile('us_rifle').weapons.every(w => w.setupS === 0), true);
  let mgShots = 0;
  for (const seed of [1985, 7, 3]) {
    const engine = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', seed });
    const a = new SharedAI({ side: 'US', profile: USA_PROFILES.mixed, seed });
    const b = new SharedAI({ side: 'VDV', profile: VDV_PROFILES.mixed, seed });
    while (!engine.isFinished()) {
      engine.tick(a, b);
      const now = engine.ledger.view().second;
      for (const f of engine.fireEvents) {
        if (!/_mg:/.test(f.from)) continue;
        mgShots++;
        const ph = engine.phys.get(f.from);
        assert.ok(ph.stillSince != null && now - ph.stillSince >= 10, `${f.from} fired ${now - ph.stillSince} s after stopping`);
      }
    }
  }
  assert.ok(mgShots > 0, 'machine guns did fire');
});

function engine0FireMode() {
  const engine = new MatchEngine({ map: MAPS.waldpass, seed: 1, recordReplay: false });
  return engine.observe('US').ownUnits[0].fireMode;
}

console.log(`i3f_visibility: ${n} tests passed`);
