'use strict';
// AW-16: Conquer mode domain contract inside the shared VersionedStore.
// Diverse sector terrains and explicit sector functions (vp, supply, service,
// recon, air_infra, reserves), identical VP scoring for both sides, zero faction multipliers.
const SIDES = ['US', 'VDV'];
const OWNERS = ['neutral', 'US', 'VDV'];
const TERRAINS = ['urban', 'open', 'forest', 'industrial', 'alpine_ridge', 'bridge'];
const FUNCTIONS = ['vp', 'supply', 'service', 'recon', 'air_infra', 'reserves'];
const sk = id => 'conq:sec:' + id;
const SCORE_KEY = 'conq:score';
const kk = id => 'kit:' + id;
const tk = id => 'transport:' + id;
const fail = reason => ({ ok: false, reason });
const good = s => typeof s === 'string' && /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}$/.test(s);
const int = (n, min = 0, max = Number.MAX_SAFE_INTEGER) =>
  Number.isSafeInteger(n) && n >= min && n <= max;

class ConquerDomain {
  constructor(m, logistics, transport) {
    const cfg = m.conquer;
    if (
      !logistics ||
      !transport ||
      cfg?.schema !== 1 ||
      !int(cfg.targetVp, 1, 1000000) ||
      !int(cfg.tickIntervalSeconds, 1, m.duration) ||
      !Array.isArray(cfg.sectors) ||
      !cfg.sectors.length
    ) {
      throw Error('Invalid conquer manifest');
    }
    this.log = logistics;
    this.t = transport;
    this.duration = m.duration;
    this.targetVp = cfg.targetVp;
    this.tickInterval = cfg.tickIntervalSeconds;
    this.sectors = new Map();
    const sites = new Set();
    for (const s of cfg.sectors) {
      if (
        !s ||
        !good(s.id) ||
        this.sectors.has(s.id) ||
        !good(s.site) ||
        sites.has(s.site) ||
        !TERRAINS.includes(s.terrain) ||
        !FUNCTIONS.includes(s.sectorFunction) ||
        !int(s.vpRate, 0, 1000)
      ) {
        throw Error('Invalid/duplicate conquer sector');
      }
      sites.add(s.site);
      this.sectors.set(s.id, {
        id: s.id,
        site: s.site,
        terrain: s.terrain,
        sectorFunction: s.sectorFunction,
        vpRate: s.vpRate
      });
    }
  }

  initial() {
    const out = {
      [SCORE_KEY]: { US: 0, VDV: 0, lastTickAt: 0, winner: null, endedAt: null, revision: 0 }
    };
    for (const id of this.sectors.keys()) {
      out[sk(id)] = { owner: 'neutral', contested: false, lastChangedAt: 0, revision: 0 };
    }
    return out;
  }

  count() {
    return this.sectors.size + 1;
  }

  valid(r) {
    const sc = r[SCORE_KEY];
    if (
      !sc ||
      Object.keys(sc).length !== 6 ||
      !int(sc.US) ||
      !int(sc.VDV) ||
      !int(sc.lastTickAt, 0, r.clock.second) ||
      !int(sc.revision) ||
      (sc.winner !== null && !['US', 'VDV', 'DRAW'].includes(sc.winner)) ||
      (sc.winner === null ? sc.endedAt !== null : !int(sc.endedAt, 0, r.clock.second))
    ) {
      return false;
    }
    for (const id of this.sectors.keys()) {
      const x = r[sk(id)];
      if (
        !x ||
        Object.keys(x).length !== 4 ||
        !OWNERS.includes(x.owner) ||
        typeof x.contested !== 'boolean' ||
        !int(x.lastChangedAt, 0, r.clock.second) ||
        !int(x.revision)
      ) {
        return false;
      }
    }
    return true;
  }

  transition(a, b, keys) {
    for (const k of keys) {
      if (!k.startsWith('conq:')) continue;
      const x = a[k];
      const y = b[k];
      if (!x || !y || y.revision !== x.revision + 1) return false;
      if (k === SCORE_KEY && (x.winner !== null || y.US < x.US || y.VDV < x.VDV || y.lastTickAt < x.lastTickAt)) {
        return false;
      }
    }
    return true;
  }

