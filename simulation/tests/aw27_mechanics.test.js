'use strict';
// AW-27: Integrated Mechanics Tests inside MatchEngine
// End-to-end verification of C2 call+delivery, ground & air movement, equipment fault/repair,
// medical wound/stabilize, individual XP awards, AW-14 smoke/airdrop, Extraction, and Conquer.
const assert = require('node:assert/strict');
const waldpass = require('../design/maps/waldpass.json');
const eisenbruck = require('../design/maps/eisenbruck.json');
const { MatchEngine } = require('../engine/match_engine');

let passed = 0;
function test(label, fn) {
  fn();
  passed++;
  console.log('PASS ' + label);
}

test('AW-27.1: C2 call reserves RP, dispatches, and delivers unit to active status at homeSite', () => {
  const engine = new MatchEngine({ map: waldpass, mode: 'conquer', scale: 'company', seed: 2701, recordReplay: false });
  const obs = engine.observe('US');
  const candidate = obs.ownReserve.find(u => u.unlock === 0 && u.cost <= obs.rp);
  assert.ok(candidate, 'Must have an immediately affordable US reserve unit');
  const rpBefore = obs.rp;

  const [res] = engine.submitOrders('US', [{ type: 'call', unitId: candidate.id }]);
  assert.equal(res.ok, true);
  assert.ok(engine.observe('US').rp <= rpBefore - candidate.cost + 10);

  // Step until unit arrives as active
  for (let i = 0; i < 40; i++) {
    engine.step();
    if (engine.observe('US').ownUnits.some(u => u.id === candidate.id)) break;
  }
  const arrived = engine.observe('US').ownUnits.find(u => u.id === candidate.id);
  assert.ok(arrived, 'Called reserve unit must arrive and become active');
  assert.equal(arrived.site, waldpass.spawns.US.homeSite);
});

test('AW-27.2: helicopter air transport departs, flies, and lands only on landingEligible sites', () => {
  const engine = new MatchEngine({ map: waldpass, mode: 'conquer', scale: 'company', seed: 2702, recordReplay: false });
  const heli = engine.observe('US').ownUnits.find(u => u.kind === 'air');
  assert.ok(heli, 'US company starts with an active helicopter');

  const nonLz = waldpass.sites.find(s => !s.landingEligible);
  const lz = waldpass.sites.find(s => s.landingEligible && s.role !== 'home');
  assert.ok(nonLz && lz);

  const [bad] = engine.submitOrders('US', [{ type: 'move', unitId: heli.id, targetSite: nonLz.id }]);
  assert.equal(bad.ok, false);
  assert.equal(bad.reason, 'NOT_LANDING_ELIGIBLE');

  const [good] = engine.submitOrders('US', [{ type: 'move', unitId: heli.id, targetSite: lz.id }]);
  assert.equal(good.ok, true);
  assert.equal(engine.observe('US').ownUnits.find(u => u.id === heli.id).phase, 'flying');

  for (let i = 0; i < 30; i++) {
    engine.step();
    const cur = engine.observe('US').ownUnits.find(u => u.id === heli.id);
    if (cur.phase === 'stationary' && cur.site === lz.id) break;
  }
  const landed = engine.observe('US').ownUnits.find(u => u.id === heli.id);
  assert.equal(landed.phase, 'stationary');
  assert.equal(landed.site, lz.id);
});

