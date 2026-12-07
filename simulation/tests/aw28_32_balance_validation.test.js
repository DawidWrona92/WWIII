'use strict';
// AW-28..AW-32: Balance Validation & Simulation Lab Pipeline Tests
// Verifies statistical helpers (Wilson 95% CI, deterministic paired bootstrap CI),
// 4x4 Doctrine Matrix runner (AW-28), Dominant Strategy analyzer (AW-29),
// Underused Unit diagnostics (AW-30), and Holdout validation pipeline (AW-32).
const assert = require('node:assert/strict');
const labExtraction = require('../design/maps/lab-extraction.json');
const { wilsonInterval, bootstrapMeanCI, summarizeOutcomes, pairedDiffStats } = require('../lab/stats');
const { runDoctrineMatrix, analyzeDominantStrategies, analyzeUnderusedUnits, runNeutralitySuite } = require('../lab/runner');

let passed = 0;
function test(label, fn) {
  fn();
  passed++;
  console.log('PASS ' + label);
}

test('AW-28/32 stats: Wilson 95% CI and deterministic paired bootstrap CI behave accurately', () => {
  const w50 = wilsonInterval(50, 100);
  assert.equal(w50.p, 0.5);
  assert.ok(w50.low > 0.39 && w50.low < 0.42);
  assert.ok(w50.high > 0.58 && w50.high < 0.61);

  const b1 = bootstrapMeanCI([0.4, 0.5, 0.6, 0.5, 0.55, 0.45], { iterations: 500, seed: 42 });
  const b2 = bootstrapMeanCI([0.4, 0.5, 0.6, 0.5, 0.55, 0.45], { iterations: 500, seed: 42 });
  assert.deepEqual(b1, b2, 'Bootstrap CI must be deterministic for fixed seed');
  assert.equal(b1.mean, 0.5);
  assert.ok(b1.low < b1.mean && b1.high > b1.mean);

  const sum = summarizeOutcomes([
    { winner: 'US', score: { US: 3, VDV: 1 } },
    { winner: 'VDV', score: { US: 1, VDV: 3 } }
  ]);
  assert.equal(sum.usWinRateWilson.p, 0.5);
  assert.equal(sum.usPointShareBootstrap.mean, 0.5);

  const pd = pairedDiffStats([
    { normal: { score: { US: 3, VDV: 1 } }, swapped: { score: { US: 1, VDV: 3 } } }
  ]);
  assert.equal(pd.combinedUsPointShareCI.mean, 0.5);
});

test('AW-28..AW-30: 4x4 Doctrine Matrix runner produces complete matrix, dominant-strategy report, and 50-card usage diagnostics', () => {
  const matrix = runDoctrineMatrix({
    map: labExtraction,
    mode: 'extraction',
    scale: 'company',
    seeds: [2801],
    swapPositions: false
  });
  assert.equal(matrix.totalMatches, 16, '4x4 matrix with 1 seed must execute 16 matches');
  assert.equal(Object.keys(matrix.cells).length, 4);
  for (const us of Object.keys(matrix.cells)) {
    assert.equal(Object.keys(matrix.cells[us]).length, 4);
  }
  assert.equal(matrix.cardUsage.length, 50, 'Card usage report must cover all 50 AW-06 cards');

  const dom = analyzeDominantStrategies(matrix);
  assert.equal(dom.usProfiles.length, 4);
  assert.equal(dom.vdvProfiles.length, 4);
  assert.ok(Array.isArray(dom.dominantFound));

  const under = analyzeUnderusedUnits(matrix);
  assert.equal(under.totalCards, 50);
  assert.equal(under.healthyCount + under.underusedCount, 50);
  assert.ok(under.healthyCount > 0, 'Active combat & transport units must register healthy usage');
});

test('AW-32: Holdout validation on unseen seeds executes cleanly with Wilson & bootstrap CIs', () => {
  const holdout = runNeutralitySuite({
    map: labExtraction,
    mode: 'extraction',
    scale: 'company',
    seeds: [9101, 9102],
    usProfile: 'mixed',
    vdvProfile: 'mixed'
  });
  assert.equal(holdout.summary.n, 4);
  assert.ok(holdout.summary.usWinRateWilson.low >= 0 && holdout.summary.usWinRateWilson.high <= 1);
  assert.ok(holdout.paired.combinedUsPointShareCI.low >= 0 && holdout.paired.combinedUsPointShareCI.high <= 1);
});

console.log(`\nALL ${passed} AW-28..AW-32 BALANCE VALIDATION PIPELINE TESTS PASSED`);
