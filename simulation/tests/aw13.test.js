'use strict';
const assert = require('node:assert/strict');
const { FormationLedger } = require('../core/formation_ledger');
const { compileExperience } = require('../design/compile-aw13');

const results = ['company', 'reinforced', 'battalion'].flatMap(scale =>
  ['conquer', 'extraction'].map(mode => ({ scale, mode, ...compileExperience(scale, mode) }))
);
const m = results.find(r => r.scale === 'battalion' && r.mode === 'conquer').manifest;
const companyManifest = results.find(r => r.scale === 'company' && r.mode === 'conquer').manifest;
const fresh = (manifest = companyManifest) => new FormationLedger(manifest);

const uView = (l, id) => l.view().units.find(u => u.id === id);
const pView = (l, id) => l.personnel().find(p => p.id === id);
const tView = (l, id) => l.transportView().find(u => u.id === id);
const logView = (l, id) => l.logisticsView().units.find(u => u.id === id);
const medView = (l, id) => l.medicalView().patients.find(p => p.id === id);
const expPerson = (l, id) => l.experienceView().people.find(p => p.id === id);
const expUnit = (l, id) => l.experienceView().units.find(u => u.id === id);
const findActive = (l, type) => l.view().units.find(u => u.type === type && u.status === 'active').id;
const members = (l, unitId) =>
  l.personnel().filter(
    p => p.status === 'assigned' && l.manifest().personnel.slots.some(s => s.id === p.slot && s.unit === unitId)
  );

function reject(l, fn, reason) {
  const before = l.snapshot();
  const r = fn();
  assert(!r.ok);
  if (reason) assert.equal(r.reason, reason);
  assert.deepEqual(l.snapshot(), before);
}

function tr(l, id, event, args = {}) {
  const x = tView(l, id);
  return l.transportEvent(x.side, id, x.revision, event, {
    confirmed: true,
    unitId: id,
    revision: x.revision,
    event,
    ...args
  });
}

function place(l, id, site = 'game-a') {
  assert(tr(l, id, 'place', { site }).ok);
}

function award(l, id, amount, source = 'action', overrides = {}) {
  const x = expPerson(l, id);
  return l.experienceEvent(x.side, id, x.revision, 'award', {
    confirmed: true,
    personId: id,
    revision: x.revision,
    personRevision: x.personRevision,
    event: 'award',
    amount,
    source,
    ...overrides
  });
}

function pe(l, id, event, args = {}) {
  const x = pView(l, id);
  return l.personEvent(x.side, id, x.revision, event, args);
}

function arrive(l, type) {
  const u = l.view().units.find(x => x.type === type && x.status === 'reserve');
  assert(u, type);
  if (u.unlock > l.view().second) l.advance(u.unlock);
  const a = l.call(u.side, u.id, u.revision, u.side === 'US' ? 'HOME_US' : 'HOME_VDV');
  assert(a.ok, a.reason);
  const ack = event => ({
    confirmed: true,
    unitId: u.id,
    kitRevision: a.revision,
    event,
    target: a.route.target,
    epoch: a.route.epoch,
    revision: a.route.revision
  });
  assert(l.event(u.side, u.id, a.revision, 'dispatch', undefined, ack('dispatch')).ok);
  l.advance(l.view().second + u.travel);
  assert(l.event(u.side, u.id, a.revision, 'arrival', undefined, ack('arrival')).ok);
  return u.id;
}

let n = 0;
function test(label, fn) {
  fn();
  n++;
  console.log('PASS ' + label);
}

test('all six manifests compile with zero initial XP and unchanged finite rosters', () => {
  for (const r of results) {
    assert.equal(r.combatReady, false);
    const l = new FormationLedger(r.manifest);
    const ev = l.experienceView();
    assert.equal(ev.people.length, r.manifest.personnel.people.length);
    assert(ev.people.every(p => p.xp === 0 && p.tier === 'green' && p.awards === 0));
    assert.equal(ev.casualties.US.dead, 0);
    assert.equal(ev.casualties.VDV.dead, 0);
  }
});

