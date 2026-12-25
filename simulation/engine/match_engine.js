'use strict';
// Terrain-aware deterministic match simulator built directly on top of
// FormationLedger + VersionedStore + map_contract.js (AW-02..AW-19).
// Acts as the trusted physical host: resolves movement along terrain routes,
// helicopter flights, LOS/elevation/concealment/smoke Fog-of-War, finite-ammo
// combat, individual casualties/medevac, equipment faults/repairs, XP awards,
// off-map support, Conquer sectors, and Extraction objectives.
const { FormationLedger } = require('../core/formation_ledger');
const { compileConquer } = require('../design/compile-aw16');
const { validateMap, swapMapPositions, bindMapToManifest } = require('../design/map_contract');
const { getCombatProfile } = require('./combat_profiles');
const { PRNG } = require('./prng');
const {
  SURFACE_SPEED_PCT,
  distanceM,
  hasLos,
  detectionRangeM,
  terrainSpeedMps,
  shortestPathSites,
  routeBetween,
  routeCourse,
  routePosition
} = require('./terrain_los');
const { VisibilityGrid, EYE_M, FIRED_REVEAL_S, KIND_UNCERTAIN } = require('./visibility_grid');
const { hitChanceBps } = require('./fire_model');
const { cards: CATALOG } = require('../design/unit-catalog-aw06.json');
const CARD_BY_TYPE = new Map(CATALOG.map(c => [c.id, c]));

const SIDES = ['US', 'VDV'];
const SMOKE_DURATION_S = 40;
const RETURN_FIRE_MEMORY_S = 20; // a unit on return fire answers for this long after being shot at
// Fire discipline (I5b): the least chance of a hit worth a round, and the same when the unit is being shot at.
const FIRE_MIN_BPS = 800;
// One pack of ammunition (A in the ledger) is several aimed salvos of small arms or bursts of a machine gun: the
// engine opens a pack on the first salvo and counts the rest (rockets, grenades and missiles, X, are one each).
const SALVOS_PER_PACK = { engage: 3, support_fire: 2 };
// Taking a sector is a tug of war (I5b, as in Company of Heroes): the bar runs from -100 (VDV) to +100 (US); every
// soldier of a squad that can take ground pulls it CAPTURE_PER_MAN_S a second, the stronger side wins the pull (at
// most CAPTURE_MAX_PER_S). Past the middle the owner loses the sector; at the end the puller takes it, once no enemy
// fighting troops are left there.
const CAPTURE_PER_MAN_S = 0.5;
const CAPTURE_MAX_PER_S = 8;
// The same tug of war over a crate in Extraction, quicker (loading, not taking ground): everyone of a side at the
// place pulls, drivers too; a side loads it once the bar is full on its end (two lone trucks hold each other).
const CRATE_PER_MAN_S = 2;
const CRATE_MAX_PER_S = 10;
const FIRE_MIN_UNDER_FIRE_BPS = 500;
const SMOKE_RADIUS_M = 200;
// I5: the shot. Cover of a place by what stands there (visibility grid kind: open, foliage, forest, building, building
// edge), raised by the measured cover of the site (walls, ditches, rubble) where the unit stands at a site.
const GRID_COVER = Object.freeze([10, 30, 50, 70, 60]);
const POSTURE_COVER = Object.freeze({ stand: 0, crouch: 10, prone: 20, moving: 0 });
const MAX_COVER = 90;
// Craters of big shells: a squad halted within reach of one lies in it. One hole does not take in the whole squad, two do.
const CRATER_REACH_M = 6;
const CRATER_COVER = Object.freeze([0, 40, 50]);
const CRATER_APART_M = 5;            // a shell that lands closer to an old crater only churns it up
const MAX_CRATERS = 80;
const MOVING_REACH_PCT = Object.freeze({ infantry: 40, vehicle: 100 });    // soldiers on the move shoot only close
const SUPPRESSION_DECAY_PER_S = 1;   // pressure fades when nobody shoots at the unit
const DISMOUNT_M = 9;                // from the middle of a vehicle to the middle of the squad that got out
const TOW_LENGTH_M = 7;               // from the middle of the vehicle to the axle of the gun it pulls
// A vehicle with a gun on the hook drives this part of its speed.
const TOWING_SPEED_PCT = 75;
const SUPPRESSION_PIN = 65;          // from here soldiers keep their heads down: no fire, crawl when moving
const PINNED_SPEED_PCT = 40;
const ENGAGED_S = 20;                // fired or under fire this recently: the squad takes its fighting posture
const HUNT_COVER_REACH_M = 30;       // a hunting squad that meets the enemy goes to the best cover this close
const MANIFEST_CACHE = new Map();

function getCompiledManifest(scale, mode) {
  const key = scale + ':' + mode;
  if (!MANIFEST_CACHE.has(key)) {
    MANIFEST_CACHE.set(key, compileConquer(scale, mode, 1985).manifest);
  }
  return structuredClone(MANIFEST_CACHE.get(key));
}

