'use strict';
// Visibility grid shared by the simulation and the game screen (I3f).
//
// Baked from the map by godot/waldpass/source/visibility.py: per cell the ground height, how high
// its obstacle reaches (roof, forest canopy) and what a unit standing there can hide in. Sight lines
// are traced through these cells; the target cell's kind sets how close an enemy must be to spot it.
// The game asks the same functions (through the bridge) to draw what a unit sees, so the picture and
// the simulation agree exactly.

const fs = require('fs');
const path = require('path');

const KIND = { open: 0, foliage: 1, forest: 2, building: 3, buildingEdge: 4 };
// Share of the observer's vision at which a target in this kind of cell is spotted.
// Buildings: a squad inside stays hidden almost to the last moment (10% of vision, at least MIN_DETECT_M).
const CONCEAL_PCT = [100, 50, 30, 10, 10];
const PRONE_PCT = 75;
const FOREST_DENSITY_PER_CELL = 0.34; // about three cells (24 m) of trees block sight
const EYE_M = { infantry: 1.8, vehicle: 2.6 };
const TARGET_M = 1.4;
const FIRED_REVEAL_S = 10; // a unit that fired lately gives its position away
const FIRED_PCT = 75;
const MOVING_BONUS_PCT = 20;
const VEHICLE_BONUS_PCT = 15; // a vehicle is harder to hide than a squad
const MIN_DETECT_M = 60;
const NEAR_M = 12;

const CACHE = new Map();

function loadVisibility(mapId) {
  if (CACHE.has(mapId)) return CACHE.get(mapId);
  const file = path.join(__dirname, '..', 'design', 'maps', mapId + '.visibility.json');
  let data = null;
  if (fs.existsSync(file)) {
    const raw = JSON.parse(fs.readFileSync(file, 'utf8'));
    const bytes = key => Buffer.from(raw[key], 'base64');
    const groundBuf = bytes('groundDm');
    data = {
      cellM: raw.cellM,
      columns: raw.columns,
      rows: raw.rows,
      ground: new Uint16Array(groundBuf.buffer.slice(groundBuf.byteOffset, groundBuf.byteOffset + groundBuf.length)),
      top: new Uint8Array(bytes('topM')),
      kind: new Uint8Array(bytes('kind')),
      courses: raw.courses || []
    };
  }
  CACHE.set(mapId, data);
  return data;
}

class VisibilityGrid {
  // mirrored: the match swapped positions (map rotated 180°), so grid lookups mirror too.
  constructor(data, { widthM, heightM, mirrored = false }) {
    this.data = data;
    this.widthM = widthM;
    this.heightM = heightM;
    this.mirrored = mirrored;
  }

  static forMap(map, { mirrored = false } = {}) {
    const data = loadVisibility(map.id);
    return data ? new VisibilityGrid(data, { ...map.dimensions, mirrored }) : null;
  }

  cellIndex(x, y) {
    const d = this.data;
    if (this.mirrored) {
      x = this.widthM - x;
      y = this.heightM - y;
    }
    const col = Math.min(d.columns - 1, Math.max(0, Math.floor(x / d.cellM)));
    const row = Math.min(d.rows - 1, Math.max(0, Math.floor(y / d.cellM)));
    return row * d.columns + col;
  }

  groundM(x, y) {
    return this.data.ground[this.cellIndex(x, y)] / 10;
  }

  kindAt(x, y) {
    return this.data.kind[this.cellIndex(x, y)];
  }

