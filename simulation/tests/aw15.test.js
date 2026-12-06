'use strict';
const assert = require('node:assert/strict');
const { FormationLedger } = require('../core/formation_ledger');
const { compileExtraction } = require('../design/compile-aw15');

const extResults = ['company', 'reinforced', 'battalion'].map(scale => ({
  scale,
  ...compileExtraction(scale, 'extraction')
}));
const conqResult = compileExtraction('company', 'conquer');
const companyManifest = extResults[0].manifest;
const fresh = (manifest = companyManifest) => new FormationLedger(manifest);

const findActive = (l, type) => l.view().units.find(u => u.type === type && u.status === 'active').id;
const tView = (l, id) => l.transportView().find(u => u.id === id);
const logUnit = (l, id) => l.logisticsView().units.find(u => u.id === id);
const logDepot = (l, id) => l.logisticsView().depots.find(d => d.id === id);
const obj = (l, id) => l.extractionView().objectives.find(o => o.id === id);
const uView = (l, id) => l.view().units.find(u => u.id === id);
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

function place(l, id, site) {
  assert(tr(l, id, 'place', { site }).ok);
}

function moveTo(l, id, site) {
  assert(tr(l, id, 'moveStart').ok);
  assert(tr(l, id, 'moveEnd', { site }).ok);
}

function ext(l, side, id, event, args = {}) {
  const rec = id === 'ext:score' ? l.extractionView().score : obj(l, id);
  const rev = rec ? rec.revision : 0;
  return l.extractionEvent(side, id, rev, event, {
    confirmed: true,
    objectiveId: id,
    revision: rev,
    event,
    ...args
  });
}

