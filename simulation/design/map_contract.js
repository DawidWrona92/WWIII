'use strict';
// AW-17..AW-19: Terrain-aware map contract, connectivity verifier,
// position-swap transform, and FormationLedger manifest binder.
const { CONQUER_TERRAINS, CONQUER_FUNCTIONS } = require('../core/conquer_domain');

const MAP_TERRAINS = ['base', 'road', 'open', 'forest', 'urban', 'industrial', 'alpine_ridge', 'bridge', 'helipad'];
const SURFACES = ['road', 'dirt', 'offroad', 'bridge', 'mountain_trail'];
const ROLES = ['home', 'sector', 'extraction_zone', 'chokepoint', 'lz', 'staging'];
const good = s => typeof s === 'string' && /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}$/.test(s);
const int = (n, min = 0, max = Number.MAX_SAFE_INTEGER) =>
  Number.isSafeInteger(n) && n >= min && n <= max;

function euclideanM(a, b) {
  return Math.floor(Math.hypot(a.x - b.x, a.y - b.y));
}

function shortestDistances(map, startId, { vehicleOnly = false } = {}) {
  const adj = new Map(map.sites.map(s => [s.id, []]));
  const byId = new Map(map.sites.map(s => [s.id, s]));
  for (const e of map.routes) {
    if (vehicleOnly && (!e.vehiclePassable || !byId.get(e.from).vehiclePassable || !byId.get(e.to).vehiclePassable)) {
      continue;
    }
    if (!vehicleOnly && !e.infantryPassable) continue;
    adj.get(e.from).push({ to: e.to, d: e.distanceM });
    adj.get(e.to).push({ to: e.from, d: e.distanceM });
  }
  const dist = new Map([[startId, 0]]);
  const queue = [{ id: startId, d: 0 }];
  while (queue.length) {
    queue.sort((a, b) => a.d - b.d);
    const cur = queue.shift();
    if (cur.d > dist.get(cur.id)) continue;
    for (const edge of adj.get(cur.id)) {
      const nd = cur.d + edge.d;
      if (!dist.has(edge.to) || nd < dist.get(edge.to)) {
        dist.set(edge.to, nd);
        queue.push({ id: edge.to, d: nd });
      }
    }
  }
  return dist;
}