test('XP award advances tiers deterministically and caps at maxXp', () => {
  const l = fresh();
  const unit = findActive(l, 'us_rifle');
  place(l, unit);
  const soldier = members(l, unit)[0].id;

  assert(award(l, soldier, 100, 'action').ok);
  assert.equal(expPerson(l, soldier).xp, 100);
  assert.equal(expPerson(l, soldier).tier, 'trained');
  assert.equal(expPerson(l, soldier).awards, 1);

  assert(award(l, soldier, 100, 'objective').ok);
  assert(award(l, soldier, 100, 'survival').ok);
  assert.equal(expPerson(l, soldier).xp, 300);
  assert.equal(expPerson(l, soldier).tier, 'veteran');

  for (let i = 0; i < 3; i++) assert(award(l, soldier, 100, 'support').ok);
  assert.equal(expPerson(l, soldier).xp, 600);
  assert.equal(expPerson(l, soldier).tier, 'elite');

  for (let i = 0; i < 4; i++) assert(award(l, soldier, 100, 'action').ok);
  assert.equal(expPerson(l, soldier).xp, 1000);
  reject(l, () => award(l, soldier, 10, 'action'), 'AT_MAX_XP');
});

test('legacy direct xp event and awards to unplaced/non-assigned personnel are rejected', () => {
  const l = fresh();
  const unit = findActive(l, 'us_rifle');
  const soldier = members(l, unit)[0].id;
  const reserve = l.personnel().find(p => p.side === 'US' && p.status === 'available').id;

  reject(l, () => pe(l, soldier, 'xp', { amount: 25 }), 'USE_EXPERIENCE_EVENT');
  reject(l, () => award(l, soldier, 50, 'action'), 'UNIT_UNPLACED');
  reject(l, () => award(l, reserve, 50, 'action'), 'NOT_ASSIGNED');

  place(l, unit);
  assert(pe(l, soldier, 'wound').ok);
  reject(l, () => award(l, soldier, 50, 'action'), 'NOT_ASSIGNED');
  assert(pe(l, soldier, 'death').ok);
  reject(l, () => award(l, soldier, 50, 'action'), 'NOT_ASSIGNED');
});

test('death permanently removes soldier XP from unit; green replacement lowers crew meanXp', () => {
  const l = fresh();
  const truck = findActive(l, 'us_m35');
  place(l, truck);
  const crew = members(l, truck);
  const driver = crew.find(p => p.qualifications.includes('vehicle:Driver'));
  const assistant = crew.find(p => p.id !== driver.id);

  for (let i = 0; i < 6; i++) assert(award(l, driver.id, 100, 'action').ok);
  assert.equal(expUnit(l, truck).meanXp, 300);
  assert.equal(expUnit(l, truck).tier, 'veteran');

  const driverSlot = driver.slot;
  assert(pe(l, driver.id, 'death').ok);
  assert.equal(expUnit(l, truck).assigned, 1);
  assert.equal(expUnit(l, truck).vacancies, 1);
  assert.equal(expUnit(l, truck).meanXp, 0);
  assert.equal(expUnit(l, truck).tier, 'green');
  assert.equal(expUnit(l, truck).missingRoles.Driver, 1);
  assert.equal(l.experienceView().casualties.US.dead, 1);
  assert.equal(l.experienceView().casualties.US.deadXp, 600);
  assert.equal(expPerson(l, driver.id).xp, 600);
  assert.equal(expPerson(l, driver.id).tier, 'elite');

  const reserveDriver = l.personnel().find(
    p => p.side === 'US' && p.status === 'available' && p.qualifications.includes('vehicle:Driver')
  );
  assert(reserveDriver);
  assert(pe(l, reserveDriver.id, 'reinforce', { slot: driverSlot }).ok);
  l.advance(l.view().second + l.manifest().personnel.travel);
  assert(pe(l, reserveDriver.id, 'arrival').ok);

  assert.equal(expUnit(l, truck).assigned, 2);
  assert.equal(expUnit(l, truck).vacancies, 0);
  assert.deepEqual(expUnit(l, truck).missingRoles, {});
  assert.equal(expUnit(l, truck).meanXp, 0);
  assert.equal(expUnit(l, truck).tier, 'green');
  assert.equal(pView(l, assistant.id).xp, 0);
});