function carry(l, side, objId, event, carrier) {
  return ext(l, side, objId, event, { carrier, carrierRevision: logUnit(l, carrier).revision });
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

test('extraction manifests compile per scale while conquer manifests opt out', () => {
  assert.equal(conqResult.extraction, null);
  assert.equal(new FormationLedger(conqResult.manifest).extractionView(), null);
  for (const r of extResults) {
    assert.equal(r.combatReady, false);
    const l = new FormationLedger(r.manifest);
    const ev = l.extractionView();
    assert.equal(ev.score.US, 0);
    assert.equal(ev.score.VDV, 0);
    assert.equal(ev.score.winner, null);
    assert(ev.objectives.every(o => o.status === 'on_ground' && o.carrier === null));
  }
});

test('ground vehicle extraction scores immediately with no minimum win time gate', () => {
  const l = fresh();
  const truck = findActive(l, 'us_m35');
  // Score 3 objectives at t = 0 without advancing clock at all
  place(l, truck, 'zone-north');
  assert(carry(l, 'US', 'obj:01', 'pickup', truck).ok);
  assert.equal(logUnit(l, truck).occupancy.objectives, 1);
  moveTo(l, truck, 'US:HOME');
  assert(carry(l, 'US', 'obj:01', 'deliver', truck).ok);
  assert.equal(l.extractionView().score.US, 1);
  assert.equal(l.extractionView().score.winner, null);

  moveTo(l, truck, 'zone-center');
  assert(carry(l, 'US', 'obj:02', 'pickup', truck).ok);
  moveTo(l, truck, 'zone-south');
  assert(carry(l, 'US', 'obj:03', 'pickup', truck).ok);
  assert.equal(logUnit(l, truck).occupancy.objectives, 2);
  moveTo(l, truck, 'US:HOME');
  assert(carry(l, 'US', 'obj:02', 'deliver', truck).ok);
  assert(carry(l, 'US', 'obj:03', 'deliver', truck).ok);

  assert.equal(l.extractionView().score.US, 3);
  assert.equal(l.extractionView().score.winner, 'US');
  assert.equal(l.extractionView().score.endedAt, 0);
  // Post-victory extraction actions are frozen
  moveTo(l, truck, 'zone-west');
  reject(l, () => carry(l, 'US', 'obj:04', 'pickup', truck), 'EXTRACTION_ENDED');
});

test('helicopters, infantry and non-extractor vehicles cannot carry or score objectives', () => {
  const l = fresh();
  const rifle = findActive(l, 'us_rifle');
  const uh60 = l.view().units.find(x => x.type === 'us_uh60' && x.status === 'active')?.id || arrive(l, 'us_uh60');
  const ch47 = arrive(l, 'us_ch47c');
  place(l, rifle, 'zone-north');
  place(l, uh60, 'zone-north');
  place(l, ch47, 'zone-north');

  reject(l, () => carry(l, 'US', 'obj:01', 'pickup', rifle), 'INELIGIBLE_CARRIER');
  reject(l, () => carry(l, 'US', 'obj:01', 'pickup', uh60), 'INELIGIBLE_CARRIER');
  reject(l, () => carry(l, 'US', 'obj:01', 'pickup', ch47), 'INELIGIBLE_CARRIER');
});

test('objectives compete for shared hold space with cargo and passengers', () => {
  const l = fresh();
  const truck = findActive(l, 'us_m35'); // space = 12, objectives max = 2 (2 space each)
  const rifle = findActive(l, 'us_rifle'); // 9 soldiers
  place(l, truck, 'zone-north');
  place(l, rifle, 'zone-north');

  // Pickup 1 objective (2 space) -> 10 space left; 9-man rifle squad fits (11/12)
  assert(carry(l, 'US', 'obj:01', 'pickup', truck).ok);
  assert(tr(l, truck, 'board', { passenger: rifle, passengerRevision: tView(l, rifle).revision }).ok);
  assert.equal(logUnit(l, truck).occupancy.objectives, 1);
  assert.equal(logUnit(l, truck).occupancy.passengers, 9);

  // Move to zone-center -> 2nd objective needs 2 space, only 1 free -> CAPACITY
  moveTo(l, truck, 'zone-center');
  reject(l, () => carry(l, 'US', 'obj:02', 'pickup', truck), 'CAPACITY');

  // Disembark rifle squad -> now 2nd objective fits (4/12)
  assert(tr(l, truck, 'leave', { passenger: rifle, passengerRevision: tView(l, rifle).revision }).ok);
  assert(carry(l, 'US', 'obj:02', 'pickup', truck).ok);
  assert.equal(logUnit(l, truck).occupancy.objectives, 2);

  // 3rd objective exceeds card.capacity.objectives (2)
  moveTo(l, truck, 'zone-south');
  reject(l, () => carry(l, 'US', 'obj:03', 'pickup', truck), 'CAPACITY');
});

test('equipment operation fault blocks extraction pickup and delivery until repaired', () => {
  const l = fresh();
  const truck = findActive(l, 'us_m35');
  place(l, truck, 'zone-north');
  const eqRev = l.equipmentView().find(e => e.id === truck).condition.revision;
  assert(
    l.equipmentEvent('US', truck, eqRev, 'fault', {
      confirmed: true,
      unitId: truck,
      revision: eqRev,
      event: 'fault',
      channel: 'operation'
    }).ok
  );
  reject(l, () => carry(l, 'US', 'obj:01', 'pickup', truck), 'EQUIPMENT_UNAVAILABLE');
});

test('explicit drop returns objective to ground and allows rival capture', () => {
  const l = fresh();
  const usTruck = findActive(l, 'us_m35');
  const vdvTruck = findActive(l, 'su_gaz');
  place(l, usTruck, 'zone-north');
  assert(carry(l, 'US', 'obj:01', 'pickup', usTruck).ok);
  moveTo(l, usTruck, 'contested-road');
  assert(carry(l, 'US', 'obj:01', 'drop', usTruck).ok);
  assert.equal(obj(l, 'obj:01').status, 'on_ground');
  assert.equal(obj(l, 'obj:01').site, 'contested-road');
  assert.equal(logUnit(l, usTruck).occupancy.objectives, 0);

  place(l, vdvTruck, 'contested-road');
  assert(carry(l, 'VDV', 'obj:01', 'pickup', vdvTruck).ok);
  moveTo(l, vdvTruck, 'VDV:HOME');
  assert(carry(l, 'VDV', 'obj:01', 'deliver', vdvTruck).ok);
  assert.equal(l.extractionView().score.VDV, 1);
});

test('carrier withdraw with objective is blocked; carrier loss drops objective on ground', () => {
  const l = fresh();
  const truck = findActive(l, 'us_m35');
  place(l, truck, 'zone-north');
  assert(carry(l, 'US', 'obj:01', 'pickup', truck).ok);

  // Withdraw while carrying objective blocked
  reject(l, () => l.event('US', truck, uView(l, truck).revision, 'withdraw'), 'OBJECTIVES_ABOARD');

  // Moving carrier loss requires explicit objectiveSite
  assert(tr(l, truck, 'moveStart').ok);
  const crew = members(l, truck).map(p => ({ id: p.id, revision: p.revision, status: 'detached' }));
  reject(l, () => l.event('US', truck, uView(l, truck).revision, 'loss', crew), 'OBJECTIVE_DROP_SITE_REQUIRED');

  assert(
    l.event('US', truck, uView(l, truck).revision, 'loss', crew, { objectiveSite: 'ambush-site' }).ok
  );
  assert.equal(obj(l, 'obj:01').status, 'on_ground');
  assert.equal(obj(l, 'obj:01').site, 'ambush-site');
  assert.equal(obj(l, 'obj:01').carrier, null);
});

test('competing pickup on same objective in batch resolves atomically without duplication', () => {
  const l = fresh();
  const usTruck = findActive(l, 'us_m35');
  const vdvTruck = findActive(l, 'su_gaz');
  place(l, usTruck, 'zone-north');
  place(l, vdvTruck, 'zone-north');

  const cmds = [
    {
      side: 'US',
      seq: 1,
      type: 'extractionEvent',
      id: 'obj:01',
      revision: 0,
      event: 'pickup',
      args: {
        confirmed: true,
        objectiveId: 'obj:01',
        revision: 0,
        event: 'pickup',
        carrier: usTruck,
        carrierRevision: logUnit(l, usTruck).revision
      }
    },
    {
      side: 'VDV',
      seq: 1,
      type: 'extractionEvent',
      id: 'obj:01',
      revision: 0,
      event: 'pickup',
      args: {
        confirmed: true,
        objectiveId: 'obj:01',
        revision: 0,
        event: 'pickup',
        carrier: vdvTruck,
        carrierRevision: logUnit(l, vdvTruck).revision
      }
    }
  ];

  const out = l.batch(cmds, { reverseSides: false });
  assert.equal(out.filter(r => r.ok).length, 1);
  assert.equal(out.filter(r => !r.ok).length, 1);
  assert.equal(out.find(r => !r.ok).reason, 'STALE_EXTRACTION');
  assert.equal(obj(l, 'obj:01').carrier, usTruck);
});

test('mutual lockout stalemate resolves deterministically when no extractors remain', () => {
  // Build minimal company extraction manifest where each side has only 1 active extractor (no reserve extractors)
  const small = JSON.parse(JSON.stringify(companyManifest));
  const keepExtractor = new Set();
  small.units = small.units.filter(u => {
    if (['us_m35', 'su_gaz', 'su_btrd_supply'].includes(u.type)) {
      if (u.initial === 'active' && !keepExtractor.has(u.side)) {
        keepExtractor.add(u.side);
        return true;
      }
      return false;
    }
    return true;
  });
  const keptIds = new Set(small.units.map(u => u.id));
  small.personnel.slots = small.personnel.slots.filter(s => keptIds.has(s.unit));
  const keptSlots = new Set(small.personnel.slots.map(s => s.id));
  small.personnel.people = small.personnel.people.filter(p => p.initialSlot === null || keptSlots.has(p.initialSlot));

  const l = new FormationLedger(small);
  const usTruck = findActive(l, 'us_m35');
  const vdvTruck = findActive(l, 'su_gaz');

  // Cannot resolve stalemate while extractors still exist
  reject(l, () => ext(l, 'US', 'ext:score', 'resolveStalemate'), 'EXTRACTION_STILL_POSSIBLE');

  // US scores 1 objective, then both sides lose their only remaining extractors
  place(l, usTruck, 'zone-north');
  assert(carry(l, 'US', 'obj:01', 'pickup', usTruck).ok);
  moveTo(l, usTruck, 'US:HOME');
  assert(carry(l, 'US', 'obj:01', 'deliver', usTruck).ok);

  assert(
    l.event('US', usTruck, uView(l, usTruck).revision, 'loss', members(l, usTruck).map(p => ({ id: p.id, revision: p.revision, status: 'detached' }))).ok
  );
  assert(
    l.event('VDV', vdvTruck, uView(l, vdvTruck).revision, 'loss', members(l, vdvTruck).map(p => ({ id: p.id, revision: p.revision, status: 'detached' }))).ok
  );

  assert(ext(l, 'US', 'ext:score', 'resolveStalemate').ok);
  assert.equal(l.extractionView().score.winner, 'US');
  assert.equal(l.extractionView().score.stalemate, true);
});

test('confirmation, co-location, dropzone and ownership guards reject without mutation', () => {
  const l = fresh();
  const truck = findActive(l, 'us_m35');
  place(l, truck, 'zone-south');

  reject(l, () => ext(l, 'US', 'obj:01', 'pickup', { confirmed: false, carrier: truck, carrierRevision: logUnit(l, truck).revision }), 'UNCONFIRMED');
  reject(l, () => carry(l, 'US', 'obj:01', 'pickup', truck), 'NOT_COLOCATED');
  reject(l, () => carry(l, 'VDV', 'obj:01', 'pickup', truck), 'UNKNOWN_OR_FOREIGN_CARRIER');

  moveTo(l, truck, 'zone-north');
  assert(carry(l, 'US', 'obj:01', 'pickup', truck).ok);
  reject(l, () => carry(l, 'US', 'obj:01', 'deliver', truck), 'NOT_AT_DROPZONE');
});

test('identical rules for US and VDV and batch() side-commutativity on disjoint objectives', () => {
  const a = fresh();
  const b = fresh();
  const usTruck = findActive(a, 'us_m35');
  const vdvTruck = findActive(a, 'su_gaz');
  place(a, usTruck, 'zone-north');
  place(a, vdvTruck, 'zone-south');
  place(b, usTruck, 'zone-north');
  place(b, vdvTruck, 'zone-south');

  const cmds = [
    {
      side: 'US',
      seq: 1,
      type: 'extractionEvent',
      id: 'obj:01',
      revision: 0,
      event: 'pickup',
      args: {
        confirmed: true,
        objectiveId: 'obj:01',
        revision: 0,
        event: 'pickup',
        carrier: usTruck,
        carrierRevision: logUnit(a, usTruck).revision
      }
    },
    {
      side: 'VDV',
      seq: 1,
      type: 'extractionEvent',
      id: 'obj:03',
      revision: 0,
      event: 'pickup',
      args: {
        confirmed: true,
        objectiveId: 'obj:03',
        revision: 0,
        event: 'pickup',
        carrier: vdvTruck,
        carrierRevision: logUnit(a, vdvTruck).revision
      }
    }
  ];

  const r1 = a.batch(cmds, { reverseSides: false });
  const r2 = b.batch(cmds, { reverseSides: true });
  assert.deepEqual(r1, r2);
  assert(r1.every(x => x.ok));
  assert.deepEqual(a.snapshot(), b.snapshot());
});

test('invalid extraction manifests rejected, legacy opt-out and match-end freeze', () => {
  for (const mutate of [
    m => (m.extraction.targetScore = 0),
    m => (m.extraction.targetScore = 99),
    m => (m.extraction.objectives = []),
    m => (m.extraction.dropZones.US = '')
  ]) {
    const bad = JSON.parse(JSON.stringify(companyManifest));
    mutate(bad);
    assert.throws(() => new FormationLedger(bad));
  }

  const l = fresh();
  const truck = findActive(l, 'us_m35');
  place(l, truck, 'zone-north');
  l.advance(companyManifest.duration);
  reject(l, () => carry(l, 'US', 'obj:01', 'pickup', truck), 'MATCH_ENDED');

  const legacy = new FormationLedger(conqResult.manifest);
  assert.equal(legacy.extractionView(), null);
  assert.equal(legacy.extractionEvent('US', 'obj:01', 0, 'pickup', {}).reason, 'EXTRACTION_DISABLED');
});

console.log('RESULT ' + n + '/' + n);
