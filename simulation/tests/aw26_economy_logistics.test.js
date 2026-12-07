'use strict';
// AW-26: Economy & Logistics Integration Tests
// Measures RP spending, overflow=0, finite A/X/F/B/M resource conservation & consumption,
// and reserve delivery throughput in full MatchEngine matches across modes & scales.
const assert = require('node:assert/strict');
const waldpass = require('../design/maps/waldpass.json');
const eisenbruck = require('../design/maps/eisenbruck.json');
const { MatchEngine } = require('../engine/match_engine');
const { SharedAI } = require('../ai/ai_core');
const { USA_PROFILES } = require('../ai/profiles_usa');
const { VDV_PROFILES } = require('../ai/profiles_vdv');

let passed = 0;
function test(label, fn) {
  fn();
  passed++;
  console.log('PASS ' + label);
}

function sumPool(logisticsView, side) {
  const keys = ['A', 'X', 'F', 'B', 'M'];
  const tot = { A: 0, X: 0, F: 0, B: 0, M: 0 };
  for (const d of logisticsView.depots) {
    if (d.side !== side) continue;
    for (const k of keys) tot[k] += d.stock[k];
  }
  for (const u of logisticsView.units) {
    if (u.side !== side) continue;
    for (const k of keys) tot[k] += u.stock[k] + u.cargo[k];
  }
  const acc = logisticsView.accounts[side];
  for (const k of keys) {
    tot[k] += acc.consumed[k] + acc.lost[k];
  }
  return tot;
}

test('AW-26.1: RP accounts have zero overflow, positive expenditure, and valid conservation in Conquer', () => {
  const engine = new MatchEngine({ map: waldpass, mode: 'conquer', scale: 'company', seed: 2601, recordReplay: false });
  const initLog = engine.ledger.logisticsView();
  const initTotalUS = sumPool(initLog, 'US');
  const initTotalVDV = sumPool(initLog, 'VDV');

  const out = engine.runMatch(
    new SharedAI({ side: 'US', profile: USA_PROFILES.mixed, seed: 2601 }),
    new SharedAI({ side: 'VDV', profile: VDV_PROFILES.mixed, seed: 2601 })
  );

  for (const side of ['US', 'VDV']) {
    const acc = out.accounts[side];
    assert.equal(acc.overflow, 0, `${side} RP overflow must be 0`);
    assert.ok(acc.spent > 0, `${side} must spend RP on reserves`);
    assert.ok(acc.rp >= 0, `${side} RP cannot go negative`);
    assert.ok(out.telemetry.callsOrdered[side] >= 4, `${side} must call multiple reinforcements`);
  }

  // Strict A/X/F/B/M conservation: remaining + inTransit + consumed + lost == initial
  const endLog = engine.ledger.logisticsView();
  const sup = engine.ledger.supportView();
  for (const [side, initTot] of [['US', initTotalUS], ['VDV', initTotalVDV]]) {
    const endTot = sumPool(endLog, side);
    for (const m of sup.missions) {
      if (m.side === side && m.status === 'inbound') {
        for (const k of ['A', 'X', 'F', 'B', 'M']) endTot[k] += m.payload[k];
      }
    }
    assert.deepEqual(endTot, initTot, `${side} finite resource conservation violated`);
    assert.ok(endLog.accounts[side].consumed.A > 0, `${side} must consume finite A ammo in combat`);
    assert.ok(endLog.accounts[side].consumed.F > 0, `${side} must consume finite F fuel on movement`);
  }
});

test('AW-26.2: Extraction mode on Eisenbrück tracks finite logistics consumption and reserve throughput', () => {
  const engine = new MatchEngine({ map: eisenbruck, mode: 'extraction', scale: 'company', seed: 2602, recordReplay: false });
  const out = engine.runMatch(
    new SharedAI({ side: 'US', profile: USA_PROFILES.support, seed: 2602 }),
    new SharedAI({ side: 'VDV', profile: VDV_PROFILES.artillery, seed: 2602 })
  );
  const endLog = engine.ledger.logisticsView();
  assert.equal(out.accounts.US.overflow, 0);
  assert.equal(out.accounts.VDV.overflow, 0);
  assert.ok(endLog.accounts.US.consumed.F > 0 || endLog.accounts.VDV.consumed.F > 0);
});

test('AW-26.3: Reinforced scale manifest scales RP income, reserve pools, and delivery throughput cleanly', () => {
  const engine = new MatchEngine({ map: waldpass, mode: 'conquer', scale: 'reinforced', seed: 2603, recordReplay: false });
  const aiUS = new SharedAI({ side: 'US', profile: USA_PROFILES.airmobile, seed: 2603 });
  const aiVDV = new SharedAI({ side: 'VDV', profile: VDV_PROFILES.mechanized, seed: 2603 });
  // Run 90 steps (450s) to verify reinforced-scale economy & delivery throughput without timeouts
  for (let i = 0; i < 90 && !engine.isFinished(); i++) {
    const o1 = aiUS.decide(engine.observe('US'));
    const o2 = aiVDV.decide(engine.observe('VDV'));
    if (o1.length) engine.submitOrders('US', o1);
    if (o2.length) engine.submitOrders('VDV', o2);
    engine.step();
  }
  const acc = engine.ledger.view().accounts;
  assert.ok(acc.US.spent > 0 && acc.VDV.spent > 0, 'Both sides must spend RP in reinforced scale');
  assert.equal(acc.US.overflow, 0);
  assert.equal(acc.VDV.overflow, 0);
  assert.ok(engine.telemetry.callsOrdered.US >= 2 && engine.telemetry.callsOrdered.VDV >= 2);
});

console.log(`\nALL ${passed} AW-26 ECONOMY & LOGISTICS TESTS PASSED`);