test('veteran recovery via AW-12 preserves exact XP, tier and awards upon return to duty', () => {
  const l = fresh();
  const rifle = findActive(l, 'us_rifle');
  const aid = l.view().units.find(u => u.type === 'us_medic' && u.status === 'active')?.id || arrive(l, 'us_medic');
  place(l, rifle, 'US:HOME');
  place(l, aid, 'US:HOME');

  const vet = members(l, rifle)[0];
  const slot = vet.slot;
  for (let i = 0; i < 4; i++) assert(award(l, vet.id, 100, 'objective').ok);
  assert.equal(expPerson(l, vet.id).xp, 400);
  assert.equal(expPerson(l, vet.id).tier, 'veteran');

  assert(pe(l, vet.id, 'wound').ok);
  const medEv = (event, extra = {}) => {
    const x = medView(l, vet.id);
    return l.medicalEvent('US', vet.id, x.revision, event, {
      confirmed: true,
      personId: vet.id,
      personRevision: x.personRevision,
      revision: x.revision,
      event,
      ...extra
    });
  };
  assert(medEv('stabilize', { actor: aid, actorRevision: logView(l, aid).revision }).ok);
  const home = l.logisticsView().depots.find(d => d.id === 'US:HOME');
  assert(medEv('admit', { depotRevision: home.revision }).ok);
  l.advance(l.view().second + l.manifest().personnel.treatmentSeconds);
  assert(medEv('release').ok);

  assert.equal(pView(l, vet.id).status, 'available');
  assert.equal(expPerson(l, vet.id).xp, 400);
  assert.equal(expPerson(l, vet.id).tier, 'veteran');
  assert.equal(l.experienceView().reserves.US.byTier.veteran, 1);

  assert(pe(l, vet.id, 'reinforce', { slot }).ok);
  l.advance(l.view().second + l.manifest().personnel.travel);
  assert(pe(l, vet.id, 'arrival').ok);
  assert.equal(expPerson(l, vet.id).xp, 400);
  assert.equal(expPerson(l, vet.id).tier, 'veteran');
  assert.equal(expPerson(l, vet.id).awards, 4);
});

test('specialist reserve pools are finite and tracked per qualification', () => {
  const l = fresh(m);
  const resBefore = l.experienceView().reserves.US;
  assert(resBefore.total > 0);
  assert(resBefore.byQualification['air:Pilot'] > 0);
  const heli = arrive(l, 'us_uh60');
  place(l, heli);
  const pilotSlot = members(l, heli).find(p => p.qualifications.includes('air:Pilot')).slot;

  const pilots = l.personnel().filter(p => p.side === 'US' && p.status === 'available' && p.qualifications.includes('air:Pilot'));
  assert.equal(pilots.length, resBefore.byQualification['air:Pilot']);

  // Exhaust every reserve pilot without generating new ones
  for (const reservePilot of pilots) {
    const current = members(l, heli).find(p => p.slot === pilotSlot);
    assert(pe(l, current.id, 'death').ok);
    assert(pe(l, reservePilot.id, 'reinforce', { slot: pilotSlot }).ok);
    l.advance(l.view().second + l.manifest().personnel.travel);
    assert(pe(l, reservePilot.id, 'arrival').ok);
  }
  assert.equal(l.experienceView().reserves.US.byQualification['air:Pilot'] || 0, 0);
  assert(l.experienceView().reserves.US.total > 0);

  // Remaining non-pilot reserves cannot fill pilot slot
  const lastPilot = members(l, heli).find(p => p.slot === pilotSlot);
  assert(pe(l, lastPilot.id, 'death').ok);
  const nonPilot = l.personnel().find(p => p.side === 'US' && p.status === 'available');
  assert(nonPilot);
  reject(l, () => pe(l, nonPilot.id, 'reinforce', { slot: pilotSlot }), 'SLOT_UNAVAILABLE');
});

test('field crew transfer enforces stationary co-location and preserves XP', () => {
  const l = fresh(m);
  const truckA = findActive(l, 'us_m35');
  const truckB = arrive(l, 'us_m35');
  place(l, truckA, 'site-1');
  place(l, truckB, 'site-2');

  const driverA = members(l, truckA).find(p => p.qualifications.includes('vehicle:Driver'));
  const driverB = members(l, truckB).find(p => p.qualifications.includes('vehicle:Driver'));
  for (let i = 0; i < 3; i++) assert(award(l, driverA.id, 100, 'action').ok);
  const vacantSlot = driverB.slot;
  assert(pe(l, driverB.id, 'death').ok);

  // Different sites -> rejected
  reject(l, () => pe(l, driverA.id, 'transfer', { slot: vacantSlot }), 'NOT_COLOCATED');

  // Move truckA (which has a live driver) to site-2 -> transfer succeeds and moves veteran XP to truckB
  assert(tr(l, truckA, 'moveStart').ok);
  reject(l, () => pe(l, driverA.id, 'transfer', { slot: vacantSlot }), 'NOT_COLOCATED');
  assert(tr(l, truckA, 'moveEnd', { site: 'site-2' }).ok);

  assert(pe(l, driverA.id, 'transfer', { slot: vacantSlot }).ok);
  assert.equal(pView(l, driverA.id).slot, vacantSlot);
  assert.equal(expPerson(l, driverA.id).xp, 300);
  assert.equal(expUnit(l, truckB).totalXp, 300);
  assert.equal(expUnit(l, truckA).totalXp, 0);
});

