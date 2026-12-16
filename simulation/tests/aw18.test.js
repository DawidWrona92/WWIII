'use strict';
const assert = require('node:assert/strict');
const eisenbruck = require('../design/maps/eisenbruck.json');
const { validateMap, swapMapPositions, bindMapToManifest } = require('../design/map_contract');
const { compileConquer } = require('../design/compile-aw16');
const { FormationLedger } = require('../core/formation_ledger');

let n = 0;
function test(label, fn) {
  fn();
  n++;
  console.log('PASS ' + label);
}

test('Eisenbrück passes map contract, bridge/industrial terrain and dual-mode reachability', () => {
  const report = validateMap(eisenbruck);
  assert.equal(report.id, 'eisenbruck');
  assert.equal(report.symmetricControl, false);
  assert.equal(report.sectors, 5);
  assert.equal(report.objectives, 5);
  // Central old town is reachable by vehicles from both spawns with balanced road distance
  assert(Math.abs(report.distances.vehUS.get('eb-old-town') - report.distances.vehVDV.get('eb-old-town')) <= 550);
});

test('Eisenbrück includes bridge chokepoints, urban/industrial cover and helicopter LZs', () => {
  const bridges = eisenbruck.sites.filter(s => s.terrain === 'bridge');
  assert.equal(bridges.length, 2);
  assert(bridges.every(b => b.vehiclePassable && !b.landingEligible && !b.fobEligible));
  const oldTown = eisenbruck.sites.find(s => s.id === 'eb-old-town');
  assert.equal(oldTown.terrain, 'urban');
  assert(oldTown.blocksLos && oldTown.cover >= 70);
  const railyard = eisenbruck.sites.find(s => s.id === 'eb-railyard');
  assert.equal(railyard.terrain, 'industrial');
  assert(railyard.blocksLos && railyard.cover >= 70);
  const lzs = eisenbruck.sites.filter(s => s.landingEligible && s.role !== 'home');
  assert(lzs.length >= 3);
});

test('Eisenbrück position-swap transform is involutive and preserves validity', () => {
  const swapped = swapMapPositions(eisenbruck);
  const report = validateMap(swapped);
  assert.equal(report.sectors, 5);
  assert.equal(report.objectives, 5);
  assert.deepEqual(swapMapPositions(swapped), eisenbruck);
});

test('Eisenbrück binds cleanly to Conquer and Extraction FormationLedger manifests', () => {
  const conqM = bindMapToManifest(compileConquer('company', 'conquer').manifest, eisenbruck, 'conquer');
  const conqLedger = new FormationLedger(conqM);
  assert.equal(conqLedger.conquerView().sectors.length, 5);

  const extM = bindMapToManifest(compileConquer('company', 'extraction').manifest, eisenbruck, 'extraction');
  const extLedger = new FormationLedger(extM);
  assert.equal(extLedger.extractionView().objectives.length, 5);
});

console.log('RESULT ' + n + '/' + n);
