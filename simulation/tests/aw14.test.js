'use strict';
const assert = require('node:assert/strict');
const { FormationLedger } = require('../core/formation_ledger');
const { compileSupport } = require('../design/compile-aw14');

const results = ['company', 'reinforced', 'battalion'].flatMap(scale =>
  ['conquer', 'extraction'].map(mode => ({ scale, mode, ...compileSupport(scale, mode) }))
);
const companyManifest = results.find(r => r.scale === 'company' && r.mode === 'conquer').manifest;
const fresh = (manifest = companyManifest) => new FormationLedger(manifest);

const findActive = (l, type) => l.view().units.find(u => u.type === type && u.status === 'active').id;
const tView = (l, id) => l.transportView().find(u => u.id === id);
const logUnit = (l, id) => l.logisticsView().units.find(u => u.id === id);
const logDepot = (l, id) => l.logisticsView().depots.find(d => d.id === id);
const mission = (l, id) => l.supportView().missions.find(m => m.id === id);
const vec = (k, n) => ({ A: 0, X: 0, F: 0, B: 0, M: 0, ...(k ? { [k]: n } : {}) });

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

function sup(l, side, id, event, args = {}) {
  const x = mission(l, id);
  const rev = x ? x.revision : 0;
  return l.supportEvent(side, id, rev, event, {
    confirmed: true,
    missionId: id,
    revision: rev,
    event,
    ...args
  });
}

let n = 0;
function test(label, fn) {
  fn();
  n++;
  console.log('PASS ' + label);
}

test('all six manifests compile with exact finite support budgets and held profile gates', () => {
  for (const r of results) {
    assert.equal(r.combatReady, false);
    const l = new FormationLedger(r.manifest);
    const sv = l.supportView();
    assert.deepEqual(sv.heldProfiles, ['us_air', 'us_heavy_art', 'vdv_air', 'vdv_heavy_art']);
    for (const side of ['US', 'VDV']) {
      const b = r.manifest.support.budgets[side];
      const own = sv.missions.filter(m => m.side === side);
      assert.equal(own.length, b.airSupply + b.externalIndirect);
      assert(own.every(m => m.status === 'available'));
    }
  }
});

test('held historical profiles remain non-callable without mutating state', () => {
  const l = fresh();
  const cmd = findActive(l, 'us_cmd');
  place(l, cmd, 'drop-lz');
  for (const [side, profile] of [
    ['US', 'us_air'],
    ['US', 'us_heavy_art'],
    ['VDV', 'vdv_air'],
    ['VDV', 'vdv_heavy_art']
  ]) {
    reject(l, () => sup(l, side, side + ':' + profile + ':01', 'request', { profile, target: 'drop-lz', caller: cmd }), 'SUPPORT_HELD');
  }
});

test('air supply drop draws from SIDE:HOME, conserves stock in transit and delivers to FOB', () => {
  const l = fresh();
  const cmd = findActive(l, 'us_cmd');
  const eng = findActive(l, 'us_engineer');
  place(l, cmd, 'lz-alpha');
  place(l, eng, 'lz-alpha');

  // Build empty FOB at lz-alpha
  const fob = 'US:FOB:1';
  assert(
    l.logisticsEvent('US', eng, logUnit(l, eng).revision, 'build', {
      confirmed: true,
      unitId: eng,
      revision: logUnit(l, eng).revision,
      action: 'build',
      depotId: fob,
      depotRevision: logDepot(l, fob).revision,
      siteId: 'lz-alpha'
    }).ok
  );

  const mId = 'US:us_drop:01';
  const payload = { A: 4, X: 2, F: 4, B: 1, M: 1 }; // total = 12 === dropCapacity
  const homeBefore = logDepot(l, 'US:HOME');

  assert(
    sup(l, 'US', mId, 'request', {
      profile: 'us_drop',
      target: 'lz-alpha',
      caller: cmd,
      payload,
      depotRevision: homeBefore.revision
    }).ok
  );
  // Home stock decreased atomically while mission is inbound
  const homeAfter = logDepot(l, 'US:HOME');
  assert.equal(homeAfter.stock.A, homeBefore.stock.A - 4);
  assert.equal(homeAfter.stock.M, homeBefore.stock.M - 1);
  assert.equal(mission(l, mId).status, 'inbound');

  // Premature completion rejected
  reject(
    l,
    () => sup(l, 'US', mId, 'complete', { recipient: fob, recipientRevision: logDepot(l, fob).revision }),
    'SUPPORT_INBOUND'
  );

  l.advance(15);
  assert(
    sup(l, 'US', mId, 'complete', { recipient: fob, recipientRevision: logDepot(l, fob).revision }).ok
  );
  assert.equal(mission(l, mId).status, 'completed');
  assert.deepEqual(logDepot(l, fob).stock, payload);
});