test('confirmation, source, bounds, ownership and stale revision guards', () => {
  const l = fresh();
  const usUnit = findActive(l, 'us_rifle');
  const vdvUnit = findActive(l, 'vdv_rifle');
  place(l, usUnit);
  place(l, vdvUnit);
  const usId = members(l, usUnit)[0].id;
  const vdvId = members(l, vdvUnit)[0].id;

  reject(l, () => award(l, usId, 10, 'action', { confirmed: false }), 'UNCONFIRMED');
  reject(l, () => award(l, usId, 10, 'cheat'), 'INVALID_XP_SOURCE');
  reject(l, () => award(l, usId, 0, 'action'), 'BAD_XP');
  reject(l, () => award(l, usId, 101, 'action'), 'BAD_XP');
  reject(l, () => l.experienceEvent('US', vdvId, 0, 'award', {
    confirmed: true, personId: vdvId, revision: 0, personRevision: 0, event: 'award', amount: 10, source: 'action'
  }), 'UNKNOWN_OR_FOREIGN_PERSON');

  assert(award(l, usId, 20, 'action').ok);
  reject(l, () => l.experienceEvent('US', usId, 0, 'award', {
    confirmed: true, personId: usId, revision: 0, personRevision: 0, event: 'award', amount: 10, source: 'action'
  }), 'STALE_EXPERIENCE');
});

test('identical XP rules for US and VDV and batch() side-commutativity', () => {
  const a = fresh();
  const b = fresh();
  const usUnit = findActive(a, 'us_rifle');
  const vdvUnit = findActive(a, 'vdv_rifle');
  const usId = members(a, usUnit)[0].id;
  const vdvId = members(a, vdvUnit)[0].id;

  const cmds = [
    { side: 'US', seq: 1, type: 'transportEvent', id: usUnit, revision: 0, event: 'place', args: { confirmed: true, unitId: usUnit, revision: 0, event: 'place', site: 's-us' } },
    { side: 'US', seq: 2, type: 'experienceEvent', id: usId, revision: 0, event: 'award', args: { confirmed: true, personId: usId, revision: 0, personRevision: 0, event: 'award', amount: 100, source: 'action' } },
    { side: 'VDV', seq: 1, type: 'transportEvent', id: vdvUnit, revision: 0, event: 'place', args: { confirmed: true, unitId: vdvUnit, revision: 0, event: 'place', site: 's-vdv' } },
    { side: 'VDV', seq: 2, type: 'experienceEvent', id: vdvId, revision: 0, event: 'award', args: { confirmed: true, personId: vdvId, revision: 0, personRevision: 0, event: 'award', amount: 100, source: 'action' } }
  ];
  const r1 = a.batch(cmds, { reverseSides: false });
  const r2 = b.batch(cmds, { reverseSides: true });
  assert.deepEqual(r1, r2);
  assert(r1.every(x => x.ok));
  assert.deepEqual(a.snapshot(), b.snapshot());
  assert.equal(expPerson(a, usId).tier, expPerson(a, vdvId).tier);
  assert.equal(expPerson(a, usId).xp, expPerson(a, vdvId).xp);
});

test('invalid experience manifests are rejected', () => {
  for (const mutate of [
    x => { x.experience.schema = 2; },
    x => { x.experience.maxXp = 0; },
    x => { x.experience.maxAward = 2000; },
    x => { x.experience.tiers = [{ id: 'only', minXp: 0, level: 0 }]; },
    x => { x.experience.tiers[1].minXp = 0; },
    x => { delete x.transport; delete x.equipment; delete x.medical; }
  ]) {
    const copy = JSON.parse(JSON.stringify(companyManifest));
    mutate(copy);
    assert.throws(() => new FormationLedger(copy));
  }
});

test('legacy opt-out and match-end freeze', () => {
  const l = fresh();
  const unit = findActive(l, 'us_rifle');
  place(l, unit);
  const soldier = members(l, unit)[0].id;
  l.advance(companyManifest.duration);
  reject(l, () => award(l, soldier, 10, 'action'), 'MATCH_ENDED');

  const legacyManifest = JSON.parse(JSON.stringify(companyManifest));
  delete legacyManifest.experience;
  const legacy = new FormationLedger(legacyManifest);
  assert.equal(legacy.experienceView(), null);
  assert.equal(legacy.experienceEvent('US', soldier, 0, 'award', {}).reason, 'EXPERIENCE_DISABLED');
  assert(legacy.personEvent('US', soldier, 0, 'xp', { amount: 25 }).ok);
});

console.log('RESULT ' + n + '/' + n);
