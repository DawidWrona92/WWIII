'use strict';
const assert = require('node:assert/strict');
const labConquer = require('../design/maps/lab-conquer.json');
const labExtraction = require('../design/maps/lab-extraction.json');
const { validateMap, swapMapPositions, bindMapToManifest } = require('../design/map_contract');
const { compileConquer } = require('../design/compile-aw16');
const { FormationLedger } = require('../core/formation_ledger');

let n = 0;
function test(label, fn) {
  fn();
  n++;
  console.log('PASS ' + label);
}

test('LAB Conquer and LAB Extraction pass strict 180-degree geometric symmetry validation', () => {
  const rConq = validateMap(labConquer);
  assert.equal(rConq.symmetricControl, true);
  assert.equal(rConq.sectors, 5);
  assert.equal(rConq.distances.vehUS.get('lab-center'), rConq.distances.vehVDV.get('lab-center'));

  const rExt = validateMap(labExtraction);
  assert.equal(rExt.symmetricControl, true);
  assert.equal(rExt.objectives, 5);
  assert.equal(rExt.distances.vehUS.get('lab-ext-center'), rExt.distances.vehVDV.get('lab-ext-center'));
});

test('LAB position-swap preserves exact mirrored shortest-path distance multisets', () => {
  for (const map of [labConquer, labExtraction]) {
    const a = validateMap(map);
    const swapped = swapMapPositions(map);
    const b = validateMap(swapped);
    const sorted = m => [...m.values()].sort((x, y) => x - y);
    assert.deepEqual(sorted(a.distances.vehUS), sorted(a.distances.vehVDV));
    assert.deepEqual(sorted(a.distances.infUS), sorted(a.distances.infVDV));
    assert.deepEqual(sorted(a.distances.vehUS), sorted(b.distances.vehUS));
    assert.deepEqual(swapMapPositions(swapped), map);
  }
});

test('any asymmetry in LAB control maps is rejected by validateMap()', () => {
  for (const mutate of [
    m => (m.sites.find(s => s.id === 'lab-nw').cover = 99),
    m => (m.sites.find(s => s.id === 'lab-nw').elevationM = 777),
    m => (m.sites.find(s => s.id === 'lab-nw').sector.vpRate = 5),
    m => (m.routes[0].distanceM += 50)
  ]) {
    const bad = JSON.parse(JSON.stringify(labConquer));
    mutate(bad);
    assert.throws(() => validateMap(bad));
  }
});

test('LAB maps bind cleanly to Conquer and Extraction FormationLedger manifests', () => {
  const conqM = bindMapToManifest(compileConquer('company', 'conquer').manifest, labConquer, 'conquer');
  const conqLedger = new FormationLedger(conqM);
  assert.equal(conqLedger.conquerView().sectors.length, 5);
  assert.throws(() => bindMapToManifest(compileConquer('company', 'extraction').manifest, labConquer, 'extraction'));

  const extM = bindMapToManifest(compileConquer('company', 'extraction').manifest, labExtraction, 'extraction');
  const extLedger = new FormationLedger(extM);
  assert.equal(extLedger.extractionView().objectives.length, 5);
  assert.throws(() => bindMapToManifest(compileConquer('company', 'conquer').manifest, labExtraction, 'conquer'));
});

console.log('RESULT ' + n + '/' + n);
