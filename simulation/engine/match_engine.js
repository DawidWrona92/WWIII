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

const SIDES = ['US', 'VDV'];
const SMOKE_DURATION_S = 40;
const RETURN_FIRE_MEMORY_S = 20; // a unit on return fire answers for this long after being shot at
const SMOKE_RADIUS_M = 200;
// I5: the shot. Cover of a place by what stands there (visibility grid kind: open, foliage, forest, building, building
// edge), raised by the measured cover of the site (walls, ditches, rubble) where the unit stands at a site.
const GRID_COVER = Object.freeze([10, 30, 50, 70, 60]);
const POSTURE_COVER = Object.freeze({ stand: 0, crouch: 10, prone: 20, moving: 0 });
const MAX_COVER = 90;
const MOVING_REACH_PCT = Object.freeze({ infantry: 40, vehicle: 100 });    // soldiers on the move shoot only close
const SUPPRESSION_DECAY_PER_S = 1;   // pressure fades when nobody shoots at the unit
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
  constructor({ map, mode = 'conquer', scale = 'company', seed = 1985, swapPositions = false, stepSeconds = 5, recordReplay = true }) {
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
    this.spotted = { US: new Set(), VDV: new Set() };
    this.pendingDeliveries = new Map(); // unitId -> { target, epoch, revision }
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
  }

  #insideSite(site, p) {
    const reach = site.radiusM * 0.8;
    const dx = p.x - site.x;
    const dy = p.y - site.y;
    const d = Math.hypot(dx, dy);
    const k = d > reach ? reach / d : 1;
    return { x: Math.round(site.x + dx * k), y: Math.round(site.y + dy * k) };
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
      if (!full) return base;
      const lg = lMap.get(u.id);
      const eq = eqMap.get(u.id);
      const ex = expMap.get(u.id);
      return {
        ...base,
        revision: u.revision,
        stock: lg.stock,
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
      conquer: this.ledger.conquerView(),
      extraction: this.ledger.extractionView(),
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

    if (o.type === 'move') {
      const u = v.units.find(x => x.id === o.unitId && x.side === side && x.status === 'active');
      if (!u) return this.#recordOrder(side, { ok: false, reason: 'NOT_ACTIVE' });
      const tr = this.#tUnit(u.id);
      const destSite = this.sitesById.get(o.targetSite);
      // A player's chosen standing place at the target site (behind cover); the AI never sends one.
      const spot = o.spot && Number.isFinite(o.spot.x) && Number.isFinite(o.spot.y) ? { x: o.spot.x, y: o.spot.y } : null;
      if (tr.phase === 'stationary' && destSite && tr.site === destSite.id && spot && u.kind !== 'air') {
        // Same site: walk over to the new place (a squad moving behind another house).
        const ph = this.phys.get(u.id);
        ph.walkTo = this.vis ? this.#insideSite(destSite, spot) : null;
        return this.#recordOrder(side, ph.walkTo ? { ok: true, walking: true } : { ok: false, reason: 'INVALID_SITE' });
      }
      if (destSite) this.phys.get(u.id).spot = spot;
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

    if (o.type === 'retreat') {
      // Retreat: back to the home site by the fastest way, at once, also from the middle of a road.
      // A unit on the move does not fire (only stationary units do), so a retreating unit breaks contact.
      const u = v.units.find(x => x.id === o.unitId && x.side === side && x.status === 'active');
      if (!u) return this.#recordOrder(side, { ok: false, reason: 'NOT_ACTIVE' });
      const home = this.map.spawns[side].homeSite;
      if (this.#tUnit(u.id).site === home && this.#tUnit(u.id).phase === 'stationary') {
        return this.#recordOrder(side, { ok: false, reason: 'ALREADY_HOME' });
      }
      return this.#executeOrder(side, { type: 'move', unitId: u.id, targetSite: home, route: 'fastest', redirect: true });
    }

    if (o.type === 'board' || o.type === 'leave') {
      const cTr = this.#tUnit(o.carrierId);
      const pTr = this.#tUnit(o.passengerId);
      if (!cTr || !pTr) return this.#recordOrder(side, { ok: false, reason: 'UNKNOWN_TRANSPORT_UNIT' });
      const res = this.ledger.transportEvent(side, o.carrierId, cTr.revision, o.type, {
        confirmed: true,
        unitId: o.carrierId,
        revision: cTr.revision,
        event: o.type,
        passenger: o.passengerId,
        passengerRevision: pTr.revision
      });
      if (res.ok && o.type === 'leave') {
        const site = this.sitesById.get(cTr.site);
        const pPh = this.phys.get(o.passengerId);
        if (site && pPh) {
          pPh.x = this.phys.get(o.carrierId).x;
          pPh.y = this.phys.get(o.carrierId).y;
          pPh.elevationM = this.phys.get(o.carrierId).elevationM;
          pPh.path = [];
          pPh.pathIdx = 0;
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
      const res = this.ledger.conquerEvent(side, sec.id, sec.revision, 'capture', {
        confirmed: true,
        sectorId: sec.id,
        revision: sec.revision,
        event: 'capture',
        unitId: o.unitId
      });
      return this.#recordOrder(side, res);
    }

    if (o.type === 'extract_pickup' || o.type === 'extract_deliver') {
      if (this.mode !== 'extraction') return this.#recordOrder(side, { ok: false, reason: 'EXTRACTION_DISABLED' });
      const obj = this.ledger.extractionView().objectives.find(x => x.id === o.objectiveId);
      const lg = this.#lUnit(o.carrierId);
      if (!obj || !lg) return this.#recordOrder(side, { ok: false, reason: 'UNKNOWN_OBJECTIVE_OR_CARRIER' });
      const ev = o.type === 'extract_pickup' ? 'pickup' : 'deliver';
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

    // 2. Advance movement & flights
    this.#stepMovement(dt);

    // 3. Complete logistics transfers & off-map support missions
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

      if (ph.walkTo && tr.phase !== 'stationary') ph.walkTo = null;
      if (ph.walkTo) {
        // Walking to another place inside the same site (a player's spot order).
        const step = terrainSpeedMps(prof.speedMps, 'offroad', u.kind) * dt;
        const d = distanceM(ph, ph.walkTo);
        if (d <= step) {
          ph.x = ph.walkTo.x;
          ph.y = ph.walkTo.y;
          ph.walkTo = null;
        } else {
          ph.x = Math.round(ph.x + ((ph.walkTo.x - ph.x) * step) / d);
          ph.y = Math.round(ph.y + ((ph.walkTo.y - ph.y) * step) / d);
        }
        if (this.vis) ph.elevationM = Math.round(this.vis.groundM(ph.x, ph.y));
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
        const unit = this.ledger.transportView().find(t => t.side === m.side && t.phase === 'stationary' && t.site === m.target);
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
  // a pinned unit lies. The player's stance order (prone, crouch) holds whenever the unit is not moving.
  #postureOf(u, tr, ph, prof, now) {
    if (u.kind === 'air' || u.kind === 'vehicle' || u.kind === 'towed') return tr.phase === 'moving' ? 'moving' : 'stand';
    if (this.#onTheMove(tr, ph, now) || ph.walkTo) return 'moving';
    if (ph.stance === 'prone' || ph.stance === 'crouch') return ph.stance;
    const kind = this.vis ? this.vis.kindAt(ph.x, ph.y) : 0;
    const open = kind === 0 || kind === 1;
    if ((ph.suppression || 0) >= SUPPRESSION_PIN) return 'prone';
    if (prof.weapons.some(w => w.setupS) && ph.stillSince != null) return open || kind === 2 ? 'prone' : 'crouch';
    const engaged = (ph.firedAt !== undefined && now - ph.firedAt <= ENGAGED_S) || (ph.underFireAt !== undefined && now - ph.underFireAt <= ENGAGED_S);
    if (!engaged) return 'stand';
    return open ? 'prone' : 'crouch';
  }

  // I5: how well the target is covered where it is (0..90): the ground it stands on, the site's cover where it holds
  // a site, its posture; vehicles are big (half of it standing, little on the move); aircraft 10.
  #coverOf(target, tTr, tPh) {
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
    }
    return Math.min(MAX_COVER, Math.round(cover));
  }

  // I5: a hunting squad that met the enemy steps to the best cover within reach (a house, a wood, a hedge).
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
            if (dist < w.minRangeM || dist > w.rangeM) continue;
            if (onMove && !stopToFire && (!w.onMove || dist > (w.rangeM * MOVING_REACH_PCT[s.kind === 'vehicle' ? 'vehicle' : 'infantry']) / 100)) continue;
            if (w.setupS && !stopToFire && (sPh.stillSince == null || now - sPh.stillSince < w.setupS)) continue;
            const dmgKey =
              fProf.armorClass === 'infantry'
                ? 'antiInfantry'
                : fProf.armorClass === 'light'
                  ? 'antiLight'
                  : fProf.armorClass === 'armored'
                    ? 'antiArmor'
                    : 'antiAir';
            const power = w[dmgKey];
            if (power <= 0) continue;
            if (!w.indirect && !this.#sees(sPh, fPh, { observerAir: sTr.phase === 'flying', targetAir: fTr.phase === 'flying', observerKind: s.kind })) {
              continue;
            }
            const score = power * 100 - dist;
            if (!best || score > best.score) best = { target: f, targetPh: fPh, targetTr: fTr, targetProf: fProf, weapon: w, power, dist, score };
          }
        }

        // Movement orders meet the enemy (I5): a hunting unit stops for good (a squad goes to cover close by) when it
        // finds a target or comes under fire; on "stop to fire" the unit halts while it has something to shoot at.
        if (onMove && sPh.moveMode === 'hunt' && (best || (sPh.underFireAt !== undefined && now - sPh.underFireAt <= this.stepSeconds * 2))) {
          sPh.huntHalted = true;
          if (s.kind === 'infantry' || s.kind === 'team') this.#seekCover(sPh);
          onMove = false;
        }
        if (!best) continue;
        if (fireMode === 'hold') continue;
        if (fireMode === 'return' && !this.spotted[enemy].has(s.id) && !(sPh.underFireAt !== undefined && now - sPh.underFireAt <= RETURN_FIRE_MEMORY_S)) continue;
        // Pinned soldiers keep their heads down.
        if ((s.kind === 'infantry' || s.kind === 'team') && (sPh.suppression || 0) >= SUPPRESSION_PIN) continue;
        // Stop to fire: only a unit that is going to shoot stops (one holding its fire walks on).
        if (stopToFire) {
          sPh.firePauseUntil = now + best.weapon.cooldownS + this.stepSeconds;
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
          const lg = this.#lUnit(s.id);
          fireOk = this.ledger.logisticsEvent(side, s.id, lg.revision, 'consume', {
            confirmed: true,
            unitId: s.id,
            revision: lg.revision,
            action: best.weapon.action
          }).ok;
        }
        if (!fireOk) continue;

        sPh.cooldownUntil = now + best.weapon.cooldownS;
        sPh.firedAt = now;
        best.targetPh.underFireAt = now;
        this.telemetry.shotsFired[side]++;
        this.#unitStat(s.type).shots++;
        this.fireEvents.push({ from: s.id, to: best.target.id, fx: sPh.x, fy: sPh.y, tx: best.targetPh.x, ty: best.targetPh.y, side });

        // Hit probability (I5, engine/fire_model.js): power, headcount, the target's cover where it is, height, crew
        // tier, posture, range, on the move, own suppression.
        const w = best.weapon;
        const expEntry = expMap.get(s.id);
        const hitBps = hitChanceBps({
          power: best.power,
          infantryShooter: sProf.armorClass === 'infantry',
          men: expEntry?.assigned || 1,
          cover: this.#coverOf(best.target, best.targetTr, best.targetPh),
          heightM: sPh.elevationM - best.targetPh.elevationM,
          tier: expEntry?.tier || 'green',
          posture: sPh.posture,
          weapon: w,
          distM: best.dist,
          onMove: onMove ? (s.kind === 'vehicle' || s.kind === 'towed' ? 'vehicle' : 'infantry') : null,
          suppression: sPh.suppression || 0
        });
        const hit = this.prng.chanceBps(hitBps);
        // Every shot presses the target down, a hit more; vehicles' crews feel it half as much.
        const tInf = best.targetProf.armorClass === 'infantry';
        best.targetPh.suppression = Math.min(100, (best.targetPh.suppression || 0) + Math.round(w.suppress * (hit ? 1.5 : 1) * (tInf ? 1 : 0.5)));
        if (!hit) continue;
        this.telemetry.hits[side]++;
        this.#unitStat(s.type).hits++;

        // Apply real domain damage
        this.#applyHit(side, s.id, best.target, best.targetProf, best.power, w.casualties || 1);
      }
    }
  }

  #applyHit(attackerSide, attackerId, target, targetProf, power, casualties = 1) {
    const enemy = target.side;
    if (targetProf.armorClass === 'infantry') {
      // A blast (grenade, shell, rocket) can take out more than one man: each one past the first at 50%.
      let count = 1;
      for (let i = 1; i < casualties; i++) if (this.prng.chanceBps(5000)) count++;
      for (let i = 0; i < count; i++) this.#hitSoldier(attackerSide, attackerId, target);
      return;
    }
    this.#hitHull(attackerSide, attackerId, target, targetProf, power);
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
    }
  }

  #hitHull(attackerSide, attackerId, target, targetProf, power) {
    const enemy = target.side;
    // Vehicle / Air hull HP + equipment faults + terminal loss
    const ph = this.phys.get(target.id);
    ph.hullHp = Math.max(0, ph.hullHp - power);
    if (ph.hullHp > 0) {
      this.hitEvents.push({ from: attackerId, to: target.id, kind: 'hull', hullHp: ph.hullHp, maxHullHp: ph.maxHullHp });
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

  #stepConquer(now) {
    const cv = this.ledger.conquerView();
    if (!cv || cv.score.winner !== null) return;
    const tList = this.ledger.transportView();
    const uMap = new Map(this.ledger.view().units.map(u => [u.id, u]));

    for (const s of cv.sectors) {
      const presentUS = tList.some(t => t.side === 'US' && t.phase === 'stationary' && t.site === s.site && uMap.get(t.id)?.status === 'active');
      const presentVDV = tList.some(t => t.side === 'VDV' && t.phase === 'stationary' && t.site === s.site && uMap.get(t.id)?.status === 'active');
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
      sectors: this.mode === 'conquer' ? this.ledger.conquerView().sectors.map(s => ({ id: s.id, site: s.site, owner: s.owner, contested: s.contested })) : null,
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