  // Can an eye at `from` see a target at `to`? Own cells never block (a squad sees out of its house
  // and a target is seen at the edge of its wood). Terrain or a roof across the line blocks it;
  // forest thins it until about three cells of trees hide everything behind.
  sightLine(from, to, { eyeM = EYE_M.infantry, targetM = TARGET_M } = {}) {
    const d = this.data;
    const a = this.cellIndex(from.x, from.y);
    const b = this.cellIndex(to.x, to.y);
    if (a === b) return { visible: true };
    const za = d.ground[a] / 10 + eyeM;
    const zb = d.ground[b] / 10 + targetM;
    const dist = Math.hypot(to.x - from.x, to.y - from.y);
    const steps = Math.max(2, Math.ceil(dist / (d.cellM / 3)));
    let density = 0;
    let last = a;
    for (let i = 1; i < steps; i++) {
      const t = i / steps;
      const c = this.cellIndex(from.x + (to.x - from.x) * t, from.y + (to.y - from.y) * t);
      if (c === last || c === b) continue;
      last = c;
      // The ground right around the eye and the target does not block: a soldier steps to the crest or
      // the corner (half a cell to a cell and a half around each end).
      if (t * dist < NEAR_M || (1 - t) * dist < NEAR_M) continue;
      const h = za + (zb - za) * t;
      const ground = d.ground[c] / 10;
      if (ground > h) return { visible: false, by: 'terrain', at: t };
      const top = d.top[c];
      if (top && ground + top > h) {
        if (d.kind[c] === KIND.building) return { visible: false, by: 'building', at: t };
        density += FOREST_DENSITY_PER_CELL;
        if (density >= 1) return { visible: false, by: 'forest', at: t };
      }
    }
    return { visible: true };
  }

  // How close an enemy must be before this observer spots it, given where the enemy stands.
  detectionRangeM(observer, observerProfile, target, targetProfile, opts = {}) {
    const { reconBonusPct = 0, targetAir = false, targetMoving = false, targetFired = false, targetProne = false } = opts;
    const base = observerProfile.visionM || 500;
    if (targetAir) return Math.round(base * 1.45);
    const elevBonusPct = Math.max(-15, Math.min(30, Math.floor((this.groundM(observer.x, observer.y) - this.groundM(target.x, target.y)) / 10)));
    let pct = CONCEAL_PCT[this.kindAt(target.x, target.y)] ?? 100;
    if (targetProfile && targetProfile.armorClass !== 'infantry') pct = Math.min(100, pct + VEHICLE_BONUS_PCT);
    if (targetMoving) pct = Math.min(100, pct + MOVING_BONUS_PCT);
    if (targetProne) pct = Math.floor((pct * PRONE_PCT) / 100); // I5: lying soldiers are seen closer
    if (targetFired) pct = Math.max(pct, FIRED_PCT);
    return Math.max(MIN_DETECT_M, Math.floor((base * pct * (100 + elevBonusPct + reconBonusPct)) / 10000));
  }

  // A deterministic standing place inside a site for a unit that was given none: the best hiding
  // cell near the centre that no own unit already holds (squads take building edges and woods first).
  pickSpot(site, taken, { vehicle = false } = {}) {
    const d = this.data;
    const reach = site.radiusM * 0.6;
    const rank = vehicle ? [1, 2, 3, -9, 2] : [0, 2, 3, -9, 4];
    let best = null;
    const r = Math.ceil(reach / d.cellM);
    const centreCol = Math.floor(site.x / d.cellM);
    const centreRow = Math.floor(site.y / d.cellM);
    for (let dr = -r; dr <= r; dr++) {
      for (let dc = -r; dc <= r; dc++) {
        const x = (centreCol + dc + 0.5) * d.cellM;
        const y = (centreRow + dr + 0.5) * d.cellM;
        const off = Math.hypot(x - site.x, y - site.y);
        if (off > reach || x < 0 || y < 0 || x > this.widthM || y > this.heightM) continue;
        const kind = this.kindAt(x, y);
        let score = rank[kind] - off / 40;
        for (const p of taken) if (Math.hypot(p.x - x, p.y - y) < 14) score -= 6;
        if (!best || score > best.score) best = { x: Math.round(x), y: Math.round(y), score };
      }
    }
    return best ? { x: best.x, y: best.y } : { x: site.x, y: site.y };
  }

  // The route as drawn by the game, keyed "from|to", when the bake has it.
  courses() {
    const out = new Map();
    for (const c of this.data.courses) {
      const pts = this.mirrored ? c.points.map(([x, y, z]) => [this.widthM - x, this.heightM - y, z]) : c.points;
      out.set(c.from + '|' + c.to, pts);
    }
    return out;
  }
}

module.exports = { KIND_UNCERTAIN: new Set([KIND.building, KIND.buildingEdge]), VisibilityGrid, loadVisibility, KIND, CONCEAL_PCT, EYE_M, FIRED_REVEAL_S };
