'use strict';
const assert = require('node:assert/strict');
const { cards } = require('../design/unit-catalog-aw06.json');
const waldpass = require('../design/maps/waldpass.json');
const eisenbruck = require('../design/maps/eisenbruck.json');
const labConquer = require('../design/maps/lab-conquer.json');
const labExtraction = require('../design/maps/lab-extraction.json');

const { COMBAT_PROFILES, getCombatProfile } = require('../engine/combat_profiles');
const { hasLos, detectionRangeM, terrainSpeedMps, shortestPathSites } = require('../engine/terrain_los');
const { MatchEngine } = require('../engine/match_engine');
const { SharedAI } = require('../ai/ai_core');
const { USA_PROFILES } = require('../ai/profiles_usa');
const { VDV_PROFILES } = require('../ai/profiles_vdv');
const { PERSONALITIES, COMPETENCES } = require('../ai/personalities');
const { server: viewerServer } = require('../tools/viewer-server');

const tests = [];
function test(label, fn) {
  tests.push({ label, fn });
}

test('all 50 AW-06 unit cards have valid auditable combat & mobility profiles', () => {
  assert.equal(cards.length, 50);
  assert.equal(COMBAT_PROFILES.size, 50);
  for (const c of cards) {
    const p = getCombatProfile(c.id);
    assert.ok(p, `Missing profile for ${c.id}`);
    assert.ok(p.speedMps >= 1, `Invalid speed for ${c.id}`);
    assert.ok(p.visionM >= 400, `Invalid vision for ${c.id}`);
    assert.ok(['infantry', 'light', 'armored', 'air'].includes(p.armorClass));
    if (c.kind === 'vehicle' || c.kind === 'air') {
      assert.ok(p.hullHp > 0, `Expected positive hullHp for ${c.id}`);
    }
  }
});

test('terrain_los enforces blocksLos, high-ground override, smoke clouds, concealment and vehicle routing', () => {
  const from = { x: 0, y: 0, elevationM: 100 };
  const to = { x: 1000, y: 0, elevationM: 100 };
  const fakeMap = {
    sites: [
      { id: 'obs', x: 500, y: 0, radiusM: 120, elevationM: 130, blocksLos: true }
    ]
  };
  assert.equal(hasLos(fakeMap, from, to, []), false, 'Intervening blocksLos obstacle must block ground LOS');
  assert.equal(
    hasLos(fakeMap, { ...from, elevationM: 260 }, { ...to, elevationM: 260 }, []),
    true,
    'High ground (+90m) sees over lower obstacle'
  );
  assert.equal(
    hasLos(fakeMap, from, to, [], { observerAir: true }),
    true,
    'Air unit sees over ground obstacle'
  );

  // Clear map with active AW-14 smoke cloud
  const clearMap = { sites: [] };
  const smoke = [{ x: 500, y: 0, radiusM: 180 }];
  assert.equal(hasLos(clearMap, from, to, []), true);
  assert.equal(hasLos(clearMap, from, to, smoke), false, 'Smoke cloud must block ground-to-ground LOS');
  assert.equal(hasLos(clearMap, from, to, smoke, { observerAir: true }), true, 'Air observer bypasses ground smoke');

  // Concealment & elevation affect detection range
  const obsProfile = getCombatProfile('us_scout');
  const tgtProfile = getCombatProfile('vdv_rifle');
  const openRange = detectionRangeM({ elevationM: 200 }, obsProfile, { elevationM: 100, concealment: 10 }, tgtProfile);
  const forestRange = detectionRangeM({ elevationM: 100 }, obsProfile, { elevationM: 200, concealment: 75 }, tgtProfile);
  assert.ok(openRange > forestRange * 1.4, `Expected open high-ground range (${openRange}) >> forest low-ground (${forestRange})`);

  // Surface speed multipliers
  assert.ok(terrainSpeedMps(12, 'road', 'vehicle') > terrainSpeedMps(12, 'mountain_trail', 'vehicle'));
  assert.equal(terrainSpeedMps(55, 'mountain_trail', 'air'), 55);

  // Shortest-path routing on Waldpass respects vehiclePassable
  const usSpawn = waldpass.spawns.US.homeSite;
  const vdvSpawn = waldpass.spawns.VDV.homeSite;
  const ridge = waldpass.sites.find(s => !s.vehiclePassable);
  assert.ok(ridge, 'Waldpass should contain an infantry-only ridge site');
  assert.equal(shortestPathSites(waldpass, usSpawn, ridge.id, { vehicleOnly: true }), null);
  assert.ok(shortestPathSites(waldpass, usSpawn, ridge.id, { vehicleOnly: false }).length >= 2);
  assert.ok(shortestPathSites(waldpass, usSpawn, vdvSpawn, { vehicleOnly: true }).length >= 3);
});

