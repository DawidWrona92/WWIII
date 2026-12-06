'use strict';
const assert = require('node:assert/strict');
const { FormationLedger } = require('../core/formation_ledger');
const { compileConquer } = require('../design/compile-aw16');

const conqResults = ['company', 'reinforced', 'battalion'].map(scale => ({
  scale,
  ...compileConquer(scale, 'conquer')
}));
const extResult = compileConquer('company', 'extraction');
const companyManifest = conqResults[0].manifest;
const fresh = (manifest = companyManifest) => new FormationLedger(manifest);

const findActive = (l, type) => l.view().units.find(u => u.type === type && u.status === 'active').id;
const tView = (l, id) => l.transportView().find(u => u.id === id);
const sec = (l, id) => l.conquerView().sectors.find(s => s.id === id);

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

function conq(l, side, id, event, args = {}) {
  const rec = id === 'conq:score' ? l.conquerView().score : sec(l, id);
  const rev = rec ? rec.revision : 0;
  return l.conquerEvent(side, id, rev, event, {
    confirmed: true,
    sectorId: id,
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

test('conquer manifests compile per scale with diverse terrains/functions while extraction opts out', () => {
  assert.equal(extResult.conquer, null);
  assert.equal(new FormationLedger(extResult.manifest).conquerView(), null);
  for (const r of conqResults) {
    assert.equal(r.combatReady, false);
    const l = new FormationLedger(r.manifest);
    const cv = l.conquerView();
    assert.equal(cv.score.US, 0);
    assert.equal(cv.score.VDV, 0);
    assert.equal(cv.score.winner, null);
    assert(new Set(cv.sectors.map(s => s.terrain)).size >= 4);
    assert(new Set(cv.sectors.map(s => s.sectorFunction)).size >= 5);
    assert(cv.sectors.every(s => s.owner === 'neutral' && !s.contested));
  }
});

test('infantry capture grants sector ownership and active sector function; vehicles cannot capture', () => {
  const l = fresh();
  const rifle = findActive(l, 'us_rifle');
  const truck = findActive(l, 'us_m35');
  place(l, rifle, 'sector-center');
  place(l, truck, 'sector-center');

  // Truck has no 'capture' action
  reject(l, () => conq(l, 'US', 'sec:center', 'capture', { unitId: truck }), 'UNSUPPORTED');
  assert(conq(l, 'US', 'sec:center', 'capture', { unitId: rifle }).ok);
  assert.equal(sec(l, 'sec:center').owner, 'US');
  assert.deepEqual(l.conquerView().activeFunctions.US, ['vp']);
  reject(l, () => conq(l, 'US', 'sec:center', 'capture', { unitId: rifle }), 'ALREADY_OWNED');
});

test('contested sector pauses VP generation and blocks capture until cleared', () => {
  const l = fresh();
  const usRifle = findActive(l, 'us_rifle');
  const vdvRifle = findActive(l, 'vdv_rifle');
  place(l, usRifle, 'sector-center');
  place(l, vdvRifle, 'sector-center');
  assert(conq(l, 'US', 'sec:center', 'capture', { unitId: usRifle }).ok);

  assert(conq(l, 'VDV', 'sec:center', 'contest').ok);
  assert.equal(sec(l, 'sec:center').contested, true);
  assert.deepEqual(l.conquerView().activeFunctions.US, []);
  reject(l, () => conq(l, 'VDV', 'sec:center', 'capture', { unitId: vdvRifle }), 'SECTOR_CONTESTED');

  l.advance(10);
  assert(conq(l, 'US', 'conq:score', 'tick').ok);
  assert.equal(l.conquerView().score.US, 0);

  assert(conq(l, 'VDV', 'sec:center', 'clearContest').ok);
  assert(conq(l, 'VDV', 'sec:center', 'capture', { unitId: vdvRifle }).ok);
  assert.equal(sec(l, 'sec:center').owner, 'VDV');
  l.advance(20);
  assert(conq(l, 'VDV', 'conq:score', 'tick').ok);
  assert.equal(l.conquerView().score.VDV, 4);
});

test('identical VP scoring for US and VDV (no faction multipliers) and targetVp victory freeze', () => {
  const small = JSON.parse(JSON.stringify(companyManifest));
  small.conquer.targetVp = 8;
  const l = new FormationLedger(small);
  const usRifle = findActive(l, 'us_rifle');
  const vdvRifle = findActive(l, 'vdv_rifle');
  place(l, usRifle, 'sector-west'); // vpRate 2
  place(l, vdvRifle, 'sector-east'); // vpRate 2
  assert(conq(l, 'US', 'sec:west', 'capture', { unitId: usRifle }).ok);
  assert(conq(l, 'VDV', 'sec:east', 'capture', { unitId: vdvRifle }).ok);

  l.advance(10);
  assert(conq(l, 'US', 'conq:score', 'tick').ok);
  assert.equal(l.conquerView().score.US, 2);
  assert.equal(l.conquerView().score.VDV, 2);
  reject(l, () => conq(l, 'US', 'conq:score', 'tick'), 'TICK_TOO_EARLY');

  // US captures center (vpRate 4 -> total 6/tick vs VDV 2/tick)
  const usScout = findActive(l, 'us_scout');
  place(l, usScout, 'sector-center');
  assert(conq(l, 'US', 'sec:center', 'capture', { unitId: usScout }).ok);
  l.advance(20);
  assert(conq(l, 'US', 'conq:score', 'tick').ok);
  assert.equal(l.conquerView().score.US, 8);
  assert.equal(l.conquerView().score.VDV, 4);
  assert.equal(l.conquerView().score.winner, 'US');
  assert.equal(l.conquerView().score.endedAt, 20);
  reject(l, () => conq(l, 'VDV', 'sec:center', 'contest'), 'CONQUER_ENDED');
});

test('finalize resolves winner or DRAW at match duration limit', () => {
  const l = fresh();
  reject(l, () => conq(l, 'US', 'conq:score', 'finalize'), 'MATCH_NOT_ENDED');
  l.advance(companyManifest.duration);
  assert(conq(l, 'US', 'conq:score', 'finalize').ok);
  assert.equal(l.conquerView().score.winner, 'DRAW');
  assert.equal(l.conquerView().score.endedAt, companyManifest.duration);
});

test('batch() side-commutativity on disjoint sector captures', () => {
  const a = fresh();
  const b = fresh();
  const usRifle = findActive(a, 'us_rifle');
  const vdvRifle = findActive(a, 'vdv_rifle');
  place(a, usRifle, 'sector-west');
  place(a, vdvRifle, 'sector-east');
  place(b, usRifle, 'sector-west');
  place(b, vdvRifle, 'sector-east');

  const cmds = [
    {
      side: 'US',
      seq: 1,
      type: 'conquerEvent',
      id: 'sec:west',
      revision: 0,
      event: 'capture',
      args: { confirmed: true, sectorId: 'sec:west', revision: 0, event: 'capture', unitId: usRifle }
    },
    {
      side: 'VDV',
      seq: 1,
      type: 'conquerEvent',
      id: 'sec:east',
      revision: 0,
      event: 'capture',
      args: { confirmed: true, sectorId: 'sec:east', revision: 0, event: 'capture', unitId: vdvRifle }
    }
  ];

  const r1 = a.batch(cmds, { reverseSides: false });
  const r2 = b.batch(cmds, { reverseSides: true });
  assert.deepEqual(r1, r2);
  assert(r1.every(x => x.ok));
  assert.deepEqual(a.snapshot(), b.snapshot());
});

test('guards reject unconfirmed, non-colocated, foreign and invalid manifests', () => {
  const l = fresh();
  const rifle = findActive(l, 'us_rifle');
  place(l, rifle, 'sector-west');
  reject(l, () => conq(l, 'US', 'sec:center', 'capture', { confirmed: false, unitId: rifle }), 'UNCONFIRMED');
  reject(l, () => conq(l, 'US', 'sec:center', 'capture', { unitId: rifle }), 'NOT_COLOCATED');
  reject(l, () => conq(l, 'VDV', 'sec:west', 'capture', { unitId: rifle }), 'UNKNOWN_OR_FOREIGN_CAPTURER');

  for (const mutate of [
    m => (m.conquer.targetVp = 0),
    m => (m.conquer.sectors = []),
    m => (m.conquer.sectors[0].terrain = 'lava'),
    m => (m.conquer.sectors[0].sectorFunction = 'cheat')
  ]) {
    const bad = JSON.parse(JSON.stringify(companyManifest));
    mutate(bad);
    assert.throws(() => new FormationLedger(bad));
  }
});

console.log('RESULT ' + n + '/' + n);
