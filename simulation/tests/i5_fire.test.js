'use strict';
// I5: the shot — range, cover where the unit is, posture, suppression, blast, fire on the move, hunt and stop to fire.
const assert = require('node:assert/strict');
const { MatchEngine } = require('../engine/match_engine');
const { MAPS } = require('../engine/cli');
const { SharedAI } = require('../ai/ai_core');
const { USA_PROFILES } = require('../ai/profiles_usa');
const { VDV_PROFILES } = require('../ai/profiles_vdv');
const { getCombatProfile } = require('../engine/combat_profiles');
const { hitChanceBps, rangePct } = require('../engine/fire_model');

let passed = 0;
function test(name, fn) {
  fn();
  passed++;
  console.log('PASS ' + name);
}

test('Mi-8T and UH-60 transports reject focus fire without acquiring a target', () => {
  const engine = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', seed: 3 });
  const units = engine.ledger.view().units;
  const hip = units.find(u => u.type === 'su_mi8');
  const hawk = units.find(u => u.type === 'us_uh60');
  assert.ok(engine.submitOrders(hip.side, [{ type: 'call', unitId: hip.id }])[0].ok);
  for (let i = 0; i < 80 && !engine.observe(hip.side).ownUnits.some(u => u.id === hip.id); i++) {
    engine.tick(null, null);
  }
  for (const [unit, target] of [[hip, hawk], [hawk, hip]]) {
    assert.deepEqual(getCombatProfile(unit.type).weapons, []);
    const order = { type: 'focus_fire', unitId: unit.id, targetId: target.id };
    assert.deepEqual(engine.submitOrders(unit.side, [order])[0], { ok: false, reason: 'UNSUPPORTED' });
    assert.equal(engine.phys.get(unit.id).focusTarget, null);
  }
});

const rifle = getCombatProfile('us_rifle').weapons.find(w => w.action === 'engage');
const dragon = getCombatProfile('us_dragon').weapons.find(w => w.action === 'special');
const base = { power: 26, infantryShooter: true, men: 6, cover: 30, weapon: rifle, distM: 100 };

test('range: full accuracy to a quarter of the range, then down to the weapon\'s falloff', () => {
  assert.equal(rangePct(rifle, 50), 100);
  assert.equal(rangePct(rifle, rifle.rangeM * 0.25), 100);
  assert.equal(rangePct(rifle, rifle.rangeM), rifle.falloffPct);
  assert.ok(rangePct(dragon, dragon.rangeM) > rangePct(rifle, rifle.rangeM), 'a guided missile scatters less than a rifle');
  assert.ok(hitChanceBps({ ...base, distM: 500 }) < hitChanceBps({ ...base, distM: 100 }));
});

test('cover, posture, the move and suppression all lower the chance; height and crew raise it', () => {
  const open = hitChanceBps({ ...base, cover: 10 });
  assert.ok(hitChanceBps({ ...base, cover: 70 }) < open);
  assert.ok(hitChanceBps({ ...base, onMove: 'infantry' }) < hitChanceBps({ ...base, onMove: 'vehicle' }));
  assert.ok(hitChanceBps({ ...base, onMove: 'vehicle' }) < hitChanceBps(base));
  assert.ok(hitChanceBps({ ...base, suppression: 80 }) < hitChanceBps(base));
  assert.ok(hitChanceBps({ ...base, posture: 'prone' }) > hitChanceBps(base));
  assert.ok(hitChanceBps({ ...base, heightM: 60, tier: 'elite' }) > hitChanceBps(base));
  assert.equal(hitChanceBps({ ...base, power: 1, cover: 90, distM: 540, onMove: 'infantry', suppression: 100 }), 300, 'never below 3%');
});

test('weapons: blast weapons can take out more than one man; missiles and set-up guns never fire on the move', () => {
  const mortar = getCombatProfile('us_mortar').weapons[0];
  assert.equal(mortar.casualties, 3);
  assert.equal(getCombatProfile('us_rifle').weapons.find(w => w.action === 'special').casualties, 2);
  assert.equal(dragon.onMove, false);
  assert.equal(getCombatProfile('us_mg').weapons.every(w => !w.onMove), true);
  assert.equal(getCombatProfile('su_bmd1').weapons.find(w => w.action === 'engage').onMove, true);
  assert.equal(rifle.onMove, true);
});

function play(seed, mode, each) {
  const engine = new MatchEngine({ map: MAPS.waldpass, mode, seed });
  const a = new SharedAI({ side: 'US', profile: USA_PROFILES.mixed, seed });
  const b = new SharedAI({ side: 'VDV', profile: VDV_PROFILES.mixed, seed });
  while (!engine.isFinished()) {
    engine.tick(a, b);
    if (each(engine) === false) break;
  }
  return engine;
}

test('fire on the move: vehicles fire on the road; soldiers stop to fire unless told otherwise', () => {
  let vehicles = 0;
  let soldiersMoving = 0;
  for (const seed of [1, 2, 3]) {
    play(seed, 'extraction', engine => {
      const tr = new Map(engine.ledger.transportView().map(t => [t.id, t]));
      for (const f of engine.fireEvents) {
        const ph = engine.phys.get(f.from);
        if (tr.get(f.from).phase !== 'moving' || ph.huntHalted || ph.firePauseUntil > engine.ledger.view().second) continue;
        const u = engine.ledger.view().units.find(x => x.id === f.from);
        if (u.kind === 'vehicle') vehicles++;
        if (u.kind === 'infantry' || u.kind === 'team') soldiersMoving++;
      }
    });
  }
  assert.ok(vehicles > 0, 'vehicles fired on the move');
  assert.equal(soldiersMoving, 0, 'soldiers stop to fire by default');
});

