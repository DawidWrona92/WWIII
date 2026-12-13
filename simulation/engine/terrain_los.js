'use strict';
// Terrain-aware geometry, integer-meter distances, LOS/smoke occlusion,
// elevation/concealment detection, and shortest-path routing over map_contract.js maps.

const SURFACE_SPEED_PCT = Object.freeze({
  road: 100,
  bridge: 90,
  dirt: 75,
  offroad: 55,
  mountain_trail: 50
});

const INFANTRY_SURFACE_PCT = Object.freeze({
  road: 100,
  bridge: 95,
  dirt: 90,
  offroad: 80,
  mountain_trail: 70
});

function distanceM(a, b) {
  return Math.round(Math.hypot(a.x - b.x, a.y - b.y));
}

function pointToSegmentDistSq(px, py, ax, ay, bx, by) {
  const dx = bx - ax;
  const dy = by - ay;
  const lenSq = dx * dx + dy * dy;
  if (lenSq === 0) return (px - ax) * (px - ax) + (py - ay) * (py - ay);
  const t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / lenSq));
  const cx = ax + t * dx;
  const cy = ay + t * dy;
  return (px - cx) * (px - cx) + (py - cy) * (py - cy);
}

// Checks whether line-of-sight between two positions is blocked by intervening
// blocksLos terrain sites or active AW-14 smoke clouds.
// Aircraft (flying) or elevated positions (+100m over obstacle) can see over ground cover.
function hasLos(map, fromPos, toPos, smokeClouds = [], { observerAir = false, targetAir = false } = {}) {
  const dist = distanceM(fromPos, toPos);
  if (dist <= 180) return true;

  // Smoke clouds block ground-to-ground LOS (and partially obscure ground from air)
  for (const cloud of smokeClouds) {
    const r = cloud.radiusM || 180;
    const dSq = pointToSegmentDistSq(cloud.x, cloud.y, fromPos.x, fromPos.y, toPos.x, toPos.y);
    if (dSq <= r * r && !observerAir && !targetAir) return false;
  }

  if (observerAir || targetAir) return true;

  const avgElev = Math.floor(((fromPos.elevationM || 0) + (toPos.elevationM || 0)) / 2);
  for (const s of map.sites) {
    if (!s.blocksLos) continue;
    // Ignore origin/destination sites themselves
    if (distanceM(fromPos, s) <= s.radiusM + 20 || distanceM(toPos, s) <= s.radiusM + 20) continue;
    // High ground sees over lower obstacles
    if (avgElev >= s.elevationM + 90) continue;
    const dSq = pointToSegmentDistSq(s.x, s.y, fromPos.x, fromPos.y, toPos.x, toPos.y);
    if (dSq <= s.radiusM * s.radiusM) return false;
  }
  return true;
}

function detectionRangeM(observerSite, observerProfile, targetSite, targetProfile, { reconBonusPct = 0, targetAir = false } = {}) {
  let base = observerProfile.visionM || 500;
  if (targetAir) return Math.round(base * 1.45);
  const obsElev = observerSite?.elevationM || 0;
  const tgtElev = targetSite?.elevationM || 0;
  const elevBonusPct = Math.max(-15, Math.min(30, Math.floor((obsElev - tgtElev) / 10)));
  const concealment = targetSite ? targetSite.concealment : 20;
  // Stealth/concealment reduces detection range up to 55%
  const concealFactor = Math.max(45, 100 - Math.floor(concealment * 0.65));
  const totalPct = Math.max(30, Math.floor((concealFactor * (100 + elevBonusPct + reconBonusPct)) / 100));
  return Math.max(180, Math.floor((base * totalPct) / 100));
}

function terrainSpeedMps(baseSpeedMps, surface, unitKind) {
  if (unitKind === 'air') return baseSpeedMps;
  const table = (unitKind === 'infantry' || unitKind === 'team') ? INFANTRY_SURFACE_PCT : SURFACE_SPEED_PCT;
  const pct = table[surface] ?? 70;
  return Math.max(1, Math.floor((baseSpeedMps * pct) / 100));
}

// metric 'distance' (default): the shortest way, cross-country stretches included;
// metric 'time': the fastest way, each route weighted by its surface speed (roads win).
function shortestPathSites(map, fromSiteId, toSiteId, { vehicleOnly = false, metric = 'distance' } = {}) {
  if (fromSiteId === toSiteId) return [fromSiteId];
  const byId = new Map(map.sites.map(s => [s.id, s]));
  const adj = new Map(map.sites.map(s => [s.id, []]));
  for (const e of map.routes) {
    if (vehicleOnly && (!e.vehiclePassable || !byId.get(e.from).vehiclePassable || !byId.get(e.to).vehiclePassable)) {
      continue;
    }
    if (!vehicleOnly && !e.infantryPassable) continue;
    const d = metric === 'time' ? (e.distanceM * 100) / (SURFACE_SPEED_PCT[e.surface] ?? 70) : e.distanceM;
    adj.get(e.from).push({ to: e.to, d, surface: e.surface });
    adj.get(e.to).push({ to: e.from, d, surface: e.surface });
  }
  const dist = new Map([[fromSiteId, 0]]);
  const prev = new Map();
  const queue = [{ id: fromSiteId, d: 0 }];
  while (queue.length) {
    queue.sort((a, b) => a.d - b.d);
    const cur = queue.shift();
    if (cur.id === toSiteId) break;
    if (cur.d > dist.get(cur.id)) continue;
    for (const edge of adj.get(cur.id)) {
      const nd = cur.d + edge.d;
      if (!dist.has(edge.to) || nd < dist.get(edge.to)) {
        dist.set(edge.to, nd);
        prev.set(edge.to, cur.id);
        queue.push({ id: edge.to, d: nd });
      }
    }
  }
  if (!dist.has(toSiteId)) return null;
  const path = [];
  let cur = toSiteId;
  while (cur !== undefined) {
    path.push(cur);
    cur = prev.get(cur);
  }
  return path.reverse();
}

function routeBetween(map, a, b) {
  return map.routes.find(e => (e.from === a && e.to === b) || (e.from === b && e.to === a)) || null;
}

function terrainCoverPct(cover) {
  return Math.max(30, 100 - Math.floor(cover * 0.6));
}

function routeCourse(route, from, to) {
  const waypoints = route.via ?? [];
  const intermediates = route.from === from.id ? waypoints : [...waypoints].reverse();
  const points = [[from.x, from.y, from.elevationM], ...intermediates, [to.x, to.y, to.elevationM]];
  const chainage = [0];
  for (let i = 1; i < points.length; i++) {
    chainage.push(chainage[i - 1] + Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]));
  }
  return { points, chainage };
}

function routePosition(course, progress) {
  const { points, chainage } = course;
  const distance = Math.min(1, Math.max(0, progress)) * chainage.at(-1);
  let i = 1;
  while (i < points.length - 1 && distance > chainage[i]) i++;
  const length = chainage[i] - chainage[i - 1];
  const fraction = length === 0 ? 0 : (distance - chainage[i - 1]) / length;
  return points[i - 1].map((value, axis) => Math.round(value + (points[i][axis] - value) * fraction));
}

module.exports = {
  SURFACE_SPEED_PCT,
  distanceM,
  hasLos,
  detectionRangeM,
  terrainSpeedMps,
  terrainCoverPct,
  shortestPathSites,
  routeBetween,
  routeCourse,
  routePosition
};