test('air supply drop can resupply a co-located stationary unit up to startingResources cap', () => {
  const l = fresh();
  const cmd = findActive(l, 'us_cmd');
  const rifle = findActive(l, 'us_rifle');
  place(l, cmd, 'lz-bravo');
  place(l, rifle, 'lz-bravo');

  // Consume 2 A credits from rifle
  for (let i = 0; i < 2; i++) {
    assert(
      l.logisticsEvent('US', rifle, logUnit(l, rifle).revision, 'consume', {
        confirmed: true,
        unitId: rifle,
        revision: logUnit(l, rifle).revision,
        action: 'engage'
      }).ok
    );
  }

  const mId = 'US:us_drop:01';
  assert(
    sup(l, 'US', mId, 'request', {
      target: 'lz-bravo',
      caller: cmd,
      payload: vec('A', 2),
      depotRevision: logDepot(l, 'US:HOME').revision
    }).ok
  );
  l.advance(15);
  const stockBefore = logUnit(l, rifle).stock.A;
  assert(
    sup(l, 'US', mId, 'complete', { recipient: rifle, recipientRevision: logUnit(l, rifle).revision }).ok
  );
  assert.equal(logUnit(l, rifle).stock.A, stockBefore + 2);

  // Second drop that would exceed unit cap is rejected with CAPACITY
  const mId2 = 'US:us_drop:02';
  assert(
    sup(l, 'US', mId2, 'request', {
      target: 'lz-bravo',
      caller: cmd,
      payload: vec('A', 1),
      depotRevision: logDepot(l, 'US:HOME').revision
    }).ok
  );
  l.advance(30);
  reject(
    l,
    () => sup(l, 'US', mId2, 'complete', { recipient: rifle, recipientRevision: logUnit(l, rifle).revision }),
    'CAPACITY'
  );
});

test('loss of an inbound air supply drop permanently expends mission and accounts for lost stock', () => {
  const l = fresh();
  const cmd = findActive(l, 'vdv_cmd');
  place(l, cmd, 'lz-east');
  const mId = 'VDV:vdv_drop:01';
  const payload = { A: 3, X: 2, F: 2, B: 0, M: 1 };
  const homeBefore = logDepot(l, 'VDV:HOME');
  const lostBefore = l.logisticsView().accounts.VDV.lost.A;

  assert(
    sup(l, 'VDV', mId, 'request', {
      target: 'lz-east',
      caller: cmd,
      payload,
      depotRevision: homeBefore.revision
    }).ok
  );
  assert(sup(l, 'VDV', mId, 'loss').ok);
  assert.equal(mission(l, mId).status, 'lost');
  assert.equal(logDepot(l, 'VDV:HOME').stock.A, homeBefore.stock.A - 3);
  assert.equal(l.logisticsView().accounts.VDV.lost.A, lostBefore + 3);
  assert.equal(l.logisticsView().accounts.VDV.lost.M, 1);
  // Mission cannot be reused
  reject(
    l,
    () =>
      sup(l, 'VDV', mId, 'request', {
        target: 'lz-east',
        caller: cmd,
        payload: vec('A', 1),
        depotRevision: logDepot(l, 'VDV:HOME').revision
      }),
    'MISSION_UNAVAILABLE'
  );
});

test('external indirect smoke enforces caller readiness, delay and finite budget exhaustion', () => {
  const l = fresh();
  const scout = findActive(l, 'us_scout');
  place(l, scout, 'ridge-1');
  const mId = 'US:us_smoke:01';

  assert(sup(l, 'US', mId, 'request', { profile: 'us_smoke', target: 'ridge-2', caller: scout }).ok);
  assert.equal(mission(l, mId).status, 'inbound');
  reject(l, () => sup(l, 'US', mId, 'complete'), 'SUPPORT_INBOUND');
  l.advance(10);
  assert(sup(l, 'US', mId, 'complete').ok);
  assert.equal(mission(l, mId).status, 'completed');
  // Company scale has only 1 US smoke salvo — second mission does not exist
  reject(
    l,
    () => sup(l, 'US', 'US:us_smoke:02', 'request', { target: 'ridge-2', caller: scout }),
    'UNKNOWN_OR_FOREIGN_SUPPORT'
  );
});

test('caller readiness rejects unplaced, moving, non-spotter and foreign callers', () => {
  const l = fresh();
  const cmd = findActive(l, 'us_cmd');
  const rifle = findActive(l, 'us_rifle');
  const vdvCmd = findActive(l, 'vdv_cmd');
  const mId = 'US:us_smoke:01';

  // Unplaced caller
  reject(l, () => sup(l, 'US', mId, 'request', { target: 't1', caller: cmd }), 'CALLER_UNAVAILABLE');
  place(l, rifle, 's1');
  place(l, vdvCmd, 's1');
  // Rifle squad has neither observe nor command
  reject(l, () => sup(l, 'US', mId, 'request', { target: 't1', caller: rifle }), 'CALLER_UNAVAILABLE');
  // Foreign caller
  reject(l, () => sup(l, 'US', mId, 'request', { target: 't1', caller: vdvCmd }), 'CALLER_UNAVAILABLE');
  // Moving caller
  place(l, cmd, 's1');
  assert(tr(l, cmd, 'moveStart').ok);
  reject(l, () => sup(l, 'US', mId, 'request', { target: 't1', caller: cmd }), 'CALLER_UNAVAILABLE');
});