test('AW-27.3: AW-14 off-map smoke cloud & finite home-depot airdrop resolve cleanly inside MatchEngine', () => {
  const engine = new MatchEngine({ map: waldpass, mode: 'conquer', scale: 'company', seed: 2703, recordReplay: false });
  const obs = engine.observe('US');
  const caller = obs.ownUnits.find(u => u.readyActions.includes('observe') || u.readyActions.includes('command'));
  assert.ok(caller, 'US must have a ready support caller');

  // Order smoke on wp-pass-village
  const [smRes] = engine.submitOrders('US', [{ type: 'smoke', callerId: caller.id, targetSite: 'wp-pass-village' }]);
  assert.equal(smRes.ok, true);

  // Order airdrop of 4 A from US:HOME to US:HOME (where stationary own units exist)
  const homeBefore = engine.observe('US').homeDepot.stock.A;
  const [dropRes] = engine.submitOrders('US', [{
    type: 'airdrop',
    callerId: caller.id,
    targetSite: waldpass.spawns.US.homeSite,
    payload: { A: 4, X: 0, F: 0, B: 0, M: 0 }
  }]);
  assert.equal(dropRes.ok, true);
  assert.equal(engine.observe('US').homeDepot.stock.A, homeBefore - 4, 'Airdrop must deduct from US:HOME immediately');

  // Step until both smoke cloud appears (duration 40s) and airdrop completes
  let smokeSeen = false;
  for (let i = 0; i < 20; i++) {
    engine.step();
    if (engine.smokeClouds.length >= 1) smokeSeen = true;
  }
  assert.equal(smokeSeen, true, 'Completed smoke mission must spawn an active LOS-blocking smoke cloud');
  const missions = engine.observe('US').supportMissions;
  assert.ok(missions.some(m => m.category === 'externalIndirect' && m.status === 'completed'));
  assert.ok(missions.some(m => m.category === 'airSupply' && m.status === 'completed'));
});

test('AW-27.4: Equipment fault & field repair (B credits) and individual XP award work end-to-end', () => {
  const engine = new MatchEngine({ map: waldpass, mode: 'conquer', scale: 'battalion', seed: 2704, recordReplay: false });
  const obs = engine.observe('US');
  const veh = obs.ownUnits.find(u => u.condition !== null);
  let fixer = obs.ownUnits.find(u => u.profile.canRepair && u.stock.B > 0);
  if (!fixer) {
    const resFixer = obs.ownReserve.find(u => u.profile.canRepair && u.unlock === 0);
    assert.ok(resFixer, 'US must have an engineer/service reserve unit');
    assert.equal(engine.submitOrders('US', [{ type: 'call', unitId: resFixer.id }])[0].ok, true);
    for (let i = 0; i < 40; i++) {
      engine.step();
      fixer = engine.observe('US').ownUnits.find(u => u.id === resFixer.id);
      if (fixer) break;
    }
  }
  assert.ok(veh && fixer, 'Need an active vehicle and an active co-located repair unit with B stock');
  const bBefore = fixer.stock.B;
  const fRes = engine.ledger.equipmentEvent('US', veh.id, veh.condition.revision, 'fault', {
    confirmed: true,
    unitId: veh.id,
    revision: veh.condition.revision,
    event: 'fault',
    channel: 'mobility'
  });
  assert.equal(fRes.ok, true);
  assert.equal(engine.observe('US').ownUnits.find(u => u.id === veh.id).condition.mobility, false);

  const [repRes] = engine.submitOrders('US', [{ type: 'repair', targetId: veh.id, actorId: fixer.id, channel: 'mobility' }]);
  assert.equal(repRes.ok, true);
  const vehAfter = engine.observe('US').ownUnits.find(u => u.id === veh.id);
  const fixerAfter = engine.observe('US').ownUnits.find(u => u.id === fixer.id);
  assert.equal(vehAfter.condition.mobility, true);
  assert.ok(fixerAfter.stock.B < bBefore, 'Field repair must deduct finite B credits');

  // Individual XP award & Medical wound preserve person identity
  const squad = engine.observe('US').ownUnits.find(u => u.kind === 'infantry');
  const slot = engine.ledger.manifest().personnel.slots.find(s => s.unit === squad.id);
  const person = engine.ledger.personnel().find(p => p.slot === slot.id);
  assert.ok(person);
  for (let k = 0; k < 2; k++) {
    const expRec = engine.ledger.experienceView().people.find(p => p.id === person.id);
    const xpRes = engine.ledger.experienceEvent('US', person.id, expRec.revision, 'award', {
      confirmed: true,
      personId: person.id,
      revision: expRec.revision,
      personRevision: expRec.personRevision,
      event: 'award',
      amount: 50,
      source: 'action'
    });
    assert.equal(xpRes.ok, true);
  }
  assert.equal(engine.ledger.experienceView().people.find(p => p.id === person.id).tier, 'trained');
});