function validateMap(map) {
  if (
    !map ||
    map.schema !== 1 ||
    !good(map.id) ||
    typeof map.name !== 'string' ||
    !map.name ||
    !Array.isArray(map.modes) ||
    !map.modes.length ||
    map.modes.some(m => !['conquer', 'extraction'].includes(m)) ||
    !map.dimensions ||
    !int(map.dimensions.widthM, 200, 50000) ||
    !int(map.dimensions.heightM, 200, 50000) ||
    typeof map.symmetricControl !== 'boolean' ||
    !Array.isArray(map.sites) ||
    !map.sites.length ||
    !Array.isArray(map.routes) ||
    !map.routes.length
  ) {
    throw Error('Invalid map header');
  }

  const { widthM, heightM } = map.dimensions;
  const byId = new Map();
  const sectorIds = new Set();
  const objIds = new Set();

  for (const s of map.sites) {
    if (
      !s ||
      !good(s.id) ||
      byId.has(s.id) ||
      !int(s.x, 0, widthM) ||
      !int(s.y, 0, heightM) ||
      !int(s.elevationM, -500, 5000) ||
      !int(s.radiusM, 10, 2000) ||
      !MAP_TERRAINS.includes(s.terrain) ||
      !int(s.cover, 0, 100) ||
      !int(s.concealment, 0, 100) ||
      typeof s.vehiclePassable !== 'boolean' ||
      typeof s.landingEligible !== 'boolean' ||
      typeof s.fobEligible !== 'boolean' ||
      typeof s.blocksLos !== 'boolean' ||
      !ROLES.includes(s.role)
    ) {
      throw Error('Invalid/duplicate map site ' + s?.id);
    }
    if (s.sector) {
      if (
        !good(s.sector.id) ||
        sectorIds.has(s.sector.id) ||
        !CONQUER_TERRAINS.includes(s.terrain) ||
        !CONQUER_FUNCTIONS.includes(s.sector.sectorFunction) ||
        !int(s.sector.vpRate, 1, 100)
      ) {
        throw Error('Invalid sector metadata on ' + s.id);
      }
      sectorIds.add(s.sector.id);
    }
    if (s.extractionObjectiveId !== undefined && s.extractionObjectiveId !== null) {
      if (!good(s.extractionObjectiveId) || objIds.has(s.extractionObjectiveId) || !s.vehiclePassable) {
        throw Error('Invalid extraction objective on ' + s.id);
      }
      objIds.add(s.extractionObjectiveId);
    }
    byId.set(s.id, s);
  }

  if (!map.spawns || !map.spawns.US || !map.spawns.VDV) throw Error('Missing spawns');
  for (const side of ['US', 'VDV']) {
    const sp = map.spawns[side];
    const home = byId.get(sp.homeSite);
    const dz = byId.get(sp.dropZone);
    if (!home || !dz || !home.vehiclePassable || !home.landingEligible || !dz.vehiclePassable) {
      throw Error('Invalid spawn/dropZone for ' + side);
    }
  }
  if (map.spawns.US.homeSite === map.spawns.VDV.homeSite) throw Error('Shared home site');

  const edgeKeys = new Set();
  for (const e of map.routes) {
    if (
      !e ||
      !byId.has(e.from) ||
      !byId.has(e.to) ||
      e.from === e.to ||
      !SURFACES.includes(e.surface) ||
      typeof e.vehiclePassable !== 'boolean' ||
      typeof e.infantryPassable !== 'boolean' ||
      (!e.vehiclePassable && !e.infantryPassable)
    ) {
      throw Error('Invalid route');
    }
    if (e.via !== undefined) {
      if (!Array.isArray(e.via) || e.via.length === 0 || !e.via.every(p =>
        Array.isArray(p) && p.length === 3 && int(p[0], 0, widthM) &&
        int(p[1], 0, heightM) && int(p[2], -500, 5000))) {
        throw Error('Invalid route waypoints: ' + e.from + '->' + e.to);
      }
      const from = byId.get(e.from), to = byId.get(e.to);
      const points = [[from.x, from.y], ...e.via, [to.x, to.y]];
      let length = 0;
      for (let i = 1; i < points.length; i++) {
        const d = Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]);
        if (d === 0) throw Error('Repeated route waypoint: ' + e.from + '->' + e.to);
        length += d;
      }
      if (e.distanceM < Math.floor(length)) throw Error('Route distance shorter than its waypoints: ' + e.from + '->' + e.to);
    }

    const minD = euclideanM(byId.get(e.from), byId.get(e.to));
    if (!int(e.distanceM, Math.max(1, minD), 100000)) {
      throw Error('Route distance shorter than Euclidean geometry: ' + e.from + '->' + e.to);
    }
    const ek = [e.from, e.to].sort().join('|');
    if (edgeKeys.has(ek)) throw Error('Duplicate route ' + ek);
    edgeKeys.add(ek);
  }

  // Connectivity checks from both spawns
  const infUS = shortestDistances(map, map.spawns.US.homeSite, { vehicleOnly: false });
  const infVDV = shortestDistances(map, map.spawns.VDV.homeSite, { vehicleOnly: false });
  const vehUS = shortestDistances(map, map.spawns.US.homeSite, { vehicleOnly: true });
  const vehVDV = shortestDistances(map, map.spawns.VDV.homeSite, { vehicleOnly: true });

  if (map.modes.includes('conquer') && sectorIds.size < 3) throw Error('Conquer map needs >= 3 sectors');
  if (map.modes.includes('extraction') && objIds.size < 3) throw Error('Extraction map needs >= 3 objectives');

  for (const s of map.sites) {
    if (s.sector) {
      if (!infUS.has(s.id) || !infVDV.has(s.id)) throw Error('Unreachable sector ' + s.id);
    }
    if (s.extractionObjectiveId) {
      if (!vehUS.has(s.id) || !vehVDV.has(s.id)) throw Error('Vehicle-unreachable extraction objective ' + s.id);
    }
  }

  // Strict 180-degree rotational mirror symmetry check for LAB control maps
  if (map.symmetricControl) {
    const byCoord = new Map(map.sites.map(s => [s.x + ',' + s.y, s]));
    const mirrorOf = new Map();
    for (const s of map.sites) {
      const m = byCoord.get((widthM - s.x) + ',' + (heightM - s.y));
      if (!m) throw Error('Symmetric map missing mirror for ' + s.id);
      for (const f of ['elevationM', 'radiusM', 'terrain', 'cover', 'concealment', 'vehiclePassable', 'landingEligible', 'fobEligible', 'blocksLos']) {
        if (s[f] !== m[f]) throw Error('Mirror property mismatch ' + s.id + '/' + m.id + ' field ' + f);
      }
      if ((s.sector?.vpRate ?? null) !== (m.sector?.vpRate ?? null)) {
        throw Error('Mirror VP rate mismatch ' + s.id + '/' + m.id);
      }
      if (Boolean(s.extractionObjectiveId) !== Boolean(m.extractionObjectiveId)) {
        throw Error('Mirror objective mismatch ' + s.id + '/' + m.id);
      }
      mirrorOf.set(s.id, m.id);
    }
    if (mirrorOf.get(map.spawns.US.homeSite) !== map.spawns.VDV.homeSite) {
      throw Error('Symmetric spawns are not mirrored');
    }
    const routeByKey = new Map(map.routes.map(e => [[e.from, e.to].sort().join('|'), e]));
    for (const e of map.routes) {
      const mk = [mirrorOf.get(e.from), mirrorOf.get(e.to)].sort().join('|');
      const me = routeByKey.get(mk);
      if (
        !me ||
        me.distanceM !== e.distanceM ||
        me.surface !== e.surface ||
        me.vehiclePassable !== e.vehiclePassable ||
        me.infantryPassable !== e.infantryPassable
      ) {
        throw Error('Symmetric route mismatch ' + e.from + '->' + e.to);
      }
    }
  }

  return {
    id: map.id,
    sites: map.sites.length,
    routes: map.routes.length,
    sectors: sectorIds.size,
    objectives: objIds.size,
    symmetricControl: map.symmetricControl,
    distances: { infUS, infVDV, vehUS, vehVDV }
  };
}