class MatchEngine {
  constructor({ map, mode = 'conquer', scale = 'company', seed = 1985, swapPositions = false, stepSeconds = 5, recordReplay = true, craters = [] }) {
    if (!['conquer', 'extraction'].includes(mode)) throw Error('Invalid mode ' + mode);
    if (!['company', 'reinforced', 'battalion'].includes(scale)) throw Error('Invalid scale ' + scale);
    this.baseMap = swapPositions ? swapMapPositions(map) : JSON.parse(JSON.stringify(map));
    validateMap(this.baseMap);
    this.map = this.baseMap;
    this.sitesById = new Map(this.map.sites.map(s => [s.id, s]));
    this.localCourses = new Map();
    // Maps with a baked visibility grid (I3f): sight, concealment and standing places come from the
    // terrain itself, and every route follows the road the game draws. Other maps keep the coarse rules.
    this.vis = VisibilityGrid.forMap(this.map, { mirrored: Boolean(swapPositions) });
    if (this.vis) {
      for (const [key, points] of this.vis.courses()) {
        const [from, to] = key.split('|');
        if (!this.sitesById.has(from) || !this.sitesById.has(to)) continue;
        const chainage = [0];
        for (let i = 1; i < points.length; i++) {
          chainage.push(chainage[i - 1] + Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]));
        }
        const back = points.slice().reverse();
        const backChain = back.map((_, i) => chainage.at(-1) - chainage[points.length - 1 - i]);
        this.localCourses.set(from + '|' + to, { points, chainage });
        this.localCourses.set(to + '|' + from, { points: back, chainage: backChain });
      }
    }
    for (const route of this.map.routes) {
      if (!route.via || this.localCourses.has(route.from + '|' + route.to)) continue;
      const a = this.sitesById.get(route.from);
      const b = this.sitesById.get(route.to);
      this.localCourses.set(a.id + '|' + b.id, routeCourse(route, a, b));
      this.localCourses.set(b.id + '|' + a.id, routeCourse(route, b, a));
    }
    this.mode = mode;
    this.scale = scale;
    this.seed = seed >>> 0;
    this.swapPositions = Boolean(swapPositions);
    this.stepSeconds = stepSeconds;
    this.recordReplay = Boolean(recordReplay);
    this.prng = new PRNG(this.seed);

    const bound = bindMapToManifest(getCompiledManifest(scale, mode), this.map, mode);
    this.ledger = new FormationLedger(bound);

    this.phys = new Map();
    this.smokeClouds = [];
    // Craters: {x, y, radiusM}. `craters` are those already on the map (the shelling before the battle); big shells add
    // more. Where a shell falls has its own dice, so the rest of the match rolls as it would without craters.
    this.craters = [];
    this.shellPrng = new PRNG(this.seed ^ 0x5e11);
    for (const c of craters) this.#addCrater(c.x, c.y, c.radiusM);
    this.spotted = { US: new Set(), VDV: new Set() };
    this.pendingDeliveries = new Map(); // unitId -> { target, epoch, revision }
    this.supplyJobs = new Map(); // carrierId -> field supply job in progress (I5b)
    this.captureBar = new Map(); // sectorId -> -100 (VDV) .. +100 (US), the tug of war for the sector (I5b)
    this.crateBar = new Map(); // objectiveId -> -100 (VDV) .. +100 (US), the tug of war over a crate (I5b)
    this.fireEvents = [];
    // What each hit did, for the game's animations (I4); kept out of the replay frames, so the Lab hash is unchanged.
    this.hitEvents = [];
    this.replay = [];
    this.telemetry = {
      ordersIssued: { US: 0, VDV: 0 },
      ordersAccepted: { US: 0, VDV: 0 },
      ordersRejected: { US: 0, VDV: 0 },
      rejectedReasons: { US: {}, VDV: {} },
      shotsFired: { US: 0, VDV: 0 },
      hits: { US: 0, VDV: 0 },
      woundsInflicted: { US: 0, VDV: 0 },
      killsInflicted: { US: 0, VDV: 0 },
      faultsInflicted: { US: 0, VDV: 0 },
      unitsLost: { US: 0, VDV: 0 },
      callsOrdered: { US: 0, VDV: 0 },
      smokeUsed: { US: 0, VDV: 0 },
      airdropsUsed: { US: 0, VDV: 0 },
      resupplies: { US: 0, VDV: 0 },
      captures: { US: 0, VDV: 0 },
      repairsDone: { US: 0, VDV: 0 },
      medevacsDone: { US: 0, VDV: 0 },
      airliftsDone: { US: 0, VDV: 0 },
      unitStats: {}
    };

    // Place all initial active units at their side's homeSite
    for (const u of this.ledger.view().units) {
      const st = this.#unitStat(u.type);
      const prof = getCombatProfile(u.type);
      const home = this.sitesById.get(this.map.spawns[u.side].homeSite);
      this.phys.set(u.id, {
        x: home.x,
        y: home.y,
        elevationM: home.elevationM,
        path: [],
        pathIdx: 0,
        edgeProgressM: 0,
        edgeDistM: 0,
        edgeSurface: 'road',
        flightRemainS: 0,
        flightTarget: null,
        airHover: false,
        airDest: null,
        airLandAfter: false,
        garrison: null,
        garrisonTarget: null,
        focusTarget: null,
        focusPursuing: false,
        focusGoal: null,
        reversing: false,
        oneShotHunt: false,
        coverFacing: null,
        coverFacingTarget: null,
        heading: { x: u.side === 'US' ? 1 : -1, y: 0 },
        freePath: [],
        freeIdx: 0,
        freeSurface: 'offroad',
        cooldownUntil: 0,
        hullHp: prof.hullHp,
        maxHullHp: prof.hullHp
      });
      if (u.status === 'active') {
        st.startedActive++;
        const t = this.#tUnit(u.id);
        this.ledger.transportEvent(u.side, u.id, t.revision, 'place', {
          confirmed: true,
          unitId: u.id,
          revision: t.revision,
          event: 'place',
          site: home.id
        });
      }
    }

    for (const u of this.ledger.view().units) {
      if (u.status === 'active') this.#settle(u, this.sitesById.get(this.map.spawns[u.side].homeSite));
    }
    this.#updateDetection();
    if (this.recordReplay) this.#pushReplayFrame();
  }

  // Where a unit stands once it stops at a site. With a visibility grid the place matters (behind a
  // house, at the edge of a wood): the player's chosen spot (o.spot, kept inside the site), or else
  // the best free hiding place near the centre. Without a grid every unit stands at the site centre.
  #settle(u, site, spot = null) {
    const ph = this.phys.get(u.id);
    if (!site || !ph) return;
    let at = { x: site.x, y: site.y };
    if (this.vis) {
      const wanted = spot || ph.spot;
      if (wanted && Number.isFinite(wanted.x) && Number.isFinite(wanted.y)) {
        at = this.#insideSite(site, wanted);
      } else {
        const taken = [];
        for (const tr of this.ledger.transportView()) {
          if (tr.id === u.id || tr.site !== site.id || tr.phase !== 'stationary') continue;
          const other = this.phys.get(tr.id);
          if (other) taken.push(other);
        }
        at = this.vis.pickSpot(site, taken, { vehicle: u.kind === 'vehicle' });
      }
    }
    ph.x = at.x;
    ph.y = at.y;
    ph.elevationM = this.vis ? Math.round(this.vis.groundM(at.x, at.y)) : site.elevationM;
    ph.spot = null;
    ph.reversing = false;
    if (ph.oneShotHunt) {
      ph.moveMode = 'march';
      ph.oneShotHunt = false;
    }
    if (ph.garrisonTarget && (u.kind === 'infantry' || u.kind === 'team')) {
      ph.garrison = ph.garrisonTarget;
      ph.garrisonTarget = null;
    }
    ph.coverFacing = ph.coverFacingTarget || null;
    ph.coverFacingTarget = null;
  }

  #insideSite(site, p) {
    const reach = Math.max(site.radiusM * 0.8, 260);
    const dx = p.x - site.x;
    const dy = p.y - site.y;
    const d = Math.hypot(dx, dy);
    const k = d > reach ? reach / d : 1;
    return { x: Math.round(site.x + dx * k), y: Math.round(site.y + dy * k) };
  }

  // Lazy-rasterized road/dirt grid (same 8 m resolution as VisibilityGrid) built from baked course polylines.
  // 2 = asphalt road (100% vehicle speed), 1 = dirt road (80%), 0 = offroad (55%).
  #ensureRoadGrid() {
    if (this._roadGrid !== undefined) return this._roadGrid;
    if (!this.vis || !this.vis.data) { this._roadGrid = null; return null; }
    const d = this.vis.data;
    const grid = new Uint8Array(d.columns * d.rows);
    const courses = d.courses || [];
    const surfaceByPair = new Map();
    for (const r of (this.map.routes || [])) {
      surfaceByPair.set(`${r.from}|${r.to}`, r.surface);
      surfaceByPair.set(`${r.to}|${r.from}`, r.surface);
    }
    const stamp = (wx, wy, val) => {
      const col = Math.min(d.columns - 1, Math.max(0, Math.floor(wx / d.cellM)));
      const row = Math.min(d.rows - 1, Math.max(0, Math.floor(wy / d.cellM)));
      // Stamp a 3x3 cell brush (~12 m half-width) so roads are continuous and never broken by diagonal steps.
      for (let dr = -1; dr <= 1; dr++) {
        const rr = row + dr;
        if (rr < 0 || rr >= d.rows) continue;
        for (let dc = -1; dc <= 1; dc++) {
          const cc = col + dc;
          if (cc < 0 || cc >= d.columns) continue;
          const idx = rr * d.columns + cc;
          if (val > grid[idx]) grid[idx] = val;
        }
      }
    };
    for (const c of courses) {
      const surf = surfaceByPair.get(`${c.from}|${c.to}`) || 'dirt';
      const val = surf === 'road' ? 2 : (surf === 'dirt' || surf === 'mountain_trail') ? 1 : 0;
      if (!val || !c.points || c.points.length < 2) continue;
      for (let i = 1; i < c.points.length; i++) {
        const [x0, y0] = c.points[i - 1];
        const [x1, y1] = c.points[i];
        const dist = Math.hypot(x1 - x0, y1 - y0);
        const steps = Math.max(1, Math.ceil(dist / (d.cellM * 0.5)));
        for (let s = 0; s <= steps; s++) {
          const t = s / steps;
          stamp(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, val);
        }
      }
    }
    this._roadGrid = grid;
    return grid;
  }

  #roadAt(x, y) {
    const grid = this.#ensureRoadGrid();
    if (!grid || !this.vis) return 0;
    return grid[this.vis.cellIndex(x, y)] || 0;
  }

  // Free 2D terrain A* over VisibilityGrid + roadGrid with binary heap, turn penalty, and
  // cost-aware line-of-sight string-pulling so vehicles naturally follow roads and never zig-zag.
  #findFreePath2D(fromPt, toPt, { vehicle = false, fastest = false } = {}) {
    const endPt = { x: Math.round(toPt.x), y: Math.round(toPt.y) };
    if (!this.vis || !this.vis.data) return [endPt];
    this.#ensureRoadGrid();

    const stepM = 12;
    const maxW = this.vis.widthM || 2000;
    const maxH = this.vis.heightM || 1300;
    const clampX = v => Math.max(12, Math.min(maxW - 12, Math.round(v)));
    const clampY = v => Math.max(12, Math.min(maxH - 12, Math.round(v)));
    const startX = clampX(fromPt.x);
    const startY = clampY(fromPt.y);
    const goalX = clampX(endPt.x);
    const goalY = clampY(endPt.y);

    const sx = Math.floor(startX / stepM);
    const sy = Math.floor(startY / stepM);
    const gx = Math.floor(goalX / stepM);
    const gy = Math.floor(goalY / stepM);
    if (sx === gx && sy === gy) return [{ x: goalX, y: goalY }];

    const cols = Math.floor(maxW / stepM);
    const rows = Math.floor(maxH / stepM);
    const key = (cx, cy) => cy * cols + cx;
    const startK = key(sx, sy);
    const goalK = key(gx, gy);

    const cellMult = (wx, wy, elev0, stepDistM, isGoal) => {
      const road = this.#roadAt(wx, wy);
      const kind = this.vis.kindAt(wx, wy);
      if (vehicle && kind === 3 && road === 0 && !isGoal) return Infinity;
      const slope = Math.abs(this.vis.groundM(wx, wy) - elev0) / Math.max(1, stepDistM);
      if (vehicle && road === 0 && slope > 0.42 && !isGoal) return Infinity;

      if (vehicle) {
        if (road === 2) {
          // Asphalt road: 100% speed, graded surface (minor slope only above 0.30).
          return (fastest ? 0.34 : 0.46) + (slope > 0.30 ? (slope - 0.30) * 0.4 : 0);
        }
        if (road === 1) {
          // Dirt road / graded mountain track: faster than offroad (~75-80% speed), slower than asphalt.
          return (fastest ? 0.52 : 0.62) + (slope > 0.30 ? (slope - 0.30) * 0.6 : 0);
        }
        // Off-road: 55% speed, avoid dense forest and steep hills.
        let mult = fastest ? 1.55 : 1.15;
        if (kind === 2) mult *= 2.2;
        else if (kind === 1) mult *= 1.28;
        if (slope > 0.16) mult += (slope - 0.16) * 4.0;
        return mult;
      }

      // Infantry: road & dirt track bonus especially on Fast Move, light penalty in forest/hills.
      if (road === 2) return fastest ? 0.55 : 0.84;
      if (road === 1) return fastest ? 0.68 : 0.88;
      let mult = 1.0;
      if (kind === 3) mult = 2.0;
      else if (kind === 2) mult = 1.15;
      else if (kind === 1) mult = 1.05;
      if (slope > 0.22) mult += (slope - 0.22) * 1.6;
      return mult;
    };

    const hWeight = vehicle ? (fastest ? 0.36 : 0.48) : (fastest ? 0.57 : 0.86);
    const gScore = new Float32Array(cols * rows);
    gScore.fill(Infinity);
    const cameFrom = new Int32Array(cols * rows);
    cameFrom.fill(-1);
    const dirFrom = new Int8Array(cols * rows);
    dirFrom.fill(-1);
    const closed = new Uint8Array(cols * rows);

    gScore[startK] = 0;
    const heap = [];
    const heapPush = node => {
      heap.push(node);
      let i = heap.length - 1;
      while (i > 0) {
        const p = (i - 1) >> 1;
        if (heap[p].f <= heap[i].f) break;
        const tmp = heap[p]; heap[p] = heap[i]; heap[i] = tmp;
        i = p;
      }
    };
    const heapPop = () => {
      const top = heap[0];
      const last = heap.pop();
      if (heap.length > 0) {
        heap[0] = last;
        let i = 0;
        const n = heap.length;
        while (true) {
          let s = i;
          const l = (i << 1) + 1;
          const r = l + 1;
          if (l < n && heap[l].f < heap[s].f) s = l;
          if (r < n && heap[r].f < heap[s].f) s = r;
          if (s === i) break;
          const tmp = heap[i]; heap[i] = heap[s]; heap[s] = tmp;
          i = s;
        }
      }
      return top;
    };

    heapPush({ k: startK, cx: sx, cy: sy, f: Math.hypot(gx - sx, gy - sy) * hWeight });
    const dirs = [
      [1, 0, 1], [-1, 0, 1], [0, 1, 1], [0, -1, 1],
      [1, 1, 1.4142], [1, -1, 1.4142], [-1, 1, 1.4142], [-1, -1, 1.4142]
    ];

    let bestK = startK;
    let bestH = Math.hypot(gx - sx, gy - sy);
    let iters = 0;
    while (heap.length && iters < 12000) {
      iters++;
      const cur = heapPop();
      if (closed[cur.k]) continue;
      closed[cur.k] = 1;
      if (cur.k === goalK) { bestK = goalK; break; }
      const hCur = Math.hypot(gx - cur.cx, gy - cur.cy);
      if (hCur < bestH) { bestH = hCur; bestK = cur.k; }

      const wx0 = cur.cx * stepM + stepM * 0.5;
      const wy0 = cur.cy * stepM + stepM * 0.5;
      const elev0 = this.vis.groundM(wx0, wy0);
      const curG = gScore[cur.k];
      const prevDir = dirFrom[cur.k];

      for (let dIdx = 0; dIdx < 8; dIdx++) {
        const [dx, dy, baseCost] = dirs[dIdx];
        const nx = cur.cx + dx;
        const ny = cur.cy + dy;
        if (nx < 1 || ny < 1 || nx >= cols - 1 || ny >= rows - 1) continue;
        const nk = key(nx, ny);
        if (closed[nk]) continue;
        const wx1 = nx * stepM + stepM * 0.5;
        const wy1 = ny * stepM + stepM * 0.5;
        const mult = cellMult(wx1, wy1, elev0, baseCost * stepM, nk === goalK);
        if (!Number.isFinite(mult)) continue;
        const turnPen = prevDir >= 0 && prevDir !== dIdx ? 0.05 : 0;
        const ng = curG + baseCost * mult + turnPen;
        if (ng < gScore[nk]) {
          gScore[nk] = ng;
          cameFrom[nk] = cur.k;
          dirFrom[nk] = dIdx;
          heapPush({ k: nk, cx: nx, cy: ny, f: ng + Math.hypot(gx - nx, gy - ny) * hWeight });
        }
      }
    }

    const raw = [];
    const rawCosts = [];
    let k = bestK;
    while (k !== startK && k >= 0 && cameFrom[k] >= 0) {
      const cy = Math.floor(k / cols);
      const cx = k - cy * cols;
      raw.push({ x: Math.round(cx * stepM + stepM * 0.5), y: Math.round(cy * stepM + stepM * 0.5) });
      rawCosts.push(gScore[k]);
      k = cameFrom[k];
    }
    raw.reverse();
    rawCosts.reverse();
    if (!raw.length) return [{ x: goalX, y: goalY }];
    raw[raw.length - 1] = { x: goalX, y: goalY };

    // Cost-aware line-of-sight string-pulling: collapses 45°/90° grid staircases into smooth
    // straight segments while keeping curved road segments cleanly on the road.
    const segmentCost = (a, b) => {
      const dist = Math.hypot(b.x - a.x, b.y - a.y);
      if (dist < 1) return 0;
      const samples = Math.max(2, Math.ceil(dist / stepM));
      const subStep = dist / samples;
      let total = 0;
      let prevElev = this.vis.groundM(a.x, a.y);
      for (let s = 1; s <= samples; s++) {
        const t = s / samples;
        const wx = a.x + (b.x - a.x) * t;
        const wy = a.y + (b.y - a.y) * t;
        const isEnd = s === samples && b.x === goalX && b.y === goalY;
        const m = cellMult(wx, wy, prevElev, subStep, isEnd);
        if (!Number.isFinite(m)) return Infinity;
        total += (subStep / stepM) * m;
        prevElev = this.vis.groundM(wx, wy);
      }
      return total;
    };

    const pts = [{ x: startX, y: startY }, ...raw];
    const cumCost = [0, ...rawCosts];
    const smoothed = [];
    let i = 0;
    while (i < pts.length - 1) {
      let bestJ = i + 1;
      const maxLook = Math.min(pts.length - 1, i + 28);
      for (let j = maxLook; j > i + 1; j--) {
        const aStarSeg = cumCost[j] - cumCost[i];
        const direct = segmentCost(pts[i], pts[j]);
        if (Number.isFinite(direct) && direct <= aStarSeg * 1.03 + 0.15) {
          bestJ = j;
          break;
        }
      }
      const nextPt = pts[bestJ];
      if (!smoothed.length || Math.hypot(nextPt.x - smoothed[smoothed.length - 1].x, nextPt.y - smoothed[smoothed.length - 1].y) >= 6 || bestJ === pts.length - 1) {
        smoothed.push(nextPt);
      }
      i = bestJ;
    }
    return smoothed.length ? smoothed : [{ x: goalX, y: goalY }];
  }

  #unitStat(cardType) {
    let s = this.telemetry.unitStats[cardType];
    if (!s) {
      s = { startedActive: 0, called: 0, shots: 0, hits: 0, lost: 0 };
      this.telemetry.unitStats[cardType] = s;
    }
    return s;
  }

  #tUnit(id) {
    return this.ledger.transportView().find(x => x.id === id);
  }

  #lUnit(id) {
    return this.ledger.logisticsView().units.find(x => x.id === id);
  }

  #recordOrder(side, res) {
    this.telemetry.ordersIssued[side]++;
    if (res.ok) {
      this.telemetry.ordersAccepted[side]++;
    } else {
      this.telemetry.ordersRejected[side]++;
      const k = res.reason || 'UNKNOWN';
      this.telemetry.rejectedReasons[side][k] = (this.telemetry.rejectedReasons[side][k] || 0) + 1;
    }
    return res;
  }

  isFinished() {
    const v = this.ledger.view();
    if (this.mode === 'conquer' && this.ledger.conquerView()?.score.winner !== null) return true;
    if (this.mode === 'extraction' && this.ledger.extractionView()?.score.winner !== null) return true;
    return v.second >= this.ledger.manifest().duration;
  }

  result() {
    const v = this.ledger.view();
    const conq = this.ledger.conquerView();
    const ext = this.ledger.extractionView();
    const winner = this.mode === 'conquer' ? conq.score.winner || 'DRAW' : ext.score.winner || 'DRAW';
    return {
      mapId: this.map.id,
      mode: this.mode,
      scale: this.scale,
      seed: this.seed,
      swapPositions: this.swapPositions,
      durationS: v.second,
      winner,
      score: this.mode === 'conquer' ? conq.score : ext.score,
      accounts: v.accounts,
      telemetry: this.telemetry
    };
  }

  // Strict Fog-of-War observation for a single side (used identically by human sandbox and AI).
  observe(side) {
    if (!SIDES.includes(side)) throw Error('Invalid side ' + side);
    const enemy = side === 'US' ? 'VDV' : 'US';
    const v = this.ledger.view();
    const tList = this.ledger.transportView();
    const tMap = new Map(tList.map(x => [x.id, x]));
    const passengersByCarrier = new Map();
    for (const x of tList) {
      if (x.phase === 'aboard' && x.carrier) {
        if (!passengersByCarrier.has(x.carrier)) passengersByCarrier.set(x.carrier, []);
        passengersByCarrier.get(x.carrier).push(x.id);
      }
    }
    const lMap = new Map(this.ledger.logisticsView().units.map(x => [x.id, x]));
    const eqMap = new Map(this.ledger.equipmentView().map(x => [x.id, x]));
    const expMap = new Map(this.ledger.experienceView().units.map(x => [x.id, x]));

    const serializeUnit = (u, full) => {
      const tr = tMap.get(u.id);
      const ph = this.phys.get(u.id);
      const prof = getCombatProfile(u.type);
      const base = {
        id: u.id,
        side: u.side,
        type: u.type,
        label: u.label,
        kind: u.kind,
        status: u.status,
        phase: tr.phase,
        site: tr.site,
        x: ph.x,
        y: ph.y,
        elevationM: ph.elevationM,
        armorClass: prof.armorClass,
        // I5: what the unit is doing, as seen: its posture, and whether it stopped on the road (hunt, stop to fire).
        posture: ph.posture || 'stand',
        halted: tr.phase === 'moving' && (Boolean(ph.huntHalted) || ph.firePauseUntil > v.second)
      };
      // A gun behind the vehicle is in plain sight; who rides inside is not.
      if (tr.towing) base.towing = v.units.find(g => g.id === tr.towing)?.type;
      if (!full) return base;
      const lg = lMap.get(u.id);
      const eq = eqMap.get(u.id);
      const ex = expMap.get(u.id);
      return {
        ...base,
        revision: u.revision,
        stock: lg.stock,
        // The unit's full load (its card): what a supply run can bring it back up to.
        fullStock: CARD_BY_TYPE.get(u.type)?.startingResources || null,
        cargoCap: CARD_BY_TYPE.get(u.type)?.capacity?.cargo || 0,
        cargo: lg.cargo,
        occupancy: lg.occupancy,
        passengers: passengersByCarrier.get(u.id) || [],
        condition: eq.condition,
        readyActions: eq.actions.filter(a => a.ready).map(a => a.id),
        hullHp: ph.hullHp,
        maxHullHp: ph.maxHullHp,
        assigned: ex.assigned,
        billets: ex.billets,
        tier: ex.tier,
        meanXp: ex.meanXp,
        movingTo: ph.path.length ? ph.path[ph.path.length - 1] : ph.flightTarget,
        // Sites still ahead, the current edge's start first (drawn as the unit's planned route).
        route: ph.path.length ? ph.path.slice(ph.pathIdx) : [],
        // Own smoke left: a count for grenades and dischargers, null for shells (paid in X), 0 without a kit.
        smokeLeft: prof.smoke ? (prof.smoke.charges === null ? null : (ph.smokeLeft ?? prof.smoke.charges)) : 0,
        smokeReadyAt: ph.smokeReadyAt || 0,
        fireMode: ph.fireMode || 'free',
        // I5: stance order, movement order, fire on the move, pressure on the unit and the cover where it is.
        stance: ph.stance || 'auto',
        moveMode: ph.moveMode || 'march',
        fireMove: this.#fireMoveOf(u, ph),
        suppression: ph.suppression || 0,
        pinned: (u.kind === 'infantry' || u.kind === 'team') && (ph.suppression || 0) >= SUPPRESSION_PIN,
        coverPct: this.#coverOf(u, tr, ph),
        // Crew weapon set up and ready from this second (null: on the move); 0 for units without a setup time.
        setupReadyAt: prof.weapons.some(w => w.setupS) ? (ph.stillSince == null ? null : ph.stillSince + Math.max(...prof.weapons.map(w => w.setupS))) : 0,
        setupTotal: prof.weapons.some(w => w.setupS) ? Math.max(...prof.weapons.map(w => w.setupS || 0)) : 0,
        cooldownUntil: ph.cooldownUntil || 0,
        cooldownTotal: ph.cooldownTotal || 0,
        aiming: Boolean(ph.aimingAt && (ph.cooldownUntil || 0) <= v.second && (ph.fireMode || 'free') !== 'hold'),
        hovering: tr.phase === 'flying' && !ph.flightTarget && !ph.airDest,
        airLandAfter: Boolean(ph.airLandAfter),
        airDest: ph.airDest ? { x: ph.airDest.x, y: ph.airDest.y } : null,
        airSpeedMps: u.kind === 'air' ? prof.speedMps : 0,
        garrison: ph.garrison || null,
        focusTarget: ph.focusTarget || null,
        reversing: Boolean(ph.reversing),
        freePath: ph.freePath && ph.freePath.length ? ph.freePath.slice(ph.freeIdx) : [],
        profile: prof
      };
    };

    const ownActive = v.units.filter(u => u.side === side && u.status === 'active').map(u => serializeUnit(u, true));
    const ownReserve = v.units
      .filter(u => u.side === side && u.status === 'reserve')
      .map(u => ({ id: u.id, type: u.type, label: u.label, kind: u.kind, cost: u.cost, unlock: u.unlock, revision: u.revision, profile: getCombatProfile(u.type) }));
    const visibleEnemies = v.units
      .filter(u => u.side === enemy && u.status === 'active' && this.spotted[side].has(u.id))
      .map(u => serializeUnit(u, false));

    const sup = this.ledger.supportView();
    const med = this.ledger.medicalView();
    const homeDepot = this.ledger.logisticsView().depots.find(d => d.id === side + ':HOME');

    return {
      second: v.second,
      duration: this.ledger.manifest().duration,
      mode: this.mode,
      side,
      map: this.map,
      rp: v.accounts[side].rp,
      rpCap: this.ledger.manifest().rpCap,
      homeDepot,
      ownUnits: ownActive,
      ownReserve,
      visibleEnemies,
      smokeClouds: this.smokeClouds.map(c => ({ ...c })),
      craters: this.craters.map(c => ({ ...c })),
      // Sectors with their tug-of-war bar (-100 VDV .. +100 US), as everyone on the field can see it.
      conquer: (cq => (cq ? { ...cq, sectors: cq.sectors.map(x => ({ ...x, progress: Math.round(this.#captureBarOf(x)) })) } : cq))(this.ledger.conquerView()),
      extraction: (ex => (ex ? { ...ex, objectives: ex.objectives.map(o => ({ ...o, progress: Math.round(this.crateBar.get(o.id) || 0) })) } : ex))(this.ledger.extractionView()),
      supportMissions: sup.missions.filter(m => m.side === side),
      ownPatients: med.patients.filter(p => p.side === side)
    };
  }

  // Unified Order API: identical legality and execution for both human sandbox and AI.
  submitOrders(side, orders = []) {
    const results = [];
    for (const o of orders) {
      results.push(this.#executeOrder(side, o));
    }
    return results;
  }

  #executeOrder(side, o) {
    if (!o || typeof o.type !== 'string') return this.#recordOrder(side, { ok: false, reason: 'BAD_ORDER' });
    const v = this.ledger.view();
    if (this.isFinished()) return this.#recordOrder(side, { ok: false, reason: 'MATCH_ENDED' });

    if (o.type === 'call') {
      const u = v.units.find(x => x.id === o.unitId && x.side === side);
      if (!u) return this.#recordOrder(side, { ok: false, reason: 'UNKNOWN_OR_FOREIGN' });
      const dest = o.destination || (side === 'US' ? 'HOME_US' : 'HOME_VDV');
      const res = this.ledger.call(side, u.id, u.revision, dest);
      if (res.ok) {
        this.telemetry.callsOrdered[side]++;
        this.#unitStat(u.type).called++;
        this.pendingDeliveries.set(u.id, { revision: res.revision, route: res.route, dispatched: false });
      }
      return this.#recordOrder(side, res);
    }

    if (o.type === 'air_takeoff' || o.type === 'air_land') {
      const u = v.units.find(x => x.id === o.unitId && x.side === side && x.status === 'active' && x.kind === 'air');
      if (!u) return this.#recordOrder(side, { ok: false, reason: 'NOT_ACTIVE' });
      const tr = this.#tUnit(u.id);
      const ph = this.phys.get(u.id);
      if (o.type === 'air_takeoff') {
        if (tr.phase !== 'stationary') return this.#recordOrder(side, { ok: false, reason: 'BUSY_MOVING' });
        const targetId = tr.site || this.map.spawns[side].homeSite;
        const res = this.ledger.transportEvent(side, u.id, tr.revision, 'depart', {
          confirmed: true, unitId: u.id, revision: tr.revision, event: 'depart', target: targetId
        });
        if (res.ok) {
          ph.flightTarget = null;
          ph.flightRemainS = 0;
          ph.airHover = true;
          ph.airDest = null;
          ph.airLandAfter = false;
          ph.elevationM = (this.vis ? Math.round(this.vis.groundM(ph.x, ph.y)) : ph.elevationM) + 40;
        }
        return this.#recordOrder(side, res);
      }
      if (tr.phase !== 'flying') return this.#recordOrder(side, { ok: false, reason: 'INVALID_SITE' });
      const spot = o.spot && Number.isFinite(o.spot.x) && Number.isFinite(o.spot.y)
        ? { x: Math.round(o.spot.x), y: Math.round(o.spot.y) }
        : { x: ph.x, y: ph.y };
      ph.flightTarget = null;
      ph.airDest = spot;
      ph.airLandAfter = true;
      ph.airHover = false;
      return this.#recordOrder(side, { ok: true, landing: true });
    }

    if (o.type === 'focus_fire') {
      const u = v.units.find(x => x.id === o.unitId && x.side === side && x.status === 'active');
      if (!u) return this.#recordOrder(side, { ok: false, reason: 'NOT_ACTIVE' });
      const targetId = typeof o.targetId === 'string' && o.targetId.length > 0 ? o.targetId : null;
      if (targetId && !getCombatProfile(u.type).weapons.length) {
        return this.#recordOrder(side, { ok: false, reason: 'UNSUPPORTED' });
      }
      const ph = this.phys.get(u.id);
      ph.focusTarget = targetId;
      ph.focusPursuing = false;
      ph.focusGoal = null;
      if (ph.focusTarget && ph.fireMode === 'hold') ph.fireMode = 'free';
      if (ph.focusTarget) {
        const tMap = new Map(this.ledger.transportView().map(x => [x.id, x]));
        this.#updateFocusPursuitFor(u, tMap.get(u.id), ph, v, tMap);
      }
      return this.#recordOrder(side, { ok: true, focusTarget: ph.focusTarget, pursuing: Boolean(ph.focusPursuing) });
    }

    if (o.type === 'move') {
      const u = v.units.find(x => x.id === o.unitId && x.side === side && x.status === 'active');
      if (!u) return this.#recordOrder(side, { ok: false, reason: 'NOT_ACTIVE' });
      const tr = this.#tUnit(u.id);
      const phAny = this.phys.get(u.id);
      phAny.focusPursuing = false;
      phAny.focusGoal = null;
      const destSite = this.sitesById.get(o.targetSite);
      // A player's chosen standing place at the target site (behind cover); the AI never sends one.
      const spot = o.spot && Number.isFinite(o.spot.x) && Number.isFinite(o.spot.y) ? { x: o.spot.x, y: o.spot.y } : null;
      if (u.kind === 'air' && (o.hover === true || spot)) {
        const ph = this.phys.get(u.id);
        const destPt = spot ? { x: Math.round(spot.x), y: Math.round(spot.y) } : (destSite ? { x: destSite.x, y: destSite.y } : null);
        if (!destPt) return this.#recordOrder(side, { ok: false, reason: 'INVALID_SITE' });
        if (tr.phase === 'stationary') {
          const targetId = (destSite && destSite.id) || tr.site || this.map.spawns[side].homeSite;
          const res = this.ledger.transportEvent(side, u.id, tr.revision, 'depart', {
            confirmed: true, unitId: u.id, revision: tr.revision, event: 'depart', target: targetId
          });
          if (!res.ok) return this.#recordOrder(side, res);
        } else if (tr.phase !== 'flying') {
          return this.#recordOrder(side, { ok: false, reason: 'BUSY_MOVING' });
        }
        ph.flightTarget = null;
        ph.flightRemainS = 0;
        ph.airDest = destPt;
        ph.airHover = true;
        ph.airLandAfter = false;
        return this.#recordOrder(side, { ok: true, hovering: true });
      }
      const phMove = this.phys.get(u.id);
      phMove.reversing = u.kind === 'vehicle' && o.reverse === true;
      if (o.facing && Number.isFinite(o.facing.x) && Number.isFinite(o.facing.y)) {
        const fl = Math.hypot(o.facing.x, o.facing.y);
        phMove.coverFacingTarget = fl > 0.01 ? { x: o.facing.x / fl, y: o.facing.y / fl } : null;
      } else {
        phMove.coverFacingTarget = null;
      }
      phMove.coverFacing = null;
      if (o.hunt === true) {
        phMove.moveMode = 'hunt';
        phMove.oneShotHunt = true;
      } else if (phMove.oneShotHunt) {
        phMove.moveMode = 'march';
        phMove.oneShotHunt = false;
      }
      if (u.kind === 'infantry' || u.kind === 'team') {
        const wantGarrison = typeof o.garrison === 'string' && o.garrison.length > 0 ? o.garrison : null;
        phMove.garrisonTarget = wantGarrison;
        if (!wantGarrison || phMove.garrison !== wantGarrison) phMove.garrison = null;
      }
      if (o.freeMove === true && spot && u.kind !== 'air' && (tr.phase === 'stationary' || tr.phase === 'moving')) {
        phMove.walkTo = null;
        phMove.path = [];
        phMove.pathIdx = 0;
        phMove.freePath = this.#findFreePath2D({ x: phMove.x, y: phMove.y }, spot, {
          vehicle: u.kind === 'vehicle',
          fastest: o.route === 'fastest'
        });
        phMove.freeIdx = 0;
        phMove.freeSurface = o.route === 'fastest' ? 'road' : 'dirt';
        this.#resumeMarch(phMove);
        return this.#recordOrder(side, { ok: true, freeMoving: true });
      }
      if (tr.phase === 'stationary' && destSite && tr.site === destSite.id && spot && u.kind !== 'air') {
        // Same site: walk over to the new place (a squad moving behind another house or entering a building).
        phMove.walkTo = this.vis ? this.#insideSite(destSite, spot) : null;
        return this.#recordOrder(side, phMove.walkTo ? { ok: true, walking: true } : { ok: false, reason: 'INVALID_SITE' });
      }
      if (destSite) phMove.spot = spot;
      if (tr.phase === 'moving' && o.redirect === true && u.kind !== 'air') {
        // A player's new order to a unit on the road (redirect: true; the doctrinal AI never sends it): the unit
        // turns back or carries on along its current route, whichever reaches the new target sooner.
        if (!destSite) return this.#recordOrder(side, { ok: false, reason: 'INVALID_SITE' });
        if (o.route !== undefined && o.route !== 'fastest' && o.route !== 'shortest') return this.#recordOrder(side, { ok: false, reason: 'BAD_ROUTE_CHOICE' });
        const rerouted = this.#reroute(u, destSite.id, o.route === 'fastest' ? 'time' : 'distance');
        if (rerouted.ok) this.#resumeMarch(this.phys.get(u.id));
        return this.#recordOrder(side, rerouted);
      }
      if (tr.phase !== 'stationary') return this.#recordOrder(side, { ok: false, reason: 'BUSY_MOVING' });
      if (!destSite || tr.site === destSite.id) return this.#recordOrder(side, { ok: false, reason: 'INVALID_SITE' });

      if (u.kind === 'air') {
        if (!destSite.landingEligible) return this.#recordOrder(side, { ok: false, reason: 'NOT_LANDING_ELIGIBLE' });
        const res = this.ledger.transportEvent(side, u.id, tr.revision, 'depart', {
          confirmed: true,
          unitId: u.id,
          revision: tr.revision,
          event: 'depart',
          target: destSite.id
        });
        if (res.ok) {
          const ph = this.phys.get(u.id);
          const prof = getCombatProfile(u.type);
          const dist = distanceM(ph, destSite);
          ph.flightRemainS = Math.max(10, Math.ceil(dist / prof.speedMps));
          ph.flightTarget = destSite.id;
          ph.airDest = null;
          ph.airHover = false;
          ph.airLandAfter = false;
        }
        return this.#recordOrder(side, res);
      }

      const vehicleOnly = u.kind === 'vehicle';
      // route 'fastest': by surface speed (roads); default 'shortest': by distance.
      if (o.route !== undefined && o.route !== 'fastest' && o.route !== 'shortest') return this.#recordOrder(side, { ok: false, reason: 'BAD_ROUTE_CHOICE' });
      const metric = o.route === 'fastest' ? 'time' : 'distance';
      let path = shortestPathSites(this.map, tr.site, destSite.id, { vehicleOnly, metric });
      if (o.viaSite !== undefined) {
        // Optional waypoint: the unit takes the shortest route to viaSite, then on to the target
        // (a flank or a covered approach instead of the shortest line).
        const via = this.sitesById.get(o.viaSite);
        if (!via || via.id === tr.site || via.id === destSite.id) return this.#recordOrder(side, { ok: false, reason: 'INVALID_VIA_SITE' });
        const first = shortestPathSites(this.map, tr.site, via.id, { vehicleOnly, metric });
        const second = shortestPathSites(this.map, via.id, destSite.id, { vehicleOnly, metric });
        path = first && second ? first.concat(second.slice(1)) : null;
      }
      if (!path || path.length < 2) return this.#recordOrder(side, { ok: false, reason: 'NO_PASSABLE_ROUTE' });
      const res = this.ledger.transportEvent(side, u.id, tr.revision, 'moveStart', {
        confirmed: true,
        unitId: u.id,
        revision: tr.revision,
        event: 'moveStart'
      });
      if (res.ok) {
        const ph = this.phys.get(u.id);
        const firstEdge = routeBetween(this.map, path[0], path[1]);
        ph.path = path;
        ph.pathIdx = 0;
        ph.edgeProgressM = 0;
        ph.edgeDistM = firstEdge.distanceM;
        ph.edgeSurface = firstEdge.surface;
        this.#resumeMarch(ph);
      }
      return this.#recordOrder(side, res);
    }

    if (o.type === 'stop') {
      const u = v.units.find(x => x.id === o.unitId && x.side === side && x.status === 'active');
      if (!u) return this.#recordOrder(side, { ok: false, reason: 'NOT_ACTIVE' });
      const tr = this.#tUnit(u.id);
      const ph = this.phys.get(u.id);
      ph.walkTo = null;
      ph.freePath = [];
      ph.freeIdx = 0;
      ph.garrisonTarget = null;
      ph.focusTarget = null;
      ph.focusPursuing = false;
      ph.focusGoal = null;
      ph.reversing = false;
      if (u.kind === 'air') {
        if (tr.phase === 'flying') {
          ph.airDest = null;
          ph.flightTarget = null;
          ph.flightRemainS = 0;
          ph.airLandAfter = false;
          ph.airHover = true;
        }
        return this.#recordOrder(side, { ok: true, stopped: true });
      }
      if (tr.phase === 'moving') {
        ph.huntHalted = true;
      }
      return this.#recordOrder(side, { ok: true, stopped: true });
    }

    if (o.type === 'retreat') {
      // Retreat: back to the home site by the fastest way, at once, also from the middle of a road or mid-air.
      const u = v.units.find(x => x.id === o.unitId && x.side === side && x.status === 'active');
      if (!u) return this.#recordOrder(side, { ok: false, reason: 'NOT_ACTIVE' });
      const home = this.map.spawns[side].homeSite;
      const tr = this.#tUnit(u.id);
      if (tr.site === home && tr.phase === 'stationary') {
        return this.#recordOrder(side, { ok: false, reason: 'ALREADY_HOME' });
      }
      if (u.kind === 'air') {
        const homeSite = this.sitesById.get(home);
        const ph = this.phys.get(u.id);
        if (tr.phase === 'stationary') {
          const res = this.ledger.transportEvent(side, u.id, tr.revision, 'depart', {
            confirmed: true, unitId: u.id, revision: tr.revision, event: 'depart', target: home
          });
          if (!res.ok) return this.#recordOrder(side, res);
        } else if (tr.phase !== 'flying') {
          return this.#recordOrder(side, { ok: false, reason: 'BUSY_MOVING' });
        }
        ph.flightTarget = null;
        ph.flightRemainS = 0;
        ph.airDest = { x: homeSite.x, y: homeSite.y };
        ph.airHover = false;
        ph.airLandAfter = true;
        return this.#recordOrder(side, { ok: true, retreating: true });
      }
      return this.#executeOrder(side, { type: 'move', unitId: u.id, targetSite: home, route: 'fastest', redirect: true });
    }

    if (o.type === 'board' || o.type === 'leave') {
      const cTr = this.#tUnit(o.carrierId);
      const pTr = this.#tUnit(o.passengerId);
      if (!cTr || !pTr) return this.#recordOrder(side, { ok: false, reason: 'UNKNOWN_TRANSPORT_UNIT' });
      const cPh = this.phys.get(o.carrierId);
      const pPh0 = this.phys.get(o.passengerId);
      // Free movement keeps the phase "stationary": the path tells that the vehicle is still driving.
      if (cPh?.freePath?.length) return this.#recordOrder(side, { ok: false, reason: 'BUSY_MOVING' });
      const nearDoor = Boolean(cPh && pPh0 && distanceM(cPh, pPh0) <= 25);
      const res = this.ledger.transportEvent(side, o.carrierId, cTr.revision, o.type, {
        confirmed: true,
        unitId: o.carrierId,
        revision: cTr.revision,
        event: o.type,
        passenger: o.passengerId,
        passengerRevision: pTr.revision,
        proximity: nearDoor
      });
      if (res.ok && o.type === 'leave') {
        const site = this.sitesById.get(cTr.site);
        const pPh = this.phys.get(o.passengerId);
        if (site && pPh) {
          // A gun is unhitched where it stands: behind the vehicle that pulled it. Men form up behind a vehicle, or
          // beside a helicopter, clear of its hull; the next squad out of the same vehicle stands next to the first.
          const h = cPh.heading || { x: 1, y: 0 };
          const flies = v.units.find(x => x.id === cTr.id)?.kind === 'air';
          const back = pTr.id === cTr.towing ? TOW_LENGTH_M : flies ? 0 : DISMOUNT_M;
          const across = pTr.id === cTr.towing ? 0 : flies ? DISMOUNT_M : [0, 1, -1][(cTr.passengers.length + 2) % 3] * DISMOUNT_M;
          pPh.x = Math.round(cPh.x - h.x * back - h.y * across);
          pPh.y = Math.round(cPh.y - h.y * back + h.x * across);
          pPh.elevationM = this.vis ? Math.round(this.vis.groundM(pPh.x, pPh.y)) : cPh.elevationM;
          pPh.path = [];
          pPh.pathIdx = 0;
          pPh.freePath = [];
          pPh.freeIdx = 0;
        }
        if (cTr.site && cTr.site !== this.map.spawns[side].homeSite) {
          this.telemetry.airliftsDone[side]++;
        }
      }
      return this.#recordOrder(side, res);
    }

    if (o.type === 'capture') {
      if (this.mode !== 'conquer') return this.#recordOrder(side, { ok: false, reason: 'CONQUER_DISABLED' });
      const sec = this.ledger.conquerView().sectors.find(s => s.id === o.sectorId);
      if (!sec) return this.#recordOrder(side, { ok: false, reason: 'UNKNOWN_SECTOR' });
      // Squads take ground by standing on it (the tug of war in #stepConquer); the order only checks the squad can.
      if (sec.owner === side) return this.#recordOrder(side, { ok: false, reason: 'ALREADY_OWNED' });
      const tr = this.#tUnit(o.unitId);
      const u = v.units.find(x => x.id === o.unitId && x.side === side && x.status === 'active');
      if (!u || !tr || tr.phase !== 'stationary' || tr.site !== sec.site) return this.#recordOrder(side, { ok: false, reason: 'NOT_COLOCATED' });
      if (!getCombatProfile(u.type).canCapture) return this.#recordOrder(side, { ok: false, reason: 'UNSUPPORTED' });
      return this.#recordOrder(side, { ok: true, pulling: true, progress: this.#captureBarOf(sec) });
    }

    if (o.type === 'extract_pickup' || o.type === 'extract_deliver') {
      if (this.mode !== 'extraction') return this.#recordOrder(side, { ok: false, reason: 'EXTRACTION_DISABLED' });
      const obj = this.ledger.extractionView().objectives.find(x => x.id === o.objectiveId);
      const lg = this.#lUnit(o.carrierId);
      if (!obj || !lg) return this.#recordOrder(side, { ok: false, reason: 'UNKNOWN_OBJECTIVE_OR_CARRIER' });
      const ev = o.type === 'extract_pickup' ? 'pickup' : 'deliver';
      // Loading is a tug of war at the crate (#stepExtraction): only with the bar full on this side's end, and not
      // under the guns of enemy fighting troops.
      if (ev === 'pickup') {
        const bar = this.crateBar.get(obj.id) || 0;
        if (side === 'US' ? bar < 100 : bar > -100) return this.#recordOrder(side, { ok: false, reason: 'LOADING', progress: Math.round(bar) });
        if (obj.site && this.#fightersAt(side === 'US' ? 'VDV' : 'US', obj.site)) return this.#recordOrder(side, { ok: false, reason: 'OBJECTIVE_CONTESTED' });
      }
      const res = this.ledger.extractionEvent(side, obj.id, obj.revision, ev, {
        confirmed: true,
        objectiveId: obj.id,
        revision: obj.revision,
        event: ev,
        carrier: o.carrierId,
        carrierRevision: lg.revision
      });
      return this.#recordOrder(side, res);
    }

    if (o.type === 'fire_mode') {
      // Fire discipline for one own unit: 'free' (default), 'return' or 'hold'.
      const u = v.units.find(x => x.id === o.unitId && x.side === side && x.status === 'active');
      if (!u) return this.#recordOrder(side, { ok: false, reason: 'NOT_ACTIVE' });
      if (!['free', 'return', 'hold'].includes(o.mode)) return this.#recordOrder(side, { ok: false, reason: 'BAD_FIRE_MODE' });
      this.phys.get(u.id).fireMode = o.mode;
      return this.#recordOrder(side, { ok: true, mode: o.mode });
    }

    if (o.type === 'stance' || o.type === 'move_mode' || o.type === 'fire_move') {
      // I5 unit settings: stance auto | prone | crouch (soldiers only); move_mode march | hunt (hunt: stop at the first
      // contact, soldiers to cover); fire_move fire | stop (fire on the move where the weapon allows, or stop to fire).
      const u = v.units.find(x => x.id === o.unitId && x.side === side && x.status === 'active');
      if (!u) return this.#recordOrder(side, { ok: false, reason: 'NOT_ACTIVE' });
      const allowed = { stance: ['auto', 'prone', 'crouch'], move_mode: ['march', 'hunt'], fire_move: ['fire', 'stop'] }[o.type];
      if (!allowed.includes(o.mode)) return this.#recordOrder(side, { ok: false, reason: 'BAD_MODE' });
      if (o.type === 'stance' && u.kind !== 'infantry' && u.kind !== 'team') return this.#recordOrder(side, { ok: false, reason: 'NOT_INFANTRY' });
      const field = { stance: 'stance', move_mode: 'moveMode', fire_move: 'fireMove' }[o.type];
      this.phys.get(u.id)[field] = o.mode;
      return this.#recordOrder(side, { ok: true, mode: o.mode });
    }

    if (o.type === 'unit_smoke') {
      // The unit's own smoke (profile.smoke): grenades and dischargers screen the unit, thrown or fired towards the
      // point (x, y) up to their reach; shells land on the point, between minReachM and reachM, paid in X like a shot.
      const u = v.units.find(x => x.id === o.unitId && x.side === side && x.status === 'active');
      if (!u) return this.#recordOrder(side, { ok: false, reason: 'NOT_ACTIVE' });
      const kit = getCombatProfile(u.type).smoke;
      if (!kit) return this.#recordOrder(side, { ok: false, reason: 'NO_SMOKE_KIT' });
      const tr = this.#tUnit(u.id);
      if (tr.phase === 'aboard' || tr.phase === 'unplaced' || tr.phase === 'flying') return this.#recordOrder(side, { ok: false, reason: 'NOT_ACTIVE' });
      if (kit.kind === 'shell' && tr.phase !== 'stationary') return this.#recordOrder(side, { ok: false, reason: 'BUSY_MOVING' });
      if (!Number.isFinite(o.x) || !Number.isFinite(o.y)) return this.#recordOrder(side, { ok: false, reason: 'BAD_TARGET' });
      const ph = this.phys.get(u.id);
      const now = v.second;
      if (now < (ph.smokeReadyAt || 0)) return this.#recordOrder(side, { ok: false, reason: 'SMOKE_RELOADING' });
      const dist = distanceM(ph, { x: o.x, y: o.y });
      let at;
      if (kit.kind === 'shell') {
        if (dist < kit.minReachM || dist > kit.reachM) return this.#recordOrder(side, { ok: false, reason: 'OUT_OF_RANGE' });
        const lg = this.#lUnit(u.id);
        const paid = this.ledger.logisticsEvent(side, u.id, lg.revision, 'consume', { confirmed: true, unitId: u.id, revision: lg.revision, action: 'smoke' });
        if (!paid.ok) return this.#recordOrder(side, { ok: false, reason: 'NO_SMOKE_LEFT' });
        at = { x: Math.round(o.x), y: Math.round(o.y) };
      } else {
        if (ph.smokeLeft === undefined) ph.smokeLeft = kit.charges;
        if (ph.smokeLeft <= 0) return this.#recordOrder(side, { ok: false, reason: 'NO_SMOKE_LEFT' });
        ph.smokeLeft--;
        // A unit standing at a site holds a place anywhere in it (the player sees it behind its cover there), so the
        // grenade may land up to the site's radius plus the throw from the site centre.
        const site = tr.phase === 'stationary' && tr.site ? this.sitesById.get(tr.site) : null;
        const reachM = kit.reachM + (site ? Math.round(site.radiusM * 0.7) : 0);
        const reach = Math.min(dist, reachM);
        const k = dist > 0 ? reach / dist : 0;
        at = { x: Math.round(ph.x + (o.x - ph.x) * k), y: Math.round(ph.y + (o.y - ph.y) * k) };
      }
      ph.smokeReadyAt = now + kit.cooldownS;
      this.smokeClouds.push({ side, site: null, x: at.x, y: at.y, radiusM: kit.radiusM, expiresAt: now + kit.durationS, unitId: u.id });
      this.telemetry.smokeUsed[side]++;
      return this.#recordOrder(side, { ok: true, cloud: { ...at, radiusM: kit.radiusM }, left: kit.charges === null ? null : ph.smokeLeft });
    }

    if (o.type === 'smoke') {
      const m = this.ledger.supportView().missions.find(x => x.side === side && x.category === 'externalIndirect' && x.status === 'available');
      if (!m) return this.#recordOrder(side, { ok: false, reason: 'NO_SMOKE_AVAILABLE' });
      const res = this.ledger.supportEvent(side, m.id, m.revision, 'request', {
        confirmed: true,
        missionId: m.id,
        revision: m.revision,
        event: 'request',
        target: o.targetSite,
        caller: o.callerId
      });
      if (res.ok) this.telemetry.smokeUsed[side]++;
      return this.#recordOrder(side, res);
    }

    if (o.type === 'airdrop') {
      const m = this.ledger.supportView().missions.find(x => x.side === side && x.category === 'airSupply' && x.status === 'available');
      const home = this.ledger.logisticsView().depots.find(d => d.id === side + ':HOME');
      if (!m || !home) return this.#recordOrder(side, { ok: false, reason: 'NO_AIRDROP_AVAILABLE' });
      const res = this.ledger.supportEvent(side, m.id, m.revision, 'request', {
        confirmed: true,
        missionId: m.id,
        revision: m.revision,
        event: 'request',
        target: o.targetSite,
        caller: o.callerId,
        payload: o.payload,
        depotRevision: home.revision
      });
      if (res.ok) this.telemetry.airdropsUsed[side]++;
      return this.#recordOrder(side, res);
    }

    if (o.type === 'repair') {
      const eq = this.ledger.equipmentView().find(e => e.id === o.targetId);
      const lg = this.#lUnit(o.actorId);
      if (!eq || !eq.condition || !lg) return this.#recordOrder(side, { ok: false, reason: 'SERVICE_UNAVAILABLE' });
      const res = this.ledger.equipmentEvent(side, o.targetId, eq.condition.revision, 'repair', {
        confirmed: true,
        unitId: o.targetId,
        revision: eq.condition.revision,
        event: 'repair',
        channel: o.channel,
        actor: o.actorId,
        actorRevision: lg.revision
      });
      if (res.ok) this.telemetry.repairsDone[side]++;
      return this.#recordOrder(side, res);
    }

    // Field supply (I5b): a truck (or a helicopter on the ground) takes ammunition from its own depot (home or FOB)
    // into its cargo, then hands it out at the front to a unit beside it. Both are logistics jobs that the
    // engine completes after the transfer time, while the two stay together (#stepLogistics).
    if (o.type === 'supply_load' || o.type === 'supply_unload') {
      const carrierId = o.carrierId;
      const ctr = this.#tUnit(carrierId);
      const clg = this.#lUnit(carrierId);
      const u = v.units.find(x => x.id === carrierId);
      if (!ctr || !clg || !u || u.side !== side || u.status !== 'active') return this.#recordOrder(side, { ok: false, reason: 'NO_CARRIER' });
      if (ctr.phase !== 'stationary') return this.#recordOrder(side, { ok: false, reason: 'NOT_STATIONARY' });
      if (clg.job) return this.#recordOrder(side, { ok: false, reason: 'BUSY' });
      const cap = CARD_BY_TYPE.get(u.type)?.capacity?.cargo || 0;
      const held = clg.cargo.A + clg.cargo.X + clg.cargo.F + clg.cargo.B + clg.cargo.M;
      let other;
      let amount;
      if (o.type === 'supply_load') {
        const depot = this.ledger.logisticsView().depots.find(d => d.side === side && d.phase === 'active' && d.site === ctr.site);
        if (!depot) return this.#recordOrder(side, { ok: false, reason: 'NO_DEPOT_HERE' });
        const room = cap - held;
        if (o.amount) {
          // The player's (or the AI's) own mix: whole units, no more than the depot holds or the bed takes.
          const want = { A: 0, X: 0, F: 0, ...o.amount };
          if (!['A', 'X', 'F'].every(k => Number.isInteger(want[k]) && want[k] >= 0)) return this.#recordOrder(side, { ok: false, reason: 'BAD_AMOUNT' });
          const A = Math.min(depot.stock.A, want.A, room);
          const X = Math.min(depot.stock.X, want.X, room - A);
          const F = Math.min(depot.stock.F, want.F, room - A - X);
          amount = { A, X, F, B: 0, M: 0 };
        } else {
          // Two parts rifle ammunition to one part grenades and missiles.
          const A = Math.min(depot.stock.A, Math.ceil((room * 2) / 3));
          const X = Math.min(depot.stock.X, room - A);
          amount = { A, X, F: 0, B: 0, M: 0 };
        }
        other = depot.id;
      } else {
        const ttr = this.#tUnit(o.targetId);
        const tlg = this.#lUnit(o.targetId);
        const t = v.units.find(x => x.id === o.targetId);
        if (!ttr || !tlg || !t || t.side !== side || t.status !== 'active') return this.#recordOrder(side, { ok: false, reason: 'NO_TARGET' });
        if (ttr.phase !== 'stationary' || ttr.site !== ctr.site) return this.#recordOrder(side, { ok: false, reason: 'NOT_TOGETHER' });
        const full = CARD_BY_TYPE.get(t.type)?.startingResources || { A: 0, X: 0 };
        // Ammunition, and fuel for vehicles and helicopters (a truck can fill its own tank from its bed).
        amount = {
          A: Math.max(0, Math.min(clg.cargo.A, full.A - tlg.stock.A)),
          X: Math.max(0, Math.min(clg.cargo.X, full.X - tlg.stock.X)),
          F: Math.max(0, Math.min(clg.cargo.F, (full.F || 0) - tlg.stock.F)),
          B: 0,
          M: 0
        };
        other = t.id;
      }
      if (amount.A + amount.X + amount.F <= 0) return this.#recordOrder(side, { ok: false, reason: 'NOTHING_TO_MOVE' });
      const endpoint =
        o.type === 'supply_load' ? this.ledger.logisticsView().depots.find(d => d.id === other) : this.#lUnit(other);
      const res = this.ledger.logisticsEvent(side, carrierId, clg.revision, 'begin', {
        direction: o.type === 'supply_load' ? 'load' : 'unload',
        other,
        amount,
        otherRevision: endpoint.revision
      });
      if (res.ok) this.supplyJobs.set(carrierId, { other, site: ctr.site, direction: o.type === 'supply_load' ? 'load' : 'unload', amount });
      return this.#recordOrder(side, res.ok ? { ok: true, amount } : res);
    }

    if (o.type === 'resupply_home') {
      const lg = this.#lUnit(o.unitId);
      const tr = this.#tUnit(o.unitId);
      const home = this.ledger.logisticsView().depots.find(d => d.id === side + ':HOME');
      if (!lg || !tr || !home || tr.site !== home.site) return this.#recordOrder(side, { ok: false, reason: 'NOT_AT_HOME' });
      const card = this.ledger.manifest().units.find(u => u.id === o.unitId);
      const res = this.#instantHomeTopUp(side, o.unitId);
      return this.#recordOrder(side, res);
    }

    return this.#recordOrder(side, { ok: false, reason: 'UNKNOWN_ORDER_TYPE' });
  }

  #instantHomeTopUp(side, unitId) {
    // Uses real LogisticsDomain begin/complete when unit is a carrier at HOME,
    // or checks if an airdrop/truck is needed.
    const lg = this.#lUnit(unitId);
    const home = this.ledger.logisticsView().depots.find(d => d.id === side + ':HOME');
    if (!lg || !home || lg.job) return { ok: false, reason: 'BUSY' };
    const need = {
      A: Math.min(4, home.stock.A),
      X: Math.min(2, home.stock.X),
      F: Math.min(4, home.stock.F),
      B: 0,
      M: 0
    };
    if (need.A + need.X + need.F === 0) return { ok: false, reason: 'INSUFFICIENT_STOCK' };
    return this.ledger.logisticsEvent(side, unitId, lg.revision, 'begin', {
      direction: 'load',
      other: home.id,
      amount: need,
      otherRevision: home.revision
    });
  }

  // CoH/WARNO focus-fire pursuit: if a unit has a focusTarget that is out of weapon range or blocked by LOS,
  // automatically advance (ground freePath or helicopter stand-off flight) until ~90% effective range with clear LOS,
  // then halt cleanly to engage. Clears focusTarget once the target dies or drops out of Fog of War.
  #updateFocusPursuitFor(u, tr, ph, v, tMap) {
    if (!ph.focusTarget || !tr || tr.phase === 'unplaced' || tr.phase === 'aboard') return;
    const f = v.units.find(x => x.id === ph.focusTarget && x.status === 'active');
    const fTr = f ? tMap.get(f.id) : null;
    const spotted = f && this.spotted[u.side] && this.spotted[u.side].has(f.id);
    if (!f || !fTr || fTr.phase === 'aboard' || !spotted) {
      const wasPursuing = Boolean(ph.focusPursuing);
      ph.focusTarget = null;
      ph.focusPursuing = false;
      ph.focusGoal = null;
      if (wasPursuing) {
        ph.freePath = [];
        ph.freeIdx = 0;
        ph.airDest = null;
      }
      return;
    }
    const sProf = getCombatProfile(u.type);
    const fProf = getCombatProfile(f.type);
    const fClass = fProf.armorClass;
    const dmgKey = fClass === 'infantry' ? 'antiInfantry' : fClass === 'light' ? 'antiLight' : fClass === 'armored' ? 'antiArmor' : 'antiAir';
    let maxRange = 0;
    let hasIndirect = false;
    for (const w of sProf.weapons) {
      if ((w[dmgKey] || 0) > 0) {
        if (w.rangeM > maxRange) maxRange = w.rangeM;
        if (w.indirect) hasIndirect = true;
      }
    }
    if (maxRange <= 0) {
      ph.focusPursuing = false;
      ph.focusGoal = null;
      return;
    }
    const fPh = this.phys.get(f.id);
    const dist = distanceM(ph, fPh);
    const sameBuilding = Boolean(ph.garrison && fPh.garrison && ph.garrison === fPh.garrison);
    const canSee = sameBuilding || hasIndirect || this.#sees(ph, fPh, {
      observerAir: tr.phase === 'flying',
      targetAir: fTr.phase === 'flying',
      observerKind: u.kind
    });
    const engageRange = Math.max(40, Math.round(maxRange * 0.9));
    if (dist <= engageRange && canSee) {
      if (ph.focusPursuing) {
        ph.freePath = [];
        ph.freeIdx = 0;
        ph.airDest = null;
        ph.focusPursuing = false;
        ph.focusGoal = null;
      }
      return;
    }
    // Need to close distance or clear LOS obstruction.
    if (u.kind === 'air') {
      if (tr.phase === 'stationary') {
        const targetId = tr.site || this.map.spawns[u.side].homeSite;
        const res = this.ledger.transportEvent(u.side, u.id, tr.revision, 'depart', {
          confirmed: true, unitId: u.id, revision: tr.revision, event: 'depart', target: targetId
        });
        if (!res.ok) return;
      } else if (tr.phase !== 'flying') {
        return;
      }
      const standoff = Math.max(80, Math.round(maxRange * 0.78));
      let dest = { x: fPh.x, y: fPh.y };
      if (dist > standoff) {
        const ratio = (dist - standoff) / dist;
        dest = { x: Math.round(ph.x + (fPh.x - ph.x) * ratio), y: Math.round(ph.y + (fPh.y - ph.y) * ratio) };
      }
      ph.flightTarget = null;
      ph.flightRemainS = 0;
      ph.airDest = dest;
      ph.airHover = true;
      ph.airLandAfter = false;
      ph.focusPursuing = true;
      ph.focusGoal = { x: fPh.x, y: fPh.y };
      return;
    }
    // Ground unit: plan 2D A* pursuit path when stationary or target moved > 35 m from previous pursuit goal.
    const needReplan = !ph.freePath || !ph.freePath.length || !ph.focusGoal || distanceM(fPh, ph.focusGoal) > 35;
    if (needReplan) {
      ph.walkTo = null;
      ph.garrison = null;
      ph.garrisonTarget = null;
      ph.path = [];
      ph.pathIdx = 0;
      ph.reversing = false;
      ph.freePath = this.#findFreePath2D({ x: ph.x, y: ph.y }, { x: fPh.x, y: fPh.y }, {
        vehicle: u.kind === 'vehicle',
        fastest: false
      });
      ph.freeIdx = 0;
      ph.focusPursuing = true;
      ph.focusGoal = { x: fPh.x, y: fPh.y };
      this.#resumeMarch(ph);
    }
  }

  #stepFocusPursuit() {
    const v = this.ledger.view();
    let anyFocus = false;
    for (const u of v.units) {
      if (u.status === 'active' && this.phys.get(u.id)?.focusTarget) { anyFocus = true; break; }
    }
    if (!anyFocus) return;
    const tMap = new Map(this.ledger.transportView().map(x => [x.id, x]));
    for (const u of v.units) {
      if (u.status !== 'active') continue;
      const ph = this.phys.get(u.id);
      if (!ph || !ph.focusTarget) continue;
      this.#updateFocusPursuitFor(u, tMap.get(u.id), ph, v, tMap);
    }
  }

  step() {
    if (this.isFinished()) return this.result();
    const v0 = this.ledger.view();
    const nextSec = Math.min(this.ledger.manifest().duration, v0.second + this.stepSeconds);
    const dt = nextSec - v0.second;
    this.fireEvents = [];
    // What each hit did, for the game's animations (I4); kept out of the replay frames, so the Lab hash is unchanged.
    this.hitEvents = [];

    if (dt > 0) this.ledger.advance(nextSec);

    // 1. Dispatch & arrive ordered reserve kits
    this.#stepDeliveries(nextSec);

    // 1b. Focus-fire pursuit (player orders only; no-op in AI-vs-AI replays)
    this.#stepFocusPursuit();

    // 2. Advance movement & flights
    this.#stepMovement(dt);

    // 3. Complete logistics transfers & off-map support missions
    this.#stepLogistics(nextSec);
    this.#stepSupport(nextSec);
    this.smokeClouds = this.smokeClouds.filter(c => c.expiresAt > nextSec);

    // 4. Update Fog-of-War detection
    this.#updateDetection();

    // 5. Resolve terrain-aware combat
    this.#stepCombat(nextSec);

    // 6. Conquer contest/VP ticks or Extraction stalemate check
    if (this.mode === 'conquer') this.#stepConquer(nextSec);
    if (this.mode === 'extraction') this.#stepExtraction();

    if (this.recordReplay) this.#pushReplayFrame();
    return this.isFinished() ? this.result() : null;
  }

  #stepDeliveries(now) {
    const v = this.ledger.view();
    for (const [unitId, info] of [...this.pendingDeliveries]) {
      const u = v.units.find(x => x.id === unitId);
      if (!u || ['lost', 'withdrawn'].includes(u.status)) {
        this.pendingDeliveries.delete(unitId);
        continue;
      }
      if (u.status === 'ordered') {
        const ack = {
          confirmed: true,
          unitId: u.id,
          kitRevision: u.revision,
          event: 'dispatch',
          target: info.route.target,
          epoch: info.route.epoch,
          revision: info.route.revision
        };
        if (this.ledger.event(u.side, u.id, u.revision, 'dispatch', undefined, ack).ok) {
          info.dispatched = true;
        }
      } else if (u.status === 'in_transit' && now - u.dispatchedAt >= u.travel) {
        const ack = {
          confirmed: true,
          unitId: u.id,
          kitRevision: u.revision,
          event: 'arrival',
          target: info.route.target,
          epoch: info.route.epoch,
          revision: info.route.revision
        };
        if (this.ledger.event(u.side, u.id, u.revision, 'arrival', undefined, ack).ok) {
          this.pendingDeliveries.delete(unitId);
          const home = this.sitesById.get(this.map.spawns[u.side].homeSite);
          const ph = this.phys.get(u.id);
          this.#settle(u, home);
          const tr = this.#tUnit(u.id);
          this.ledger.transportEvent(u.side, u.id, tr.revision, 'place', {
            confirmed: true,
            unitId: u.id,
            revision: tr.revision,
            event: 'place',
            site: home.id
          });
        }
      }
    }
  }

  // New target for a unit between two sites: carry on to the edge's far end or turn back to its near end,
  // whichever makes the whole way (the part of the edge plus the onward path) cheaper in the given metric.
  #reroute(u, destId, metric) {
    const ph = this.phys.get(u.id);
    const vehicleOnly = u.kind === 'vehicle';
    const a = ph.path[ph.pathIdx];
    const b = ph.path[ph.pathIdx + 1];
    const weight = surface => (metric === 'time' ? 100 / (SURFACE_SPEED_PCT[surface] ?? 70) : 1);
    const cost = path => {
      let total = 0;
      for (let i = 0; i + 1 < path.length; i++) {
        const e = routeBetween(this.map, path[i], path[i + 1]);
        total += e.distanceM * weight(e.surface);
      }
      return total;
    };
    const ahead = shortestPathSites(this.map, b, destId, { vehicleOnly, metric });
    const behind = shortestPathSites(this.map, a, destId, { vehicleOnly, metric });
    const edgeWeight = weight(ph.edgeSurface);
    const aheadCost = ahead ? (ph.edgeDistM - ph.edgeProgressM) * edgeWeight + cost(ahead) : Infinity;
    const behindCost = behind ? ph.edgeProgressM * edgeWeight + cost(behind) : Infinity;
    if (!Number.isFinite(aheadCost) && !Number.isFinite(behindCost)) return { ok: false, reason: 'NO_PASSABLE_ROUTE' };
    if (aheadCost <= behindCost) {
      ph.path = [a].concat(ahead);
    } else {
      ph.path = [b].concat(behind);
      ph.edgeProgressM = ph.edgeDistM - ph.edgeProgressM;
    }
    ph.pathIdx = 0;
    return { ok: true, rerouted: true, path: ph.path.slice() };
  }

  #stepMovement(dt) {
    const tList = this.ledger.transportView();
    const uMap = new Map(this.ledger.view().units.map(u => [u.id, u]));
    for (const tr of tList) {
      const u = uMap.get(tr.id);
      if (!u || u.status !== 'active') continue;
      const ph = this.phys.get(u.id);
      const prof = getCombatProfile(u.type);

      if (ph.freePath && ph.freePath.length > 0 && (tr.phase === 'stationary' || tr.phase === 'moving')) {
        if (ph.huntHalted || ph.firePauseUntil > this.ledger.view().second) continue;
        const rVal = this.#roadAt(ph.x, ph.y);
        const surf = rVal === 2 ? 'road' : rVal === 1 ? 'dirt' : 'offroad';
        let speed = terrainSpeedMps(prof.speedMps, surf, u.kind);
        if (tr.towing) speed = (speed * TOWING_SPEED_PCT) / 100;
        if (ph.reversing) speed = Math.max(1, Math.floor(speed * 0.55));
        if ((u.kind === 'infantry' || u.kind === 'team') && (ph.suppression || 0) >= SUPPRESSION_PIN) speed = (speed * PINNED_SPEED_PCT) / 100;
        let moveLeft = speed * dt;
        while (moveLeft > 0 && ph.freeIdx < ph.freePath.length) {
          const wp = ph.freePath[ph.freeIdx];
          const dx = wp.x - ph.x;
          const dy = wp.y - ph.y;
          const d = Math.hypot(dx, dy);
          if (d > 0.5) {
            const sign = ph.reversing ? -1 : 1;
            ph.heading = { x: (dx / d) * sign, y: (dy / d) * sign };
          }
          if (d <= moveLeft) {
            ph.x = wp.x;
            ph.y = wp.y;
            moveLeft -= d;
            ph.freeIdx++;
          } else {
            ph.x = Math.round(ph.x + (dx * moveLeft) / d);
            ph.y = Math.round(ph.y + (dy * moveLeft) / d);
            moveLeft = 0;
          }
        }
        if (this.vis) ph.elevationM = Math.round(this.vis.groundM(ph.x, ph.y));
        if (ph.freeIdx >= ph.freePath.length) {
          ph.freePath = [];
          ph.freeIdx = 0;
          ph.reversing = false;
          if (ph.oneShotHunt) {
            ph.moveMode = 'march';
            ph.oneShotHunt = false;
          }
          if (ph.garrisonTarget && (u.kind === 'infantry' || u.kind === 'team')) {
            ph.garrison = ph.garrisonTarget;
            ph.garrisonTarget = null;
          }
          ph.coverFacing = ph.coverFacingTarget || null;
          if (ph.coverFacing) ph.heading = { x: ph.coverFacing.x, y: ph.coverFacing.y };
          ph.coverFacingTarget = null;
          this.#syncUnitSite(u, tr, ph);
        }
        continue;
      }

      if (ph.walkTo && tr.phase !== 'stationary') ph.walkTo = null;
      if (ph.walkTo) {
        // Walking to another place inside the same site (a player's spot order).
        let walkSpeed = terrainSpeedMps(prof.speedMps, 'offroad', u.kind);
        if (ph.reversing) walkSpeed = Math.max(1, Math.floor(walkSpeed * 0.55));
        const step = walkSpeed * dt;
        const d = distanceM(ph, ph.walkTo);
        if (d <= step) {
          ph.x = ph.walkTo.x;
          ph.y = ph.walkTo.y;
          ph.walkTo = null;
          ph.reversing = false;
          if (ph.oneShotHunt) {
            ph.moveMode = 'march';
            ph.oneShotHunt = false;
          }
          if (ph.garrisonTarget && (u.kind === 'infantry' || u.kind === 'team')) {
            ph.garrison = ph.garrisonTarget;
            ph.garrisonTarget = null;
          }
          ph.coverFacing = ph.coverFacingTarget || null;
          ph.coverFacingTarget = null;
        } else {
          ph.x = Math.round(ph.x + ((ph.walkTo.x - ph.x) * step) / d);
          ph.y = Math.round(ph.y + ((ph.walkTo.y - ph.y) * step) / d);
        }
        if (this.vis) ph.elevationM = Math.round(this.vis.groundM(ph.x, ph.y));
        continue;
      }
      if (tr.phase === 'flying' && ph.airDest) {
        const dest = ph.airDest;
        const d = distanceM(ph, dest);
        const stepDist = prof.speedMps * dt;
        if (d <= stepDist) {
          ph.x = dest.x;
          ph.y = dest.y;
          if (ph.airLandAfter) {
            const landSiteId = tr.target || this.map.spawns[u.side].homeSite;
            const res = this.ledger.transportEvent(u.side, u.id, tr.revision, 'land', {
              confirmed: true,
              unitId: u.id,
              revision: tr.revision,
              event: 'land',
              site: landSiteId,
              immediate: true
            });
            if (res.ok) {
              ph.x = dest.x;
              ph.y = dest.y;
              ph.elevationM = this.vis ? Math.round(this.vis.groundM(ph.x, ph.y)) : ph.elevationM;
              ph.airDest = null;
              ph.airHover = false;
              ph.airLandAfter = false;
              ph.flightTarget = null;
              ph.flightRemainS = 0;
            }
          } else {
            ph.airDest = null;
            ph.airHover = true;
            ph.elevationM = (this.vis ? Math.round(this.vis.groundM(ph.x, ph.y)) : ph.elevationM) + 40;
          }
        } else {
          const frac = Math.min(1.0, stepDist / Math.max(1, d));
          ph.x = Math.round(ph.x + (dest.x - ph.x) * frac);
          ph.y = Math.round(ph.y + (dest.y - ph.y) * frac);
          ph.elevationM = (this.vis ? Math.round(this.vis.groundM(ph.x, ph.y)) : ph.elevationM) + 40;
        }
        continue;
      }
      if (tr.phase === 'flying' && ph.flightTarget) {
        const dest = this.sitesById.get(ph.flightTarget);
        const totalDist = Math.max(1, distanceM(ph, dest));
        const stepDist = prof.speedMps * dt;
        if (ph.flightRemainS <= dt && this.ledger.view().second - tr.since >= 10) {
          const res = this.ledger.transportEvent(u.side, u.id, tr.revision, 'land', {
            confirmed: true,
            unitId: u.id,
            revision: tr.revision,
            event: 'land',
            site: dest.id
          });
          if (res.ok) {
            this.#settle(u, dest);
            ph.flightTarget = null;
            ph.flightRemainS = 0;
          }
        } else {
          const frac = Math.min(0.95, stepDist / totalDist);
          ph.x = Math.round(ph.x + (dest.x - ph.x) * frac);
          ph.y = Math.round(ph.y + (dest.y - ph.y) * frac);
          ph.elevationM = dest.elevationM + 120;
          ph.flightRemainS = Math.max(0, ph.flightRemainS - dt);
        }
      } else if (tr.phase === 'moving' && ph.path.length >= 2) {
        // I5: a hunting unit that met the enemy stays; one that stopped to fire waits for its next shot.
        if (ph.huntHalted || ph.firePauseUntil > this.ledger.view().second) continue;
        let speed = terrainSpeedMps(prof.speedMps, ph.edgeSurface, u.kind);
        if (tr.towing) speed = (speed * TOWING_SPEED_PCT) / 100;
        if (ph.reversing) speed = Math.max(1, Math.floor(speed * 0.55));
        // Pinned soldiers crawl.
        if ((u.kind === 'infantry' || u.kind === 'team') && (ph.suppression || 0) >= SUPPRESSION_PIN) speed = (speed * PINNED_SPEED_PCT) / 100;
        let moveLeft = speed * dt;
        while (moveLeft > 0 && ph.pathIdx < ph.path.length - 1) {
          const remain = ph.edgeDistM - ph.edgeProgressM;
          if (moveLeft >= remain) {
            moveLeft -= remain;
            ph.pathIdx++;
            const arrivedSite = this.sitesById.get(ph.path[ph.pathIdx]);
            ph.x = arrivedSite.x;
            ph.y = arrivedSite.y;
            ph.elevationM = arrivedSite.elevationM;
            if (ph.pathIdx < ph.path.length - 1) {
              const nextEdge = routeBetween(this.map, ph.path[ph.pathIdx], ph.path[ph.pathIdx + 1]);
              ph.edgeProgressM = 0;
              ph.edgeDistM = nextEdge.distanceM;
              ph.edgeSurface = nextEdge.surface;
            }
          } else {
            ph.edgeProgressM += moveLeft;
            moveLeft = 0;
            const a = this.sitesById.get(ph.path[ph.pathIdx]);
            const b = this.sitesById.get(ph.path[ph.pathIdx + 1]);
            const frac = ph.edgeProgressM / Math.max(1, ph.edgeDistM);
            const course = this.localCourses.get(a.id + '|' + b.id);
            if (course) {
              [ph.x, ph.y, ph.elevationM] = routePosition(course, frac);
            } else {
              ph.x = Math.round(a.x + (b.x - a.x) * frac);
              ph.y = Math.round(a.y + (b.y - a.y) * frac);
              ph.elevationM = Math.round(a.elevationM + (b.elevationM - a.elevationM) * frac);
            }
          }
        }
        if (ph.pathIdx >= ph.path.length - 1) {
          const destId = ph.path[ph.path.length - 1];
          const res = this.ledger.transportEvent(u.side, u.id, tr.revision, 'moveEnd', {
            confirmed: true,
            unitId: u.id,
            revision: tr.revision,
            event: 'moveEnd',
            site: destId
          });
          if (res.ok) {
            ph.path = [];
            ph.pathIdx = 0;
            this.#settle(u, this.sitesById.get(destId));
          }
        }
      }
    }
  }

  // Field supply jobs end after the transfer time if the carrier and the other end are still together; a carrier that
  // drove off (or a unit that left) drops the job.
  #stepLogistics(now) {
    for (const [carrierId, job] of [...this.supplyJobs]) {
      const lg = this.#lUnit(carrierId);
      const tr = this.#tUnit(carrierId);
      if (!lg || !lg.job || !tr) {
        this.supplyJobs.delete(carrierId);
        continue;
      }
      const otherTr = job.direction === 'unload' ? this.#tUnit(job.other) : null;
      const apart = tr.phase !== 'stationary' || tr.site !== job.site || (otherTr && (otherTr.phase !== 'stationary' || otherTr.site !== job.site));
      const side = this.ledger.view().units.find(x => x.id === carrierId)?.side;
      if (apart) {
        this.ledger.logisticsEvent(side, carrierId, lg.revision, 'cancel', {});
        this.supplyJobs.delete(carrierId);
        continue;
      }
      const res = this.ledger.logisticsEvent(side, carrierId, lg.revision, 'complete', {
        confirmed: true,
        unitId: carrierId,
        token: lg.job.token,
        other: lg.job.other,
        direction: lg.job.direction,
        revision: lg.revision,
        amount: lg.job.amount
      });
      if (res.ok) {
        this.supplyJobs.delete(carrierId);
        if (job.direction === 'unload') this.telemetry.resupplies[side]++;
      } else if (res.reason !== 'TRANSFER_PENDING') {
        this.ledger.logisticsEvent(side, carrierId, lg.revision, 'cancel', {});
        this.supplyJobs.delete(carrierId);
      }
    }
  }

  #stepSupport(now) {
    const sv = this.ledger.supportView();
    for (const m of sv.missions) {
      if (m.status !== 'inbound') continue;
      const delay = sv.delays[m.category];
      if (now - m.orderedAt < delay) continue;
      if (m.category === 'externalIndirect') {
        if (
          this.ledger.supportEvent(m.side, m.id, m.revision, 'complete', {
            confirmed: true,
            missionId: m.id,
            revision: m.revision,
            event: 'complete'
          }).ok
        ) {
          const site = this.sitesById.get(m.target);
          if (site) {
            this.smokeClouds.push({
              side: m.side,
              site: site.id,
              x: site.x,
              y: site.y,
              radiusM: SMOKE_RADIUS_M,
              expiresAt: now + SMOKE_DURATION_S
            });
          }
        }
      } else if (m.category === 'airSupply') {
        // Deliver to first co-located active FOB or stationary own unit at target
        const fob = this.ledger.logisticsView().depots.find(d => d.side === m.side && d.phase === 'active' && d.site === m.target);
        // The unit there that has room for the whole drop (a squad short of ammunition, not the truck beside it).
        const lMap = new Map(this.ledger.logisticsView().units.map(x => [x.id, x]));
        const kinds = new Map(this.ledger.view().units.map(x => [x.id, x]));
        const unit = this.ledger
          .transportView()
          .filter(t => t.side === m.side && t.phase === 'stationary' && t.site === m.target && kinds.get(t.id)?.status === 'active')
          .map(t => {
            const full = CARD_BY_TYPE.get(kinds.get(t.id)?.type)?.startingResources;
            const st = lMap.get(t.id)?.stock;
            const fitsAll = full && st && ['A', 'X', 'F', 'B', 'M'].every(k => st[k] + (m.payload?.[k] || 0) <= full[k]);
            return { t, fitsAll, room: full && st ? full.A - st.A + full.X - st.X : 0 };
          })
          .filter(x => x.fitsAll)
          .sort((a, b) => b.room - a.room)[0]?.t;
        const recId = fob ? fob.id : unit ? unit.id : null;
        const recRev = fob ? fob.revision : unit ? this.#lUnit(unit.id)?.revision : null;
        if (recId !== null && recRev !== null) {
          this.ledger.supportEvent(m.side, m.id, m.revision, 'complete', {
            confirmed: true,
            missionId: m.id,
            revision: m.revision,
            event: 'complete',
            recipient: recId,
            recipientRevision: recRev
          });
        }
      }
    }
  }

  // One sight-line rule for spotting, firing and the game screen: the visibility grid when the map has
  // one (terrain, roofs, woods; smoke on top), else the coarse site rule.
  #sees(from, to, { observerAir = false, targetAir = false, observerKind = 'infantry' } = {}) {
    if (!this.vis) return hasLos(this.map, from, to, this.smokeClouds, { observerAir, targetAir });
    if (observerAir || targetAir) return true;
    for (const cloud of this.smokeClouds) {
      // Smoke hides what is in it or behind it, at any distance (the observer inside a cloud is blind too).
      const r = cloud.radiusM || 180;
      const dx = to.x - from.x;
      const dy = to.y - from.y;
      const len2 = dx * dx + dy * dy;
      const t = len2 ? Math.max(0, Math.min(1, ((cloud.x - from.x) * dx + (cloud.y - from.y) * dy) / len2)) : 0;
      if ((from.x + dx * t - cloud.x) ** 2 + (from.y + dy * t - cloud.y) ** 2 <= r * r) return false;
    }
    return this.vis.sightLine(from, to, { eyeM: observerKind === 'infantry' || observerKind === 'team' ? EYE_M.infantry : EYE_M.vehicle }).visible;
  }

  // For the bridge and tests: what a unit standing at `from` sees of `to` (same rule as the match).
  lineOfSight(from, to, { observerAir = false, targetAir = false, observerKind = 'infantry' } = {}) {
    const visible = this.#sees(from, to, { observerAir, targetAir, observerKind });
    const reason = this.vis && !visible && !observerAir && !targetAir ? this.vis.sightLine(from, to).by || 'smoke' : undefined;
    return { visible, by: reason };
  }

  // What a unit sees, cell by cell, for the game's sight zones (WARNO style), by the same rules the
  // match uses: 0 = out of sight (terrain, roofs, woods or smoke in the way); 1 = in sight, but an enemy
  // squad hiding there would stay unseen at this distance (always so for buildings); 2 = in sight, and an
  // enemy squad there would be spotted. `at` moves the eye (a place the unit could go), else the unit's own.
  viewshed(side, unitId, at = null) {
    if (!this.vis) return { ok: false, reason: 'NO_VISIBILITY_GRID' };
    const u = this.ledger.view().units.find(x => x.id === unitId && x.side === side && x.status === 'active');
    if (!u) return { ok: false, reason: 'NOT_ACTIVE' };
    const ph = this.phys.get(u.id);
    const prof = getCombatProfile(u.type);
    const from = at && Number.isFinite(at.x) && Number.isFinite(at.y) ? { x: at.x, y: at.y } : { x: ph.x, y: ph.y };
    const conq = this.ledger.conquerView();
    const reconBonusPct = conq?.activeFunctions[side]?.includes('recon') ? 15 : 0;
    const squad = getCombatProfile(side === 'US' ? 'vdv_rifle' : 'us_rifle');
    const radiusM = Math.round((prof.visionM || 500) * (1 + Math.max(0, 30 + reconBonusPct) / 100));
    const cell = this.vis.data.cellM;
    const col0 = Math.max(0, Math.floor((from.x - radiusM) / cell));
    const row0 = Math.max(0, Math.floor((from.y - radiusM) / cell));
    const col1 = Math.min(Math.ceil(this.map.dimensions.widthM / cell) - 1, Math.floor((from.x + radiusM) / cell));
    const row1 = Math.min(Math.ceil(this.map.dimensions.heightM / cell) - 1, Math.floor((from.y + radiusM) / cell));
    const cols = col1 - col0 + 1;
    const rows = row1 - row0 + 1;
    const cells = new Uint8Array(cols * rows);
    const observerKind = u.kind;
    let seen = 0;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const p = { x: (col0 + c + 0.5) * cell, y: (row0 + r + 0.5) * cell };
        const dist = distanceM(from, p);
        if (dist > radiusM || !this.#sees(from, p, { observerKind })) continue;
        const range = this.vis.detectionRangeM(from, prof, p, squad, { reconBonusPct });
        const uncertain = KIND_UNCERTAIN.has(this.vis.kindAt(p.x, p.y));
        cells[r * cols + c] = !uncertain && dist <= range ? 2 : 1;
        seen++;
      }
    }
    return {
      ok: true, unitId, from, radiusM, visionM: prof.visionM, cellM: cell,
      col0, row0, columns: cols, rows, seen,
      cells: Buffer.from(cells).toString('base64')
    };
  }

  #updateDetection() {
    const now = this.ledger.view().second;
    const v = this.ledger.view();
    const tMap = new Map(this.ledger.transportView().map(x => [x.id, x]));
    const active = v.units.filter(u => u.status === 'active' && tMap.get(u.id).phase !== 'unplaced' && tMap.get(u.id).phase !== 'aboard');
    const conq = this.ledger.conquerView();

    for (const side of SIDES) {
      const enemy = side === 'US' ? 'VDV' : 'US';
      const spotted = new Set();
      const reconBonusPct = conq?.activeFunctions[side]?.includes('recon') ? 15 : 0;
      const own = active.filter(u => u.side === side);
      const foes = active.filter(u => u.side === enemy);

      for (const f of foes) {
        const fPh = this.phys.get(f.id);
        const fTr = tMap.get(f.id);
        const fSite = fTr.site ? this.sitesById.get(fTr.site) : null;
        const fProf = getCombatProfile(f.type);
        const targetAir = fTr.phase === 'flying';

        for (const o of own) {
          const oPh = this.phys.get(o.id);
          const oTr = tMap.get(o.id);
          const oSite = oTr.site ? this.sitesById.get(oTr.site) : null;
          const oProf = getCombatProfile(o.type);
          const observerAir = oTr.phase === 'flying';
          const range = this.vis
            ? this.vis.detectionRangeM(oPh, oProf, fPh, fProf, {
                reconBonusPct,
                targetAir,
                targetMoving: fTr.phase === 'moving' || Boolean(fPh.walkTo),
                targetFired: fPh.firedAt !== undefined && now - fPh.firedAt <= FIRED_REVEAL_S,
                targetProne: fPh.posture === 'prone'
              })
            : detectionRangeM(oSite, oProf, fSite, fProf, { reconBonusPct, targetAir });
          if (distanceM(oPh, fPh) <= range && this.#sees(oPh, fPh, { observerAir, targetAir, observerKind: o.kind })) {
            spotted.add(f.id);
            break;
          }
        }
      }
      this.spotted[side] = spotted;
    }
  }

  // I5: is the unit really on the move this tick (a hunting unit that stopped, or one that stopped to fire, is not)?
  // Fire on the move by default for vehicles and aircraft; soldiers stop to fire unless told to fire on the move.
  #fireMoveOf(u, ph) {
    return ph.fireMove || (u.kind === 'infantry' || u.kind === 'team' ? 'stop' : 'fire');
  }

  // A new move order: a hunting unit that had stopped goes on, a stop to fire ends.
  #resumeMarch(ph) {
    ph.huntHalted = false;
    ph.firePauseUntil = 0;
  }

  #onTheMove(tr, ph, now) {
    return tr.phase === 'moving' && !ph.huntHalted && !(ph.firePauseUntil > now);
  }

  // I5: the posture the simulation gives a unit (the game shows the same): moving; standing at ease; in a fight
  // crouching in cover and lying in the open; a set-up machine gun lies (crouches behind a building's wall);
  // a pinned unit lies. In a crater they kneel to see over its bank. The player's stance order (prone, crouch) holds whenever the unit is not moving.
  #postureOf(u, tr, ph, prof, now) {
    if (u.kind === 'air' || u.kind === 'vehicle' || u.kind === 'towed') return tr.phase === 'moving' ? 'moving' : 'stand';
    if (this.#onTheMove(tr, ph, now) || ph.walkTo) return 'moving';
    if (ph.stance === 'prone' || ph.stance === 'crouch') return ph.stance;
    const kind = this.vis ? this.vis.kindAt(ph.x, ph.y) : 0;
    const open = (kind === 0 || kind === 1) && !this.#craterCover(ph);
    if ((ph.suppression || 0) >= SUPPRESSION_PIN) return 'prone';
    if (prof.weapons.some(w => w.setupS) && ph.stillSince != null) return open || kind === 2 ? 'prone' : 'crouch';
    const engaged = (ph.firedAt !== undefined && now - ph.firedAt <= ENGAGED_S) || (ph.underFireAt !== undefined && now - ph.underFireAt <= ENGAGED_S);
    if (!engaged) return 'stand';
    return open ? 'prone' : 'crouch';
  }

  // I5: how well the target is covered where it is (0..90): the ground it stands on, the site's cover where it holds
  // a site, its posture; vehicles are big (half of it standing, little on the move); aircraft 10.
  #coverOf(target, tTr, tPh, shooterPh = null) {
    if (tTr.phase === 'flying') return 10;
    const grid = this.vis ? GRID_COVER[this.vis.kindAt(tPh.x, tPh.y)] ?? 10 : null;
    const site = tTr.phase === 'stationary' && tTr.site ? this.sitesById.get(tTr.site).cover : null;
    const moving = tPh.posture === 'moving';
    let cover;
    if (target.kind === 'vehicle' || target.kind === 'towed') {
      cover = moving ? (grid ?? 20) * 0.3 : Math.max(grid ?? 0, site ?? 20) * 0.5;
    } else if (moving) {
      cover = grid ?? 20;
    } else {
      cover = Math.max(grid ?? 0, site ?? 20) + (POSTURE_COVER[tPh.posture] || 0);
      if (tPh.garrison) {
        cover = Math.max(cover, 75);
      } else if (target.kind !== 'air' && this.#craterCover(tPh)) {
        // A hole covers from every side, so nobody flanks it.
        cover = Math.max(cover, this.#craterCover(tPh) + (POSTURE_COVER[tPh.posture] || 0));
      } else if (shooterPh && tPh.coverFacing) {
        const dx = shooterPh.x - tPh.x;
        const dy = shooterPh.y - tPh.y;
        const len = Math.hypot(dx, dy);
        if (len > 1) {
          const dot = (dx * tPh.coverFacing.x + dy * tPh.coverFacing.y) / len;
          if (dot <= -0.25) {
            // Flanked from behind: directional cover is negated, leaving only posture bonus.
            cover = Math.min(cover, 10 + (POSTURE_COVER[tPh.posture] || 0));
          } else if (dot < 0.35) {
            // Flanked from the side: partial directional protection.
            cover = Math.round(cover * 0.55);
          }
        }
      }
    }
    return Math.min(MAX_COVER, Math.round(cover));
  }

  #craterCover(at) {
    let near = 0;
    for (const c of this.craters) if (distanceM(c, at) <= CRATER_REACH_M) near++;
    return CRATER_COVER[Math.min(near, CRATER_COVER.length - 1)];
  }

  // Only in the open and in the scrub: a wood or a house is better cover anyway, and its trees and walls stay standing.
  #addCrater(x, y, radiusM) {
    if (!this.vis || this.vis.kindAt(x, y) > 1 || x < 0 || y < 0 || x > this.map.dimensions.widthM || y > this.map.dimensions.heightM) return;
    if (this.craters.length >= MAX_CRATERS || this.craters.some(c => distanceM(c, { x, y }) < CRATER_APART_M)) return;
    this.craters.push({ x: Math.round(x), y: Math.round(y), radiusM });
  }

  // Where a big shell comes down: by the target when it hit, well off it when it missed.
  #shellFalls(at, hit, radiusM) {
    const angle = this.shellPrng.nextFloat() * Math.PI * 2;
    const off = hit ? this.shellPrng.nextInt(3, 7) : this.shellPrng.nextInt(9, 22);
    const fall = { x: Math.round(at.x + Math.cos(angle) * off), y: Math.round(at.y + Math.sin(angle) * off) };
    this.#addCrater(fall.x, fall.y, radiusM);
    return fall;
  }

  // I5: a hunting squad that met the enemy steps to the best cover within reach (a house, a wood, a hedge, a crater).
  #seekCover(ph) {
    if (!this.vis) return;
    const cell = this.vis.data.cellM;
    let best = null;
    for (let dy = -HUNT_COVER_REACH_M; dy <= HUNT_COVER_REACH_M; dy += cell) {
      for (let dx = -HUNT_COVER_REACH_M; dx <= HUNT_COVER_REACH_M; dx += cell) {
        const d = Math.hypot(dx, dy);
        if (d > HUNT_COVER_REACH_M) continue;
        const x = ph.x + dx;
        const y = ph.y + dy;
        const score = (GRID_COVER[this.vis.kindAt(x, y)] ?? 0) * 10 - d;
        if (!best || score > best.score) best = { x: Math.round(x), y: Math.round(y), score };
      }
    }
    for (const c of this.craters) {
      const score = this.#craterCover(c) * 10 - distanceM(c, ph);
      if (distanceM(c, ph) <= HUNT_COVER_REACH_M && (!best || score > best.score)) best = { x: c.x, y: c.y, score };
    }
    if (best) {
      ph.x = best.x;
      ph.y = best.y;
      ph.elevationM = Math.round(this.vis.groundM(ph.x, ph.y));
    }
  }

  #stepCombat(now) {
    // Symmetric alternation of firing evaluation order per tick based on PRNG
    const order = this.prng.chanceBps(5000) ? ['US', 'VDV'] : ['VDV', 'US'];
    const v = this.ledger.view();
    const tMap = new Map(this.ledger.transportView().map(x => [x.id, x]));
    const expMap = new Map(this.ledger.experienceView().units.map(x => [x.id, x]));
    // Weapons a unit can pay for now (ammo, crew): a squad out of grenades still fires its rifles. The phase is left
    // out here (fire on the move and from the air have their own rules below).
    const armed = new Map(
      this.ledger.equipmentView().map(x => {
        const ph = this.phys.get(x.id);
        // An opened pack still fires when the ledger has no whole pack left.
        const open = Object.keys(SALVOS_PER_PACK).filter(k => (ph?.pack?.[k] || 0) > 0);
        return [x.id, new Set([...x.actions.filter(a => a.ready || a.reason === 'WRONG_PHASE').map(a => a.id), ...open])];
      })
    );

    // Pressure fades, then every unit takes its posture for this tick.
    for (const u of v.units) {
      if (u.status !== 'active') continue;
      const ph = this.phys.get(u.id);
      const tr = tMap.get(u.id);
      if (!ph || !tr) continue;
      ph.suppression = Math.max(0, (ph.suppression || 0) - SUPPRESSION_DECAY_PER_S * this.stepSeconds);
      // Still since when (a walk inside the site counts as moving): crew weapons need time to set up.
      const still = (tr.phase === 'stationary' && !ph.walkTo) || (tr.phase === 'moving' && !this.#onTheMove(tr, ph, now));
      if (!still) ph.stillSince = null;
      else if (ph.stillSince == null) ph.stillSince = now;
      ph.posture = this.#postureOf(u, tr, ph, getCombatProfile(u.type), now);
    }

    for (const side of order) {
      const enemy = side === 'US' ? 'VDV' : 'US';
      const shooters = v.units.filter(u => u.side === side && u.status === 'active');
      for (const s of shooters) {
        const sTr = tMap.get(s.id);
        if (!sTr || sTr.phase === 'unplaced' || sTr.phase === 'aboard') continue;
        const sPh = this.phys.get(s.id);
        if (sTr.phase === 'stationary' && sPh.walkTo) continue;
        if (now < sPh.cooldownUntil) continue;
        // Fire discipline (player orders; the AI leaves every unit on free fire):
        // hold = never fires; return = fires only once the enemy has spotted it or shot at it (an ambush
        // waits for the enemy to stumble on it); free = fires at whatever it sees in range.
        const fireMode = sPh.fireMode || 'free';
        const sProf = getCombatProfile(s.type);
        if (!sProf.weapons.length) continue;
        const ground = s.kind !== 'air';
        let onMove = ground && this.#onTheMove(sTr, sPh, now);
        const stopToFire = onMove && this.#fireMoveOf(s, sPh) === 'stop';

        // Pick best spotted enemy in range
        const foes = v.units.filter(
          u => u.side === enemy && u.status === 'active' && this.spotted[side].has(u.id)
        );
        let best = null;
        for (const f of foes) {
          const fTr = tMap.get(f.id);
          if (!fTr || fTr.phase === 'aboard') continue;
          const fPh = this.phys.get(f.id);
          const fProf = getCombatProfile(f.type);
          const dist = distanceM(sPh, fPh);
          for (const w of sProf.weapons) {
            if (!armed.get(s.id)?.has(w.action)) continue;
            if (dist < w.minRangeM || dist > w.rangeM) continue;
            if (onMove && !stopToFire && (!w.onMove || dist > (w.rangeM * MOVING_REACH_PCT[s.kind === 'vehicle' ? 'vehicle' : 'infantry']) / 100)) continue;
            if (w.setupS && !stopToFire && (sPh.stillSince == null || now - sPh.stillSince < w.setupS)) continue;
            // A helicopter on the ground is a soft vehicle like any truck (in the air it takes anti-air weapons).
            const fClass = fProf.armorClass === 'air' && fTr.phase !== 'flying' ? 'light' : fProf.armorClass;
            const dmgKey =
              fClass === 'infantry'
                ? 'antiInfantry'
                : fClass === 'light'
                  ? 'antiLight'
                  : fClass === 'armored'
                    ? 'antiArmor'
                    : 'antiAir';
            const power = w[dmgKey];
            if (power <= 0) continue;
            const sameBuilding = Boolean(sPh.garrison && fPh.garrison && sPh.garrison === fPh.garrison);
            if (!sameBuilding && !w.indirect && !this.#sees(sPh, fPh, { observerAir: sTr.phase === 'flying', targetAir: fTr.phase === 'flying', observerKind: s.kind })) {
              continue;
            }
            // The shot it would be: the weapon and target with the best expected effect (I5b; before, the strongest
            // weapon at the nearest target, whatever its chance).
            let hitBps = hitChanceBps({
              power,
              infantryShooter: sProf.armorClass === 'infantry',
              men: expMap.get(s.id)?.assigned || 1,
              cover: sameBuilding ? 10 : this.#coverOf(f, fTr, fPh, sPh),
              heightM: sameBuilding ? 0 : sPh.elevationM - fPh.elevationM,
              tier: expMap.get(s.id)?.tier || 'green',
              posture: sPh.posture,
              weapon: w,
              distM: sameBuilding ? Math.min(dist, 15) : dist,
              onMove: onMove && !stopToFire ? (s.kind === 'vehicle' || s.kind === 'towed' ? 'vehicle' : 'infantry') : null,
              suppression: sPh.suppression || 0
            });
            if (sameBuilding) hitBps = Math.min(9500, Math.round(hitBps * 1.85));
            const isFocus = Boolean(sPh.focusTarget && sPh.focusTarget === f.id);
            const score = hitBps * (w.casualties || 1) * (fProf.armorClass === 'infantry' ? 1 : power / 25) - dist / 10 + (sameBuilding ? 5000 : 0) + (isFocus ? 20000 : 0);
            if (!best || score > best.score) best = { target: f, targetPh: fPh, targetTr: fTr, targetProf: fProf, weapon: w, power, dist, score, hitBps };
          }
        }

        // Movement orders meet the enemy (I5): a hunting unit stops for good (a squad goes to cover close by) when it
        // finds a target or comes under fire; on "stop to fire" the unit halts while it has something to shoot at.
        if (onMove && sPh.moveMode === 'hunt' && (best || (sPh.underFireAt !== undefined && now - sPh.underFireAt <= this.stepSeconds * 2))) {
          sPh.huntHalted = true;
          if (s.kind === 'infantry' || s.kind === 'team') this.#seekCover(sPh);
          onMove = false;
        }
        if (!best) { sPh.aimingAt = null; continue; }
        if (fireMode === 'hold') { sPh.aimingAt = null; continue; }
        sPh.aimingAt = best.target.id;
        if (fireMode === 'return' && !this.spotted[enemy].has(s.id) && !(sPh.underFireAt !== undefined && now - sPh.underFireAt <= RETURN_FIRE_MEMORY_S)) continue;
        // Pinned soldiers keep their heads down.
        if ((s.kind === 'infantry' || s.kind === 'team') && (sPh.suppression || 0) >= SUPPRESSION_PIN) continue;
        // Fire discipline (I5b): ammunition is not spent on shots with next to no chance; a unit under fire answers
        // at worse odds.
        const underFire = sPh.underFireAt !== undefined && now - sPh.underFireAt <= RETURN_FIRE_MEMORY_S;
        if (best.hitBps < (underFire ? FIRE_MIN_UNDER_FIRE_BPS : FIRE_MIN_BPS)) continue;
        // Stop to fire: only a unit that is going to shoot stops (one holding its fire walks on).
        if (stopToFire) {
          // Long enough for a crew weapon to set up (and then fire) before the unit walks on.
          sPh.firePauseUntil = now + Math.max(best.weapon.cooldownS, best.weapon.setupS || 0) + this.stepSeconds * 2;
          onMove = false;
          if (best.weapon.setupS && (sPh.stillSince == null || now - sPh.stillSince < best.weapon.setupS)) continue;
        }

        // Spend real finite ammo (A or X) via LogisticsDomain / TransportDomain
        let fireOk = false;
        if (s.kind === 'air' && sTr.phase === 'flying') {
          fireOk = this.ledger.transportEvent(side, s.id, sTr.revision, 'support', {
            confirmed: true,
            unitId: s.id,
            revision: sTr.revision,
            event: 'support',
            action: best.weapon.action
          }).ok;
        } else {
          const per = SALVOS_PER_PACK[best.weapon.action] || 1;
          sPh.pack = sPh.pack || {};
          if (per > 1 && (sPh.pack[best.weapon.action] || 0) > 0) {
            sPh.pack[best.weapon.action]--;
            fireOk = true;
          } else {
            const lg = this.#lUnit(s.id);
            fireOk = this.ledger.logisticsEvent(side, s.id, lg.revision, 'consume', {
              confirmed: true,
              unitId: s.id,
              revision: lg.revision,
              action: best.weapon.action
            }).ok;
            if (fireOk && per > 1) sPh.pack[best.weapon.action] = per - 1;
          }
        }
        if (!fireOk) continue;

        // Non-turreted towed artillery (D-30, M102) must traverse its trail before firing outside a ±45° arc.
        if (s.type === 'us_art' || s.type === 'vdv_d30') {
          const adx = best.targetPh.x - sPh.x;
          const ady = best.targetPh.y - sPh.y;
          const alen = Math.hypot(adx, ady);
          if (alen > 1 && sPh.heading) {
            const dot = (adx * sPh.heading.x + ady * sPh.heading.y) / alen;
            if (dot < 0.7) {
              sPh.heading = { x: adx / alen, y: ady / alen };
              sPh.cooldownUntil = now + 2;
              continue;
            }
          }
        }

        sPh.aimingAt = best.target.id;
        sPh.cooldownUntil = now + best.weapon.cooldownS;
        sPh.cooldownTotal = best.weapon.cooldownS;
        sPh.firedAt = now;
        best.targetPh.underFireAt = now;
        this.telemetry.shotsFired[side]++;
        this.#unitStat(s.type).shots++;
        this.fireEvents.push({ from: s.id, to: best.target.id, fx: sPh.x, fy: sPh.y, tx: best.targetPh.x, ty: best.targetPh.y, side });

        // Hit probability (I5, engine/fire_model.js): power, headcount, the target's cover where it is, height, crew
        // tier, posture, range, on the move, own suppression (worked out with the choice of target above).
        const w = best.weapon;
        const hitBps = best.hitBps;
        const hit = this.prng.chanceBps(hitBps);
        if (w.craterM) this.fireEvents.at(-1).fall = this.#shellFalls(best.targetPh, hit, w.craterM);
        // Every shot presses the target down, a hit more; vehicles' crews feel it half as much.
        const tInf = best.targetProf.armorClass === 'infantry';
        best.targetPh.suppression = Math.min(100, (best.targetPh.suppression || 0) + Math.round(w.suppress * (hit ? 1.5 : 1) * (tInf ? 1 : 0.5)));
        if (!hit) continue;
        this.telemetry.hits[side]++;
        this.#unitStat(s.type).hits++;

        // Apply real domain damage
        this.#applyHit(side, s.id, best.target, best.targetProf, best.power, w.casualties || 1, sPh);
      }
    }
  }

  #applyHit(attackerSide, attackerId, target, targetProf, power, casualties = 1, attackerPh = null) {
    const enemy = target.side;
    if (targetProf.armorClass === 'infantry') {
      // A blast (grenade, shell, rocket) can take out more than one man: each one past the first at 50%.
      let count = 1;
      for (let i = 1; i < casualties; i++) if (this.prng.chanceBps(5000)) count++;
      for (let i = 0; i < count; i++) this.#hitSoldier(attackerSide, attackerId, target);
      return;
    }
    this.#hitHull(attackerSide, attackerId, target, targetProf, power, attackerPh);
  }

  #hitSoldier(attackerSide, attackerId, target) {
    const enemy = target.side;
    const slots = new Set(this.ledger.manifest().personnel.slots.filter(s => s.unit === target.id).map(s => s.id));
    const alive = this.ledger.personnel().filter(p => p.status === 'assigned' && slots.has(p.slot));
    if (!alive.length) return;
    const victim = this.prng.pick(alive);
    const lethal = this.prng.chanceBps(3500);
    const ev = lethal ? 'death' : 'wound';
    if (this.ledger.personEvent(enemy, victim.id, victim.revision, ev).ok) {
      // member: the soldier's place in the unit's roster (the same order as the squad's figures).
      const roster = this.ledger.manifest().personnel.slots.filter(sl => sl.unit === target.id).map(sl => sl.id);
      this.hitEvents.push({ from: attackerId, to: target.id, kind: ev, member: roster.indexOf(victim.slot), person: victim.id });
      if (lethal) this.telemetry.killsInflicted[attackerSide]++;
      else this.telemetry.woundsInflicted[attackerSide]++;
      this.#awardShooterXp(attackerSide, attackerId, lethal ? 25 : 15);
      // The last man down: the squad is gone (before, an empty squad stayed on the map and held its sector).
      if (alive.length === 1) {
        const u = this.ledger.view().units.find(x => x.id === target.id);
        const tr = this.#tUnit(target.id);
        if (u && u.status === 'active') {
          const site = tr?.site || this.map.spawns[enemy].homeSite;
          if (this.ledger.event(enemy, target.id, u.revision, 'loss', [], { passengers: [], patients: [], objectiveSite: site }).ok) {
            this.telemetry.unitsLost[enemy]++;
            this.#unitStat(target.type).lost++;
            this.#awardShooterXp(attackerSide, attackerId, 45);
          }
        }
      }
    }
  }

  #hitHull(attackerSide, attackerId, target, targetProf, power, attackerPh = null) {
    const enemy = target.side;
    // Vehicle / Air hull HP + equipment faults + terminal loss
    const ph = this.phys.get(target.id);
    // CoH/WARNO directional vehicle armor: front = 1.0x, side flank = 1.45x, rear = 2.0x.
    let aspect = 'front';
    let effPower = power;
    if (target.kind === 'vehicle' && attackerPh && ph.heading) {
      const dx = attackerPh.x - ph.x;
      const dy = attackerPh.y - ph.y;
      const len = Math.hypot(dx, dy);
      if (len > 1) {
        const dot = (dx * ph.heading.x + dy * ph.heading.y) / len;
        if (dot <= -0.45) {
          aspect = 'rear';
          effPower = Math.round(power * 2.0);
        } else if (dot < 0.45) {
          aspect = 'side';
          effPower = Math.round(power * 1.45);
        }
      }
    }
    ph.hullHp = Math.max(0, ph.hullHp - effPower);
    if (ph.hullHp > 0) {
      this.hitEvents.push({ from: attackerId, to: target.id, kind: 'hull', aspect, hullHp: ph.hullHp, maxHullHp: ph.maxHullHp });
      // Chance of non-lethal equipment fault (AW-11)
      if (this.prng.chanceBps(2500)) {
        const eq = this.ledger.equipmentView().find(e => e.id === target.id);
        if (eq && eq.condition) {
          const ch = this.prng.pick(['mobility', 'operation', 'communication'].filter(f => eq.condition[f]));
          if (ch) {
            if (
              this.ledger.equipmentEvent(enemy, target.id, eq.condition.revision, 'fault', {
                confirmed: true,
                unitId: target.id,
                revision: eq.condition.revision,
                event: 'fault',
                channel: ch
              }).ok
            ) {
              this.telemetry.faultsInflicted[attackerSide]++;
              this.hitEvents.push({ from: attackerId, to: target.id, kind: 'fault', channel: ch });
            }
          }
        }
      }
      this.#awardShooterXp(attackerSide, attackerId, 20);
      return;
    }

    // Terminal kit loss with explicit crew, passenger, patient, and objective dispositions
    const u = this.ledger.view().units.find(x => x.id === target.id);
    if (!u || u.status !== 'active') return;
    const slots = new Set(this.ledger.manifest().personnel.slots.filter(s => s.unit === target.id).map(s => s.id));
    const crew = this.ledger.personnel().filter(p => p.status === 'assigned' && slots.has(p.slot));
    const crewDisp = crew.map(p => ({
      id: p.id,
      revision: p.revision,
      status: this.prng.chanceBps(4500) ? 'dead' : 'wounded'
    }));

    const tr = this.#tUnit(target.id);
    const passengers = (tr.passengers || []).map(pid => {
      const pSlots = new Set(this.ledger.manifest().personnel.slots.filter(s => s.unit === pid).map(s => s.id));
      const pMembers = this.ledger.personnel().filter(p => p.status === 'assigned' && pSlots.has(p.slot));
      return {
        id: pid,
        people: pMembers.map(p => ({ id: p.id, revision: p.revision, status: this.prng.chanceBps(4000) ? 'dead' : 'wounded' }))
      };
    });

    const patients = this.ledger
      .medicalView()
      .patients.filter(p => p.carrier === target.id)
      .map(p => ({ id: p.id, revision: p.personRevision, status: this.prng.chanceBps(4000) ? 'dead' : 'wounded' }));

    const dropSite = tr.site || this.map.spawns[enemy].homeSite;
    const delivery = { passengers, patients, objectiveSite: dropSite };
    if (this.ledger.event(enemy, target.id, u.revision, 'loss', crewDisp, delivery).ok) {
      this.telemetry.unitsLost[enemy]++;
      this.hitEvents.push({ from: attackerId, to: target.id, kind: 'destroyed', x: ph.x, y: ph.y, crewDead: crewDisp.filter(c => c.status === 'dead').length, passengersDead: passengers.reduce((n, p) => n + p.people.filter(x => x.status === 'dead').length, 0) + patients.filter(p => p.status === 'dead').length });
      this.#unitStat(target.type).lost++;
      this.#awardShooterXp(attackerSide, attackerId, 45);
    }
  }

  #awardShooterXp(side, unitId, amount) {
    const slots = new Set(this.ledger.manifest().personnel.slots.filter(s => s.unit === unitId).map(s => s.id));
    const expPeople = this.ledger.experienceView().people.filter(p => p.status === 'assigned' && slots.has(p.slot));
    for (const p of expPeople) {
      this.ledger.experienceEvent(side, p.id, p.revision, 'award', {
        confirmed: true,
        personId: p.id,
        revision: p.revision,
        personRevision: p.personRevision,
        event: 'award',
        amount,
        source: 'action'
      });
    }
  }

  // Fighting troops of a side at a site (I5b): soldiers there with something to fire, or a squad that can take
  // ground. Trucks, helicopters on the pad and teams out of ammunition do not dispute a place.
  #fightersAt(side, site) {
    const uMap = new Map(this.ledger.view().units.map(u => [u.id, u]));
    const lMap = new Map(this.ledger.logisticsView().units.map(x => [x.id, x]));
    const men = new Map(this.ledger.experienceView().units.map(x => [x.id, x.assigned]));
    return this.ledger.transportView().some(t => {
      if (t.side !== side || t.site !== site || t.phase !== 'stationary') return false;
      const u = uMap.get(t.id);
      if (!u || u.status !== 'active' || u.kind === 'air' || !men.get(t.id)) return false;
      const prof = getCombatProfile(u.type);
      const st = lMap.get(t.id)?.stock;
      return prof.canCapture || (prof.weapons.some(w => w.antiInfantry > 0) && st && st.A + st.X > 0);
    });
  }

  #captureBarOf(sec) {
    if (!this.captureBar.has(sec.id)) this.captureBar.set(sec.id, sec.owner === 'US' ? 100 : sec.owner === 'VDV' ? -100 : 0);
    return this.captureBar.get(sec.id);
  }

  // The squads of a side that pull at a site: [{ id, men }].
  #pullersAt(side, site) {
    const uMap = new Map(this.ledger.view().units.map(u => [u.id, u]));
    const men = new Map(this.ledger.experienceView().units.map(x => [x.id, x.assigned]));
    return this.ledger
      .transportView()
      .filter(t => t.side === side && t.site === site && t.phase === 'stationary')
      .map(t => ({ id: t.id, u: uMap.get(t.id), men: men.get(t.id) || 0 }))
      .filter(x => x.u && x.u.status === 'active' && x.men > 0 && getCombatProfile(x.u.type).canCapture);
  }

  // Syncs a ground unit's ledger site to its actual physical site (preserving exact x, y, elevation)
  // so freeMove units properly capture, contest, and board at their real map location.
  #syncUnitSite(u, tr, ph, forcedSiteId = null) {
    if (!u || !tr || !ph || u.kind === 'air') return;
    if (tr.phase !== 'stationary' && tr.phase !== 'moving') return;
    const targetSite = forcedSiteId
      ? this.sitesById.get(forcedSiteId)
      : this.map.sites.reduce((best, s) => (!best || distanceM(ph, s) < distanceM(ph, best) ? s : best), null);
    if (!targetSite) return;
    if (tr.phase === 'stationary' && tr.site === targetSite.id) return;
    const savedX = ph.x;
    const savedY = ph.y;
    const savedElev = ph.elevationM;
    let curTr = tr;
    if (curTr.phase === 'stationary') {
      const rStart = this.ledger.transportEvent(u.side, u.id, curTr.revision, 'moveStart', {
        confirmed: true, unitId: u.id, revision: curTr.revision, event: 'moveStart'
      });
      if (!rStart.ok) return;
      curTr = this.#tUnit(u.id);
    }
    if (curTr && curTr.phase === 'moving') {
      this.ledger.transportEvent(u.side, u.id, curTr.revision, 'moveEnd', {
        confirmed: true, unitId: u.id, revision: curTr.revision, event: 'moveEnd', site: targetSite.id
      });
    }
    ph.x = savedX;
    ph.y = savedY;
    ph.elevationM = savedElev;
  }

  #stepCapture(cv, dt) {
    // Ensure any stationary ground unit physically inside a sector's capture radius has its ledger site synced.
    const uMapCap = new Map(this.ledger.view().units.map(u => [u.id, u]));
    for (const tr of this.ledger.transportView()) {
      if (tr.phase !== 'stationary') continue;
      const u = uMapCap.get(tr.id);
      if (!u || u.status !== 'active' || u.kind === 'air') continue;
      const ph = this.phys.get(u.id);
      if (!ph || (ph.freePath && ph.freePath.length > 0)) continue;
      for (const sec of cv.sectors) {
        if (tr.site === sec.site) break;
        const sObj = this.sitesById.get(sec.site);
        if (sObj && distanceM(ph, sObj) <= Math.max(45, (sObj.radiusM || 60) * 0.5)) {
          this.#syncUnitSite(u, tr, ph, sec.site);
          break;
        }
      }
    }
    for (const sec of cv.sectors) {
      const us = this.#pullersAt('US', sec.site);
      const vdv = this.#pullersAt('VDV', sec.site);
      const net = us.reduce((n, x) => n + x.men, 0) - vdv.reduce((n, x) => n + x.men, 0);
      let bar = this.#captureBarOf(sec);
      if (net) bar = Math.max(-100, Math.min(100, bar + Math.max(-CAPTURE_MAX_PER_S, Math.min(CAPTURE_MAX_PER_S, net * CAPTURE_PER_MAN_S)) * dt));
      this.captureBar.set(sec.id, bar);
      const cur = this.ledger.conquerView().sectors.find(x => x.id === sec.id);
      const event = (side, type, unitId) =>
        this.ledger.conquerEvent(side, cur.id, cur.revision, type, { confirmed: true, sectorId: cur.id, revision: cur.revision, event: type, unitId }).ok;
      // Past the middle: the owner loses it.
      if (cur.owner === 'US' && bar <= 0 && vdv.length) event('VDV', 'neutralize', vdv[0].id);
      else if (cur.owner === 'VDV' && bar >= 0 && us.length) event('US', 'neutralize', us[0].id);
      const now2 = this.ledger.conquerView().sectors.find(x => x.id === sec.id);
      // At the end: taken, once the enemy's fighting troops are gone.
      if (bar >= 100 && now2.owner !== 'US' && us.length && !this.#fightersAt('VDV', sec.site)) {
        if (now2.contested) this.ledger.conquerEvent('US', now2.id, now2.revision, 'clearContest', { confirmed: true, sectorId: now2.id, revision: now2.revision, event: 'clearContest' });
        const n3 = this.ledger.conquerView().sectors.find(x => x.id === sec.id);
        if (this.ledger.conquerEvent('US', n3.id, n3.revision, 'capture', { confirmed: true, sectorId: n3.id, revision: n3.revision, event: 'capture', unitId: us[0].id }).ok) this.telemetry.captures.US++;
      } else if (bar <= -100 && now2.owner !== 'VDV' && vdv.length && !this.#fightersAt('US', sec.site)) {
        if (now2.contested) this.ledger.conquerEvent('VDV', now2.id, now2.revision, 'clearContest', { confirmed: true, sectorId: now2.id, revision: now2.revision, event: 'clearContest' });
        const n3 = this.ledger.conquerView().sectors.find(x => x.id === sec.id);
        if (this.ledger.conquerEvent('VDV', n3.id, n3.revision, 'capture', { confirmed: true, sectorId: n3.id, revision: n3.revision, event: 'capture', unitId: vdv[0].id }).ok) this.telemetry.captures.VDV++;
      }
    }
  }

  #stepConquer(now) {
    const cv = this.ledger.conquerView();
    if (!cv || cv.score.winner !== null) return;
    this.#stepCapture(cv, this.stepSeconds);

    for (const s of this.ledger.conquerView().sectors) {
      const presentUS = this.#fightersAt('US', s.site);
      const presentVDV = this.#fightersAt('VDV', s.site);
      const shouldContest = presentUS && presentVDV;
      if (shouldContest !== s.contested) {
        this.ledger.conquerEvent('US', s.id, s.revision, shouldContest ? 'contest' : 'clearContest', {
          confirmed: true,
          sectorId: s.id,
          revision: s.revision,
          event: shouldContest ? 'contest' : 'clearContest'
        });
      }
    }

    const latest = this.ledger.conquerView();
    if (now - latest.score.lastTickAt >= latest.tickIntervalSeconds) {
      this.ledger.conquerEvent('US', 'conq:score', latest.score.revision, 'tick', {
        confirmed: true,
        sectorId: 'conq:score',
        revision: latest.score.revision,
        event: 'tick'
      });
    }
    const afterTick = this.ledger.conquerView();
    if (afterTick.score.winner === null && now >= this.ledger.manifest().duration) {
      this.ledger.conquerEvent('US', 'conq:score', afterTick.score.revision, 'finalize', {
        confirmed: true,
        sectorId: 'conq:score',
        revision: afterTick.score.revision,
        event: 'finalize'
      });
    }
  }

  #stepExtraction() {
    const ev = this.ledger.extractionView();
    if (!ev || ev.score.winner !== null) return;
    const uMap = new Map(this.ledger.view().units.map(u => [u.id, u]));
    const men = new Map(this.ledger.experienceView().units.map(x => [x.id, x.assigned]));
    const tList = this.ledger.transportView();
    const pull = (side, site) =>
        // The carriers' crews load the crate; enemy fighters at the crate stop the loading (troops guard it).
        this.#fightersAt(side === 'US' ? 'VDV' : 'US', site)
          ? 0
          : tList
              .filter(t => t.side === side && t.site === site && t.phase === 'stationary' && uMap.get(t.id)?.status === 'active' && uMap.get(t.id)?.kind !== 'air')
              .filter(t => getCombatProfile(uMap.get(t.id).type).canExtract)
              .reduce((n, t) => n + (men.get(t.id) || 0), 0);
    for (const o of ev.objectives) {
      if (o.status !== 'on_ground' || !o.site) continue;
      const net = pull('US', o.site) - pull('VDV', o.site);
      let bar = this.crateBar.get(o.id) || 0;
      // Nobody there: the half-loaded crate stays where the tug left it.
      if (net) bar = Math.max(-100, Math.min(100, bar + Math.max(-CRATE_MAX_PER_S, Math.min(CRATE_MAX_PER_S, net * CRATE_PER_MAN_S)) * this.stepSeconds));
      this.crateBar.set(o.id, bar);
    }
    // Try stalemate resolution if neither side has viable extractors left
    this.ledger.extractionEvent('US', 'ext:score', ev.score.revision, 'resolveStalemate', {
      confirmed: true,
      objectiveId: 'ext:score',
      revision: ev.score.revision,
      event: 'resolveStalemate'
    });
  }

  #pushReplayFrame() {
    const v = this.ledger.view();
    const tMap = new Map(this.ledger.transportView().map(x => [x.id, x]));
    const lMap = new Map(this.ledger.logisticsView().units.map(x => [x.id, x]));
    const eqMap = new Map(this.ledger.equipmentView().map(x => [x.id, x]));
    const expMap = new Map(this.ledger.experienceView().units.map(x => [x.id, x]));
    const units = v.units
      .filter(u => u.status === 'active')
      .map(u => {
        const tr = tMap.get(u.id);
        const ph = this.phys.get(u.id);
        const lg = lMap.get(u.id);
        const eq = eqMap.get(u.id);
        const ex = expMap.get(u.id);
        return {
          id: u.id,
          side: u.side,
          type: u.type,
          kind: u.kind,
          phase: tr.phase,
          site: tr.site,
          x: ph.x,
          y: ph.y,
          hullHp: ph.hullHp,
          maxHullHp: ph.maxHullHp,
          assigned: ex.assigned,
          billets: ex.billets,
          tier: ex.tier,
          stock: lg.stock,
          occupancy: lg.occupancy,
          condition: eq.condition
        };
      });

    this.replay.push({
      second: v.second,
      rp: { US: v.accounts.US.rp, VDV: v.accounts.VDV.rp },
      score: this.mode === 'conquer' ? this.ledger.conquerView().score : this.ledger.extractionView().score,
      sectors: this.mode === 'conquer' ? this.ledger.conquerView().sectors.map(s => ({ id: s.id, site: s.site, owner: s.owner, contested: s.contested, progress: Math.round(this.#captureBarOf(s)) })) : null,
      objectives: this.mode === 'extraction' ? this.ledger.extractionView().objectives.map(o => ({ id: o.id, status: o.status, site: o.site, carrier: o.carrier })) : null,
      smokeClouds: this.smokeClouds.map(c => ({ x: c.x, y: c.y, radiusM: c.radiusM })),
      spotted: { US: [...this.spotted.US], VDV: [...this.spotted.VDV] },
      fire: this.fireEvents,
      units
    });
  }

  // One simulation step with the AI decisions that precede it. A side without AI (null) is a human player whose orders
  // were submitted before the call. runMatch and the Godot bridge (tools/godot_bridge.js) share this path, so a match
  // played step by step has the same replay hash as one run to the end.
  tick(aiUS, aiVDV) {
    const now = this.ledger.view().second;
    const order = this.prng.chanceBps(5000) ? ['US', 'VDV'] : ['VDV', 'US'];
    for (const side of order) {
      const ai = side === 'US' ? aiUS : aiVDV;
      if (ai) {
        const cadence = ai.competence?.decisionCadenceS || 1;
        if (now % cadence !== 0) continue;
        const obs = this.observe(side);
        const cmds = ai.decide(obs);
        if (Array.isArray(cmds) && cmds.length) this.submitOrders(side, cmds);
      }
    }
    this.step();
  }

  runMatch(aiUS, aiVDV) {
    while (!this.isFinished()) this.tick(aiUS, aiVDV);
    return {
      ...this.result(),
      replay: this.recordReplay ? { map: this.map, mode: this.mode, scale: this.scale, seed: this.seed, frames: this.replay } : null
    };
  }
}

module.exports = { MatchEngine };