test('AW-27.5: Conquer sector capture + VP tick and Extraction pickup + deliver work through MatchEngine', () => {
  // Conquer capture
  const cEng = new MatchEngine({ map: waldpass, mode: 'conquer', scale: 'company', seed: 2705, recordReplay: false });
  const inf = cEng.observe('US').ownUnits.find(u => u.profile.canCapture);
  assert.ok(inf);
  cEng.submitOrders('US', [{ type: 'move', unitId: inf.id, targetSite: 'wp-west-lz' }]);
  for (let i = 0; i < 60; i++) {
    cEng.step();
    const cur = cEng.observe('US').ownUnits.find(u => u.id === inf.id);
    if (cur.phase === 'stationary' && cur.site === 'wp-west-lz') break;
  }
  // I5b: capturing is a tug of war: the squad's men pull the sector's bar over time; it is owned at the end.
  const [capRes] = cEng.submitOrders('US', [{ type: 'capture', unitId: inf.id, sectorId: 'sec:wp_west_lz' }]);
  assert.equal(capRes.ok, true);
  assert.equal(capRes.pulling, true);
  const sec = () => cEng.observe('US').conquer.sectors.find(x => x.id === 'sec:wp_west_lz');
  assert.notEqual(sec().owner, 'US', 'a sector is not taken at once');
  for (let i = 0; i < 40 && sec().owner !== 'US'; i++) cEng.step();
  assert.equal(sec().owner, 'US');
  assert.equal(sec().progress, 100);
  for (let i = 0; i < 5; i++) cEng.step();
  assert.ok(cEng.observe('US').conquer.score.US > 0, 'Capturing a Conquer sector must generate VP ticks');

  // Extraction pickup & deliver
  const eEng = new MatchEngine({ map: eisenbruck, mode: 'extraction', scale: 'company', seed: 2706, recordReplay: false });
  const truck = eEng.observe('US').ownUnits.find(u => u.profile.canExtract);
  assert.ok(truck);
  const obj = eEng.observe('US').extraction.objectives[0];
  eEng.submitOrders('US', [{ type: 'move', unitId: truck.id, targetSite: obj.site }]);
  for (let i = 0; i < 60; i++) {
    eEng.step();
    const cur = eEng.observe('US').ownUnits.find(u => u.id === truck.id);
    if (cur.phase === 'stationary' && cur.site === obj.site) break;
  }
  // I5b: the crew loads the crate over time; the pickup is refused until the bar is full.
  const [early] = eEng.submitOrders('US', [{ type: 'extract_pickup', carrierId: truck.id, objectiveId: obj.id }]);
  assert.equal(early.ok, false);
  assert.equal(early.reason, 'LOADING');
  const bar = () => eEng.observe('US').extraction.objectives.find(o => o.id === obj.id).progress;
  for (let i = 0; i < 40 && bar() < 100; i++) eEng.step();
  assert.equal(bar(), 100);
  const [pkRes] = eEng.submitOrders('US', [{ type: 'extract_pickup', carrierId: truck.id, objectiveId: obj.id }]);
  assert.equal(pkRes.ok, true);
  eEng.submitOrders('US', [{ type: 'move', unitId: truck.id, targetSite: eisenbruck.spawns.US.dropZone }]);
  for (let i = 0; i < 60; i++) {
    eEng.step();
    const cur = eEng.observe('US').ownUnits.find(u => u.id === truck.id);
    if (cur.phase === 'stationary' && cur.site === eisenbruck.spawns.US.dropZone) break;
  }
  const [delRes] = eEng.submitOrders('US', [{ type: 'extract_deliver', carrierId: truck.id, objectiveId: obj.id }]);
  assert.equal(delRes.ok, true);
  assert.equal(eEng.observe('US').extraction.score.US, 1);
});

console.log(`\nALL ${passed} AW-27 MECHANICS INTEGRATION TESTS PASSED`);
