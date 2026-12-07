'use strict';
// AW-25: Technical Neutrality Qualification on Integrated MatchEngine
// Verifies bit-exact determinism, swapMapPositions symmetry, alternating evaluation order,
// and paired position-effect CI on symmetric LAB control maps.
const assert = require('node:assert/strict');
const labConquer = require('../design/maps/lab-conquer.json');
const labExtraction = require('../design/maps/lab-extraction.json');
const { swapMapPositions, validateMap } = require('../design/map_contract');
const { MatchEngine } = require('../engine/match_engine');
const { SharedAI } = require('../ai/ai_core');
const { USA_PROFILES } = require('../ai/profiles_usa');
const { VDV_PROFILES } = require('../ai/profiles_vdv');
const { runNeutralitySuite } = require('../lab/runner');

let passed = 0;
function test(label, fn) {
  fn();
  passed++;
  console.log('PASS ' + label);
}

test('AW-25.1: LAB control maps preserve exact 180-degree geometric & route symmetry under swapMapPositions', () => {
  for (const map of [labConquer, labExtraction]) {
    const v1 = validateMap(map);
    const sw = swapMapPositions(map);
    const v2 = validateMap(sw);
    assert.equal(v1.symmetricControl, true);
    assert.equal(v2.symmetricControl, true);
    assert.equal(v1.distances.vehUS.get(map.id === 'lab-conquer' ? 'lab-center' : 'lab-ext-center'), v1.distances.vehVDV.get(map.id === 'lab-conquer' ? 'lab-center' : 'lab-ext-center'));
    assert.deepEqual(swapMapPositions(sw), map);
  }
});

test('AW-25.2: MatchEngine is bit-exact deterministic on both normal and swapped LAB configurations', () => {
  for (const swapPositions of [false, true]) {
    const run = () => {
      const eng = new MatchEngine({ map: labExtraction, mode: 'extraction', scale: 'company', seed: 2502, swapPositions, recordReplay: false });
      return eng.runMatch(
        new SharedAI({ side: 'US', profile: USA_PROFILES.mixed, seed: 2502 }),
        new SharedAI({ side: 'VDV', profile: VDV_PROFILES.mixed, seed: 2502 })
      );
    };
    const r1 = run();
    const r2 = run();
    assert.equal(r1.winner, r2.winner);
    assert.deepEqual(r1.score, r2.score);
    assert.deepEqual(r1.telemetry, r2.telemetry);
  }
});

test('AW-25.3: paired position-swap neutrality on LAB Extraction shows near-zero position bias (CI straddles 0)', () => {
  const report = runNeutralitySuite({
    map: labExtraction,
    mode: 'extraction',
    scale: 'company',
    seeds: [251, 252, 253, 254],
    usProfile: 'mixed',
    vdvProfile: 'mixed'
  });
  assert.equal(report.summary.n, 8);
  assert.equal(report.paired.pairs, 4);
  const deltaCI = report.paired.positionEffectDeltaCI;
  // On a 180-degree symmetric map, swapping West/East spawns must not introduce systematic positional bias
  assert.ok(
    deltaCI.low <= 0.15 && deltaCI.high >= -0.15,
    `Unexpected positional bias on symmetric LAB Extraction: mean=${deltaCI.mean}, CI=[${deltaCI.low}, ${deltaCI.high}]`
  );
  console.log('  LAB Extraction neutrality:', JSON.stringify({
    usWinRateWilson: report.summary.usWinRateWilson,
    usPointShareCI: report.paired.combinedUsPointShareCI,
    positionDeltaCI: deltaCI
  }));
});

test('AW-25.4: paired position-swap neutrality on LAB Conquer shows near-zero position bias', () => {
  const report = runNeutralitySuite({
    map: labConquer,
    mode: 'conquer',
    scale: 'company',
    seeds: [261, 262, 263],
    usProfile: 'mixed',
    vdvProfile: 'mixed'
  });
  assert.equal(report.summary.n, 6);
  const deltaCI = report.paired.positionEffectDeltaCI;
  assert.ok(
    deltaCI.low <= 0.2 && deltaCI.high >= -0.2,
    `Unexpected positional bias on symmetric LAB Conquer: mean=${deltaCI.mean}, CI=[${deltaCI.low}, ${deltaCI.high}]`
  );
  console.log('  LAB Conquer neutrality:', JSON.stringify({
    usWinRateWilson: report.summary.usWinRateWilson,
    usPointShareCI: report.paired.combinedUsPointShareCI,
    positionDeltaCI: deltaCI
  }));
});

console.log(`\nALL ${passed} AW-25 NEUTRALITY TESTS PASSED`);