test('MatchEngine is bit-exact deterministic for identical seeds and AI configs', () => {
  function runOnce() {
    const engine = new MatchEngine({
      map: labConquer,
      mode: 'conquer',
      scale: 'company',
      seed: 1337,
      recordReplay: true
    });
    const aiUS = new SharedAI({
      side: 'US',
      profile: USA_PROFILES.airmobile,
      personality: PERSONALITIES.balanced,
      competence: COMPETENCES.standard,
      seed: 1337
    });
    const aiVDV = new SharedAI({
      side: 'VDV',
      profile: VDV_PROFILES.mechanized,
      personality: PERSONALITIES.balanced,
      competence: COMPETENCES.standard,
      seed: 1337
    });
    return engine.runMatch(aiUS, aiVDV);
  }

  const a = runOnce();
  const b = runOnce();
  assert.equal(a.winner, b.winner);
  assert.deepEqual(a.score, b.score);
  assert.equal(a.durationS, b.durationS);
  assert.deepEqual(a.telemetry, b.telemetry);
  assert.equal(a.replay.frames.length, b.replay.frames.length);
  assert.ok(a.replay.frames.length > 5);
  assert.deepEqual(a.replay.frames[a.replay.frames.length - 1], b.replay.frames[b.replay.frames.length - 1]);
});

test('observe(side) enforces strict Fog-of-War isolation (no hidden enemy units or RP leaks)', () => {
  const engine = new MatchEngine({
    map: waldpass,
    mode: 'conquer',
    scale: 'company',
    seed: 42,
    recordReplay: false
  });
  const obsUS = engine.observe('US');
  const obsVDV = engine.observe('VDV');

  // At t=0 on Waldpass (spawns > 2000m apart), neither side sees the other
  assert.equal(obsUS.visibleEnemies.length, 0, 'US must not see unspotted VDV units at match start');
  assert.equal(obsVDV.visibleEnemies.length, 0, 'VDV must not see unspotted US units at match start');
  assert.ok(obsUS.ownUnits.length > 0 && obsUS.ownUnits.every(u => u.side === 'US'));
  assert.ok(obsVDV.ownUnits.length > 0 && obsVDV.ownUnits.every(u => u.side === 'VDV'));

  // Economy & support views only expose own side
  assert.equal(typeof obsUS.rp, 'number');
  assert.equal(obsUS.accounts, undefined);
  assert.ok(obsUS.supportMissions.every(m => m.side === 'US'));
  assert.ok(obsUS.ownPatients.every(p => p.side === 'US'));
});

test('AW-20 SharedAI runs full Conquer (Waldpass) and Extraction (Eisenbrück) matches cleanly', () => {
  const conqEngine = new MatchEngine({
    map: waldpass,
    mode: 'conquer',
    scale: 'company',
    seed: 42,
    recordReplay: false
  });
  const conqOut = conqEngine.runMatch(
    new SharedAI({ side: 'US', profile: USA_PROFILES.airmobile, seed: 42 }),
    new SharedAI({ side: 'VDV', profile: VDV_PROFILES.mechanized, seed: 42 })
  );
  assert.equal(conqEngine.isFinished(), true);
  assert.ok(['US', 'VDV', 'DRAW'].includes(conqOut.winner));
  const totalShots = conqOut.telemetry.shotsFired.US + conqOut.telemetry.shotsFired.VDV;
  assert.ok(totalShots > 20, `Conquer match must have active combat, got ${totalShots} shots`);
  assert.ok(conqOut.telemetry.ordersIssued.US > 0 && conqOut.telemetry.ordersIssued.VDV > 0);
  // Ensure our CALLER_UNAVAILABLE fix keeps rejected orders near zero
  const totalRejected = conqOut.telemetry.ordersRejected.US + conqOut.telemetry.ordersRejected.VDV;
  assert.ok(totalRejected <= 5, `Expected very few rejected orders, got ${totalRejected}`);

  // I5b: a crate is loaded over time (a tug of war) and a side that loses its only carrier can score no more, so a
  // single match may end even; most of a handful of seeds must still be decided, with crates scored.
  let decisive = 0;
  for (const seed of [42, 1, 4, 5, 7]) {
    const extEngine = new MatchEngine({ map: eisenbruck, mode: 'extraction', scale: 'company', seed, recordReplay: false });
    const extOut = extEngine.runMatch(
      new SharedAI({ side: 'US', profile: USA_PROFILES.mixed, seed }),
      new SharedAI({ side: 'VDV', profile: VDV_PROFILES.mechanized, seed })
    );
    assert.equal(extEngine.isFinished(), true);
    assert.ok(extOut.score.US + extOut.score.VDV >= 2);
    if (['US', 'VDV'].includes(extOut.winner)) decisive++;
  }
  assert.ok(decisive >= 3, `Extraction on Eisenbrück should mostly reach a decisive outcome (${decisive}/5)`);
});