test('payload bounds, capacity and stale home depot revision are enforced atomically', () => {
  const l = fresh();
  const cmd = findActive(l, 'us_cmd');
  place(l, cmd, 'lz-1');
  const mId = 'US:us_drop:01';
  const homeRev = logDepot(l, 'US:HOME').revision;

  reject(l, () => sup(l, 'US', mId, 'request', { target: 'lz-1', caller: cmd, payload: vec(), depotRevision: homeRev }), 'INVALID_PAYLOAD');
  reject(l, () => sup(l, 'US', mId, 'request', { target: 'lz-1', caller: cmd, payload: vec('A', 13), depotRevision: homeRev }), 'INVALID_PAYLOAD');
  reject(l, () => sup(l, 'US', mId, 'request', { target: 'lz-1', caller: cmd, payload: vec('M', 9), depotRevision: homeRev }), 'INSUFFICIENT_STOCK');
  reject(l, () => sup(l, 'US', mId, 'request', { target: 'lz-1', caller: cmd, payload: vec('A', 2), depotRevision: homeRev + 1 }), 'STALE_ENDPOINT');
});

test('confirmation, revision and ownership guards reject invalid requests without mutation', () => {
  const l = fresh();
  const cmd = findActive(l, 'us_cmd');
  place(l, cmd, 'lz-1');
  const mId = 'US:us_smoke:01';

  reject(l, () => sup(l, 'US', mId, 'request', { confirmed: false, target: 'lz-1', caller: cmd }), 'UNCONFIRMED');
  reject(l, () => sup(l, 'VDV', mId, 'request', { target: 'lz-1', caller: cmd }), 'UNKNOWN_OR_FOREIGN_SUPPORT');
  assert(sup(l, 'US', mId, 'request', { target: 'lz-1', caller: cmd }).ok);
  reject(
    l,
    () =>
      l.supportEvent('US', mId, 0, 'loss', {
        confirmed: true,
        missionId: mId,
        revision: 0,
        event: 'loss'
      }),
    'STALE_SUPPORT'
  );
});

test('identical rules for US and VDV and batch() side-commutativity', () => {
  const a = fresh();
  const b = fresh();
  const usCmd = findActive(a, 'us_cmd');
  const vdvCmd = findActive(a, 'vdv_cmd');
  place(a, usCmd, 's-us');
  place(a, vdvCmd, 's-vdv');
  place(b, usCmd, 's-us');
  place(b, vdvCmd, 's-vdv');

  const cmds = [
    {
      side: 'US',
      seq: 1,
      type: 'supportEvent',
      id: 'US:us_smoke:01',
      revision: 0,
      event: 'request',
      args: { confirmed: true, missionId: 'US:us_smoke:01', revision: 0, event: 'request', target: 't-us', caller: usCmd }
    },
    {
      side: 'VDV',
      seq: 1,
      type: 'supportEvent',
      id: 'VDV:vdv_smoke:01',
      revision: 0,
      event: 'request',
      args: { confirmed: true, missionId: 'VDV:vdv_smoke:01', revision: 0, event: 'request', target: 't-vdv', caller: vdvCmd }
    }
  ];

  const r1 = a.batch(cmds, { reverseSides: false });
  const r2 = b.batch(cmds, { reverseSides: true });
  assert.deepEqual(r1, r2);
  assert(r1.every(x => x.ok));
  assert.deepEqual(a.snapshot(), b.snapshot());
});

test('invalid support manifests are rejected', () => {
  for (const mutate of [
    m => (m.support.dropCapacity = 0),
    m => (m.support.delaySeconds.airSupply = 0),
    m => (m.support.budgets.US.airSupply = -1),
    m => (m.support.profiles.us_drop.gate = 'invalid')
  ]) {
    const bad = JSON.parse(JSON.stringify(companyManifest));
    mutate(bad);
    assert.throws(() => new FormationLedger(bad));
  }
});

test('legacy opt-out and match-end freeze', () => {
  const l = fresh();
  const cmd = findActive(l, 'us_cmd');
  place(l, cmd, 'lz-1');
  l.advance(companyManifest.duration);
  reject(l, () => sup(l, 'US', 'US:us_smoke:01', 'request', { target: 'lz-1', caller: cmd }), 'MATCH_ENDED');

  const legacyManifest = JSON.parse(JSON.stringify(companyManifest));
  delete legacyManifest.support;
  const legacy = new FormationLedger(legacyManifest);
  assert.equal(legacy.supportView(), null);
  assert.equal(legacy.supportEvent('US', 'US:us_smoke:01', 0, 'request', {}).reason, 'SUPPORT_DISABLED');
});

console.log('RESULT ' + n + '/' + n);
