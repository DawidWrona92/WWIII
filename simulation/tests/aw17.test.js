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

test('Waldpass footpaths shorten the way on foot only, and local routes keep the surface rules', () => {
  const { shortestDistances } = require('../design/map_contract');
  const { terrainSpeedMps, routeCourse, routePosition } = require('../engine/terrain_los');
  const footpaths = new Set(waldpass.sites.filter(site => site.local && !site.vehiclePassable).map(site => site.id));
  assert(footpaths.size > 0);
  const roads = { ...waldpass, sites: waldpass.sites.filter(site => !footpaths.has(site.id)),
    routes: waldpass.routes.filter(route => !footpaths.has(route.from) && !footpaths.has(route.to)) };
  for (const spawn of Object.values(waldpass.spawns)) {
    for (const vehicleOnly of [false, true]) {
      const current = shortestDistances(waldpass, spawn.homeSite, { vehicleOnly });
      for (const [site, distance] of shortestDistances(roads, spawn.homeSite, { vehicleOnly })) {
        assert(vehicleOnly ? current.get(site) === distance : current.get(site) <= distance, site);
      }
    }
  }
  assert(terrainSpeedMps(20,'road','vehicle') > terrainSpeedMps(20,'dirt','vehicle'));
  assert(terrainSpeedMps(20,'dirt','vehicle') > terrainSpeedMps(20,'offroad','vehicle'));
  for (const map of [waldpass, swapMapPositions(waldpass)]) {
    const route = map.routes.find(edge => edge.to === 'wp-holzweg');
    const a = map.sites.find(site => site.id === route.from);
    const b = map.sites.find(site => site.id === route.to);
    const forward = routeCourse(route, a, b);
    const reverse = routeCourse(route, b, a);
    assert.deepEqual(routePosition(forward,0), [a.x,a.y,a.elevationM]);
    assert.deepEqual(routePosition(forward,1), [b.x,b.y,b.elevationM]);
    assert.deepEqual(routePosition(forward,0.25), routePosition(reverse,0.75));
  }
});

test('Both sides can take the footpaths, vehicles cannot, after a start swap', () => {
  const { MatchEngine } = require('../engine/match_engine');
  for (const swapPositions of [false, true]) {
    const match = new MatchEngine({map:waldpass, mode:'conquer', swapPositions, recordReplay:false});
    for (const side of ['US','VDV']) {
      const units = match.observe(side).ownUnits;
      const infantry = units.find(unit => unit.kind === 'infantry');
      const vehicle = units.find(unit => unit.kind === 'vehicle');
      const targetSite = side === 'US' ? 'wp-seeweg' : 'wp-sattelweg';
      const order = unit => ({type:'move',unitId:unit.id,targetSite});
      const [denied, accepted] = match.submitOrders(side,[order(vehicle), order(infantry)]);
      assert.equal(denied.reason,'NO_PASSABLE_ROUTE');
      assert(accepted.ok, JSON.stringify(accepted));
    }
    for (let i=0;i<130;i++) match.step();
    assert(match.observe('US').ownUnits.some(unit => unit.site === 'wp-seeweg'));
    assert(match.observe('VDV').ownUnits.some(unit => unit.site === 'wp-sattelweg'));
  }
});

test('Waldpass local woodland anchors use the existing cover and detection models', () => {
  const { detectionRangeM, hasLos, terrainCoverPct } = require('../engine/terrain_los');
  const sites = new Map(waldpass.sites.map(s => [s.id,s]));
  const woods = sites.get('wp-holzweg');
  const open = sites.get('wp-seeweg');
  // Cover and concealment are measured from the 3D bake (contract_sync.py), not authored per class.
  assert(woods.cover > open.cover && woods.concealment > open.concealment);
  assert(terrainCoverPct(woods.cover) < terrainCoverPct(open.cover));
  const observer = { elevationM: woods.elevationM };
  const sameGrade = { ...open, elevationM: woods.elevationM };
  assert(detectionRangeM(observer,{visionM:700},woods,{}) <
         detectionRangeM(observer,{visionM:700},sameGrade,{}));
  const a = {x:woods.x-290,y:woods.y,elevationM:woods.elevationM};
  const b = {x:woods.x+290,y:woods.y,elevationM:woods.elevationM};
  assert(!hasLos(waldpass,a,b));
  assert(hasLos(waldpass,a,b,[],{observerAir:true}));
});

test('US and VDV vehicles both reach the forest road in Extraction', () => {
  // Routing only: the enemy base would engage a lone vehicle, so the trip is checked by path and speed.
  const { MatchEngine } = require('../engine/match_engine');
  const { terrainSpeedMps } = require('../engine/terrain_los');
  const { getCombatProfile } = require('../engine/combat_profiles');
  for (const side of ['US','VDV']) {
    const match = new MatchEngine({map:waldpass, mode:'extraction', recordReplay:false});
    const vehicle = match.observe(side).ownUnits.find(unit => unit.kind === 'vehicle');
    const [order] = match.submitOrders(side,[{type:'move',unitId:vehicle.id,targetSite:'wp-holzweg'}]);
    assert(order.ok, JSON.stringify(order));
    match.step();
    const { path } = match.phys.get(vehicle.id);
    const { speedMps } = getCombatProfile(vehicle.type);
    assert.equal(path.at(-1), 'wp-holzweg');
    let seconds = 0;
    for (let i = 1; i < path.length; i++) {
      const edge = waldpass.routes.find(r => (r.from === path[i-1] && r.to === path[i]) || (r.to === path[i-1] && r.from === path[i]));
      assert(edge && edge.vehiclePassable, `${path[i-1]} -> ${path[i]}`);
      seconds += edge.distanceM / terrainSpeedMps(speedMps, edge.surface, 'vehicle');
    }
    assert(seconds <= 130 * match.stepSeconds, `${side} ${Math.round(seconds)} s`);
  }
});

console.log('RESULT ' + n + '/' + n);