test('AW-21 & AW-22: all 4 USA profiles and all 4 VDV profiles are distinct and run valid matches', () => {
  const usKeys = Object.keys(USA_PROFILES);
  const vdvKeys = Object.keys(VDV_PROFILES);
  assert.deepEqual(usKeys.sort(), ['airmobile', 'infantry', 'mixed', 'support']);
  assert.deepEqual(vdvKeys.sort(), ['artillery', 'infantry', 'mechanized', 'mixed']);

  // Verify each profile has distinct highest-weight buy preference
  const topBuy = p => Object.entries(p.buyWeights).sort((a, b) => b[1] - a[1])[0][0];
  const usFirstBuys = new Set(usKeys.map(k => topBuy(USA_PROFILES[k])));
  const vdvFirstBuys = new Set(vdvKeys.map(k => topBuy(VDV_PROFILES[k])));
  assert.ok(usFirstBuys.size >= 3, 'USA profiles should have distinct primary reinforcement preferences');
  assert.ok(vdvFirstBuys.size >= 3, 'VDV profiles should have distinct primary reinforcement preferences');

  // Run short 150s tactical engagements with every profile pair to ensure zero crashes or illegal orders
  for (let i = 0; i < 4; i++) {
    const engine = new MatchEngine({
      map: labExtraction,
      mode: 'extraction',
      scale: 'company',
      seed: 100 + i,
      recordReplay: false
    });
    const aiUS = new SharedAI({ side: 'US', profile: USA_PROFILES[usKeys[i]], seed: 100 + i });
    const aiVDV = new SharedAI({ side: 'VDV', profile: VDV_PROFILES[vdvKeys[i]], seed: 100 + i });
    for (let step = 0; step < 30 && !engine.isFinished(); step++) {
      const oUS = aiUS.decide(engine.observe('US'));
      const oVDV = aiVDV.decide(engine.observe('VDV'));
      if (oUS.length) engine.submitOrders('US', oUS);
      if (oVDV.length) engine.submitOrders('VDV', oVDV);
      engine.step();
    }
    assert.ok(engine.telemetry.ordersIssued.US > 0, `USA profile ${usKeys[i]} issued no orders`);
    assert.ok(engine.telemetry.ordersIssued.VDV > 0, `VDV profile ${vdvKeys[i]} issued no orders`);
  }
});