function swapMapPositions(map) {
  const { widthM, heightM } = map.dimensions;
  const copy = JSON.parse(JSON.stringify(map));
  for (const s of copy.sites) {
    s.x = widthM - s.x;
    s.y = heightM - s.y;
  }
  for (const route of copy.routes) {
    if (route.via) route.via = route.via.map(([x, y, z]) => [widthM - x, heightM - y, z]);
  }
  const us = copy.spawns.US;
  copy.spawns.US = copy.spawns.VDV;
  copy.spawns.VDV = us;
  return copy;
}

function bindMapToManifest(manifest, map, mode) {
  validateMap(map);
  if (!map.modes.includes(mode)) throw Error('Map ' + map.id + ' does not support mode ' + mode);
  const m = JSON.parse(JSON.stringify(manifest));
  m.mapId = map.id;
  if (m.logistics && Array.isArray(m.logistics.depots)) {
    for (const d of m.logistics.depots) {
      if (d.kind === 'home' && map.spawns[d.side]) {
        d.site = map.spawns[d.side].homeSite;
      }
    }
  }
  if (mode === 'conquer' && m.conquer) {
    m.conquer.sectors = map.sites
      .filter(s => s.sector)
      .map(s => ({
        id: s.sector.id,
        site: s.id,
        terrain: s.terrain,
        sectorFunction: s.sector.sectorFunction,
        vpRate: s.sector.vpRate
      }));
  }
  if (mode === 'extraction' && m.extraction) {
    m.extraction.dropZones = { US: map.spawns.US.dropZone, VDV: map.spawns.VDV.dropZone };
    m.extraction.objectives = map.sites
      .filter(s => s.extractionObjectiveId)
      .map(s => ({ id: s.extractionObjectiveId, site: s.id }));
    m.extraction.targetScore = Math.min(m.extraction.targetScore, m.extraction.objectives.length);
  }
  return m;
}

module.exports = { validateMap, swapMapPositions, shortestDistances, bindMapToManifest };