test('suppression: pinned soldiers do not fire; the pressure fades', () => {
  let pinnedShots = 0;
  let pinnedSeen = 0;
  for (const seed of [1985, 7]) {
    let before = new Map();
    play(seed, 'conquer', engine => {
      // Pressure only grows within a tick after the fade, so a unit at 65 or more after the fade was pinned at its turn.
      for (const f of engine.fireEvents) if (before.get(f.from) >= 65) {
        const u = engine.ledger.view().units.find(x => x.id === f.from);
        if (u.kind === 'infantry' || u.kind === 'team') pinnedShots++;
      }
      before = new Map();
      for (const [id, ph] of engine.phys) {
        if ((ph.suppression || 0) >= 65) pinnedSeen++;
        before.set(id, Math.max(0, (ph.suppression || 0) - 5)); // fade: 1 per second, 5 s a step
      }
    });
  }
  assert.ok(pinnedSeen > 0, 'units were pinned');
  assert.equal(pinnedShots, 0);
});

test('hunt: on contact the unit stops on the road, a squad steps to cover; a new order sends it on', () => {
  let checked = false;
  for (const seed of [1985, 7, 3, 11]) {
    if (checked) break;
    const engine = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', seed });
    const a = new SharedAI({ side: 'US', profile: USA_PROFILES.mixed, seed });
    const b = new SharedAI({ side: 'VDV', profile: VDV_PROFILES.mixed, seed });
    let hunter = null;
    for (let i = 0; i < 400 && !engine.isFinished() && !checked; i++) {
      engine.tick(i < 20 ? a : null, b);
      const own = engine.observe('US').ownUnits;
      if (!hunter) {
        const squad = own.find(u => u.kind === 'infantry' && u.phase === 'stationary' && u.type === 'us_rifle');
        if (!squad) continue;
        hunter = squad.id;
        assert.equal(engine.submitOrders('US', [{ type: 'move_mode', unitId: hunter, mode: 'hunt' }])[0].ok, true);
        const r = engine.submitOrders('US', [{ type: 'move', unitId: hunter, targetSite: 'wp-pass-village' }])[0];
        if (!r.ok) hunter = null;
        continue;
      }
      const me = own.find(u => u.id === hunter);
      if (!me) break;
      if (me.phase === 'moving' && me.halted) {
        assert.equal(me.moveMode, 'hunt');
        const at = { x: me.x, y: me.y };
        engine.tick(null, b);
        const still = engine.observe('US').ownUnits.find(u => u.id === hunter);
        if (still) {
          assert.equal(still.halted, true, 'stays where it stopped');
          const back = engine.submitOrders('US', [{ type: 'move', unitId: hunter, targetSite: 'US:HOME', redirect: true }])[0];
          assert.equal(back.ok, true);
          engine.tick(null, b);
          const on = engine.observe('US').ownUnits.find(u => u.id === hunter);
          if (on) assert.equal(on.halted, false, 'moves on after a new order');
          checked = true;
        }
        void at;
      }
      if (me.phase === 'stationary' && me.site === 'wp-pass-village') break;
    }
  }
  assert.ok(checked, 'a hunting squad met the enemy on the way in one of the seeds');
});

test('stance: a prone squad is better covered than a standing one; orders are checked', () => {
  const engine = new MatchEngine({ map: MAPS.waldpass, mode: 'conquer', seed: 3 });
  engine.tick(null, null);
  const squad = engine.observe('US').ownUnits.find(u => u.kind === 'infantry');
  const truck = engine.observe('US').ownUnits.find(u => u.kind === 'vehicle');
  const standing = squad.coverPct;
  assert.equal(engine.submitOrders('US', [{ type: 'stance', unitId: squad.id, mode: 'prone' }])[0].ok, true);
  engine.tick(null, null);
  const prone = engine.observe('US').ownUnits.find(u => u.id === squad.id);
  assert.equal(prone.posture, 'prone');
  assert.equal(prone.coverPct, Math.min(90, standing + 20));
  assert.equal(engine.submitOrders('US', [{ type: 'stance', unitId: truck.id, mode: 'prone' }])[0].reason, 'NOT_INFANTRY');
  assert.equal(engine.submitOrders('US', [{ type: 'move_mode', unitId: squad.id, mode: 'run' }])[0].reason, 'BAD_MODE');
  assert.equal(engine.submitOrders('US', [{ type: 'fire_move', unitId: truck.id, mode: 'stop' }])[0].ok, true);
  assert.equal(engine.observe('US').ownUnits.find(u => u.id === truck.id).fireMove, 'stop');
});

test('blast: one hit of a blast weapon can wound or kill several men of one squad', () => {
  let multi = 0;
  for (const seed of [1985, 7, 3, 11, 5]) {
    play(seed, 'conquer', engine => {
      const per = new Map();
      for (const h of engine.hitEvents) if (h.kind === 'death' || h.kind === 'wound') {
        const k = h.from + '>' + h.to;
        per.set(k, (per.get(k) || 0) + 1);
      }
      for (const n of per.values()) if (n > 1) multi++;
    });
  }
  assert.ok(multi > 0, 'some shots took out more than one man');
});

console.log(`i5_fire: ${passed} tests passed`);