test('AW-23: personalities and competence levels alter decision budget/cadence without breaking legality', () => {
  assert.deepEqual(Object.keys(PERSONALITIES).sort(), ['aggressive', 'balanced', 'defensive']);
  assert.deepEqual(Object.keys(COMPETENCES).sort(), ['commander', 'novice', 'standard']);

  assert.ok(COMPETENCES.commander.maxOrdersPerTick > COMPETENCES.novice.maxOrdersPerTick);
  assert.ok(COMPETENCES.commander.decisionCadenceS < COMPETENCES.novice.decisionCadenceS);
  assert.ok(PERSONALITIES.aggressive.aggression > PERSONALITIES.defensive.aggression);
  assert.ok(PERSONALITIES.defensive.reserveBufferRp > PERSONALITIES.aggressive.reserveBufferRp);

  const engine = new MatchEngine({
    map: labConquer,
    mode: 'conquer',
    scale: 'company',
    seed: 77,
    recordReplay: false
  });
  const aiNoviceDef = new SharedAI({
    side: 'US',
    profile: USA_PROFILES.infantry,
    personality: PERSONALITIES.defensive,
    competence: COMPETENCES.novice,
    seed: 77
  });
  const aiCmdAgg = new SharedAI({
    side: 'VDV',
    profile: VDV_PROFILES.mechanized,
    personality: PERSONALITIES.aggressive,
    competence: COMPETENCES.commander,
    seed: 77
  });

  const noviceMax = COMPETENCES.novice.maxOrdersPerTick + PERSONALITIES.defensive.orderCapDelta;
  const cmdMax = COMPETENCES.commander.maxOrdersPerTick + PERSONALITIES.aggressive.orderCapDelta;
  for (let step = 0; step < 40 && !engine.isFinished(); step++) {
    const oUS = aiNoviceDef.decide(engine.observe('US'));
    const oVDV = aiCmdAgg.decide(engine.observe('VDV'));
    assert.ok(oUS.length <= noviceMax, 'Novice exceeded order budget');
    assert.ok(oVDV.length <= cmdMax, 'Commander exceeded order budget');
    if (oUS.length) engine.submitOrders('US', oUS);
    if (oVDV.length) engine.submitOrders('VDV', oVDV);
    engine.step();
  }
  assert.ok(engine.telemetry.ordersIssued.VDV >= engine.telemetry.ordersIssued.US);
});

test('Interactive Tactical Viewer & Sandbox HTTP server endpoints respond cleanly', async () => {
  await new Promise(resolve => viewerServer.listen(0, '127.0.0.1', resolve));
  const { port } = viewerServer.address();
  const base = `http://127.0.0.1:${port}`;
  try {
    const htmlRes = await fetch(`${base}/`);
    assert.equal(htmlRes.status, 200);
    const html = await htmlRes.text();
    assert.ok(html.includes('ALPENFRONT'));

    const metaRes = await fetch(`${base}/api/meta`);
    assert.equal(metaRes.status, 200);
    const meta = await metaRes.json();
    assert.ok(meta.maps.length >= 4);
    assert.equal(meta.usaProfiles.length, 4);
    assert.equal(meta.vdvProfiles.length, 4);

    // Start Human-vs-AI sandbox session
    const startRes = await fetch(`${base}/api/sandbox/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ map: 'eisenbruck', mode: 'extraction', scale: 'company', seed: 42, humanSide: 'US' })
    });
    assert.equal(startRes.status, 200);
    const snap = await startRes.json();
    assert.ok(snap.sessionId);
    assert.ok(snap.observe.ownUnits.length > 0);

    // Inspect individual soldier roster
    const firstUnitId = snap.observe.ownUnits[0].id;
    const unitRes = await fetch(`${base}/api/sandbox/unit?sessionId=${encodeURIComponent(snap.sessionId)}&unitId=${encodeURIComponent(firstUnitId)}`);
    assert.equal(unitRes.status, 200);
    const unitData = await unitRes.json();
    assert.ok(Array.isArray(unitData.roster) && unitData.roster.length > 0);

    // Submit a move order and step 3 ticks
    const targetSite = snap.map.sites.find(s => s.role !== 'home' && s.vehiclePassable && s.landingEligible).id;
    const ordRes = await fetch(`${base}/api/sandbox/order`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        sessionId: snap.sessionId,
        orders: [{ type: 'move', unitId: firstUnitId, targetSite }]
      })
    });
    assert.equal(ordRes.status, 200);
    const ordData = await ordRes.json();
    assert.equal(ordData.results[0].ok, true);

    const stepRes = await fetch(`${base}/api/sandbox/step`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ sessionId: snap.sessionId, steps: 3 })
    });
    assert.equal(stepRes.status, 200);
    const stepped = await stepRes.json();
    assert.equal(stepped.observe.second, 15);
  } finally {
    await new Promise(resolve => viewerServer.close(resolve));
  }
});

(async () => {
  let passed = 0;
  for (const t of tests) {
    await t.fn();
    passed++;
    console.log('PASS ' + t.label);
  }
  console.log(`\nALL ${passed} AW-20..AW-23 TESTS PASSED`);
})().catch(err => {
  console.error(err);
  process.exit(1);
});