  plan(r, side, id, revision, type, args = {}) {
    if (!SIDES.includes(side)) return fail('UNKNOWN_OR_FOREIGN_CONQUER');
    const sc = r[SCORE_KEY];
    if (sc.winner !== null) return fail('CONQUER_ENDED');
    const now = r.clock.second;

    if (type === 'tick' || type === 'finalize') {
      if (id !== SCORE_KEY) return fail('UNKNOWN_OR_FOREIGN_CONQUER');
      if (!int(revision) || sc.revision !== revision) return fail('STALE_CONQUER');
      if (!args || args.confirmed !== true || args.sectorId !== SCORE_KEY || args.revision !== revision || args.event !== type) {
        return fail('UNCONFIRMED');
      }
      if (type === 'finalize') {
        if (now < this.duration) return fail('MATCH_NOT_ENDED');
        const winner = sc.US > sc.VDV ? 'US' : sc.VDV > sc.US ? 'VDV' : 'DRAW';
        return {
          ok: true,
          changes: { [SCORE_KEY]: { ...sc, winner, endedAt: now, revision: sc.revision + 1 } }
        };
      }
      if (now - sc.lastTickAt < this.tickInterval) return fail('TICK_TOO_EARLY');
      let addUS = 0;
      let addVDV = 0;
      for (const [sid, meta] of this.sectors) {
        const s = r[sk(sid)];
        if (s.contested || s.owner === 'neutral') continue;
        if (s.owner === 'US') addUS += meta.vpRate;
        else addVDV += meta.vpRate;
      }
      const nextUS = sc.US + addUS;
      const nextVDV = sc.VDV + addVDV;
      let winner = null;
      if (nextUS >= this.targetVp || nextVDV >= this.targetVp) {
        winner = nextUS > nextVDV ? 'US' : nextVDV > nextUS ? 'VDV' : 'DRAW';
      }
      return {
        ok: true,
        changes: {
          [SCORE_KEY]: {
            US: nextUS,
            VDV: nextVDV,
            lastTickAt: now,
            winner,
            endedAt: winner ? now : null,
            revision: sc.revision + 1
          }
        }
      };
    }

    const meta = this.sectors.get(id);
    if (!meta) return fail('UNKNOWN_OR_FOREIGN_CONQUER');
    const x = r[sk(id)];
    if (!int(revision) || x.revision !== revision) return fail('STALE_CONQUER');
    if (!args || args.confirmed !== true || args.sectorId !== id || args.revision !== revision || args.event !== type) {
      return fail('UNCONFIRMED');
    }

    if (type === 'contest' || type === 'clearContest') {
      const nextContested = type === 'contest';
      if (x.contested === nextContested) return { ok: true, changes: {} };
      return {
        ok: true,
        changes: {
          [sk(id)]: { ...x, contested: nextContested, lastChangedAt: now, revision: revision + 1 }
        }
      };
    }

    // A sector pulled past the middle by the enemy (I5b, tug of war): its owner loses it, it stands neutral.
    if (type === 'neutralize') {
      if (x.owner === 'neutral') return fail('ALREADY_NEUTRAL');
      if (x.owner === side) return fail('OWN_SECTOR');
      const unitId = args.unitId;
      const u = this.log.units.get(unitId);
      if (!u || u.side !== side) return fail('UNKNOWN_OR_FOREIGN_CAPTURER');
      if (r[kk(unitId)].status !== 'active') return fail('NOT_ACTIVE');
      const tr = r[tk(unitId)];
      if (tr.phase !== 'stationary' || tr.site !== meta.site) return fail('NOT_COLOCATED');
      const cap = this.log.action(r, unitId, 'capture');
      if (!cap.ok) return cap;
      return {
        ok: true,
        changes: {
          [sk(id)]: { ...x, owner: 'neutral', lastChangedAt: now, revision: revision + 1 }
        }
      };
    }

    if (type === 'capture') {
      if (x.contested) return fail('SECTOR_CONTESTED');
      if (x.owner === side) return fail('ALREADY_OWNED');
      const unitId = args.unitId;
      const u = this.log.units.get(unitId);
      if (!u || u.side !== side) return fail('UNKNOWN_OR_FOREIGN_CAPTURER');
      if (r[kk(unitId)].status !== 'active') return fail('NOT_ACTIVE');
      const tr = r[tk(unitId)];
      if (tr.phase !== 'stationary' || tr.site !== meta.site) return fail('NOT_COLOCATED');
      const cap = this.log.action(r, unitId, 'capture');
      if (!cap.ok) return cap;
      return {
        ok: true,
        changes: {
          [sk(id)]: { owner: side, contested: false, lastChangedAt: now, revision: revision + 1 }
        }
      };
    }

    return fail('UNKNOWN_CONQUER_EVENT');
  }

  view(r) {
    const sectors = [...this.sectors.values()].map(meta => ({ ...meta, ...r[sk(meta.id)] }));
    const activeFunctions = Object.fromEntries(
      SIDES.map(side => [
        side,
        [...new Set(sectors.filter(s => s.owner === side && !s.contested).map(s => s.sectorFunction))].sort()
      ])
    );
    return {
      targetVp: this.targetVp,
      tickIntervalSeconds: this.tickInterval,
      score: r[SCORE_KEY],
      activeFunctions,
      sectors
    };
  }
}

module.exports = { ConquerDomain, CONQUER_TERRAINS: TERRAINS, CONQUER_FUNCTIONS: FUNCTIONS };
