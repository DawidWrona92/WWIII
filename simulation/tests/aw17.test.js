'use strict';
const assert = require('node:assert/strict');
const waldpass = require('../design/maps/waldpass.json');
const { validateMap, swapMapPositions, bindMapToManifest } = require('../design/map_contract');
const { compileConquer } = require('../design/compile-aw16');
const { FormationLedger } = require('../core/formation_ledger');

let n = 0;
function test(label, fn) {
  fn();
  n++;
  console.log('PASS ' + label);
}

test('Waldpass passes map contract, terrain diversity and dual-mode reachability', () => {
  const report = validateMap(waldpass);
  assert.equal(report.id, 'waldpass');
  assert.equal(report.symmetricControl, false);
  assert.equal(report.sectors, 5);
  assert.equal(report.objectives, 5);
  // Central village has comparable vehicle distance from both spawns
  const dUS = report.distances.vehUS.get('wp-pass-village');
  const dVDV = report.distances.vehVDV.get('wp-pass-village');
  assert(Math.abs(dUS - dVDV) <= 100, `Expected balanced central pass distance, got US=${dUS} VDV=${dVDV}`);
});

test('Waldpass alpine ridge is infantry/air-only while all extraction zones remain vehicle-passable', () => {
  const ridge = waldpass.sites.find(s => s.id === 'wp-north-ridge');
  assert.equal(ridge.vehiclePassable, false);
  assert.equal(ridge.landingEligible, true);
  assert(ridge.elevationM > 900);
  const extSites = waldpass.sites.filter(s => s.extractionObjectiveId);
  assert.equal(extSites.length, 5);
  assert(extSites.every(s => s.vehiclePassable));
});

test('Waldpass position-swap transform is involutive and preserves validity', () => {
  const swapped = swapMapPositions(waldpass);
  const report = validateMap(swapped);
  assert.equal(report.sectors, 5);
  assert.equal(report.objectives, 5);
  assert.deepEqual(swapMapPositions(swapped), waldpass);
});

test('Waldpass binds cleanly to Conquer and Extraction FormationLedger manifests', () => {
  const conqM = bindMapToManifest(compileConquer('company', 'conquer').manifest, waldpass, 'conquer');
  const conqLedger = new FormationLedger(conqM);
  assert.equal(conqLedger.conquerView().sectors.length, 5);

  const extM = bindMapToManifest(compileConquer('company', 'extraction').manifest, waldpass, 'extraction');
  const extLedger = new FormationLedger(extM);
  assert.equal(extLedger.extractionView().objectives.length, 5);
});

console.log('RESULT ' + n + '/' + n);
