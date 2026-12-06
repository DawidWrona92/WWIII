'use strict';
// AW-15: Extraction mode domain contract inside the shared VersionedStore.
// Mandatory eligible ground vehicle with free shared hold space (2 space/objective);
// no helicopter scoring, no artificial minimum win time, uniform stalemate rules.
const SIDES = ['US', 'VDV'];
const STATUSES = ['on_ground', 'carried', 'extracted'];
const ok = id => 'ext:obj:' + id;
const SCORE_KEY = 'ext:score';
const kk = id => 'kit:' + id;
const tk = id => 'transport:' + id;
const lk = id => 'log:unit:' + id;
const fail = reason => ({ ok: false, reason });
const good = s => typeof s === 'string' && /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}$/.test(s);
const int = (n, min = 0, max = Number.MAX_SAFE_INTEGER) =>
  Number.isSafeInteger(n) && n >= min && n <= max;

class ExtractionDomain {
  constructor(m, logistics, transport) {
    const cfg = m.extraction;
    if (
      !logistics ||
      !transport ||
      cfg?.schema !== 1 ||
      !Array.isArray(cfg.objectives) ||
      !cfg.objectives.length ||
      !int(cfg.targetScore, 1, cfg.objectives.length) ||
      !cfg.dropZones ||
      !SIDES.every(s => good(cfg.dropZones[s]))
    ) {
      throw Error('Invalid extraction manifest');
    }
    this.log = logistics;
    this.t = transport;
    this.targetScore = cfg.targetScore;
    this.dropZones = { ...cfg.dropZones };
    this.objectives = new Map();
    for (const o of cfg.objectives) {
      if (!o || !good(o.id) || this.objectives.has(o.id) || !good(o.site)) {
        throw Error('Invalid/duplicate extraction objective');
      }
      this.objectives.set(o.id, { id: o.id, initialSite: o.site });
    }
  }

  initial() {
    const out = {
      [SCORE_KEY]: { US: 0, VDV: 0, winner: null, endedAt: null, stalemate: false, revision: 0 }
    };
    for (const o of this.objectives.values()) {
      out[ok(o.id)] = {
        status: 'on_ground',
        site: o.initialSite,
        carrier: null,
        scoredBy: null,
        scoredAt: null,
        revision: 0
      };
    }
    return out;
  }

  count() {
    return this.objectives.size + 1;
  }

  carriedBy(r, unitId) {
    const out = [];
    for (const id of this.objectives.keys()) {
      if (r[ok(id)]?.carrier === unitId) out.push(id);
    }
    return out;
  }

  number(r, unitId) {
    let n = 0;
    for (const id of this.objectives.keys()) {
      if (r[ok(id)]?.carrier === unitId) n++;
    }
    return n;
  }

  counts(r) {
    const map = new Map();
    for (const id of this.objectives.keys()) {
      const c = r[ok(id)]?.carrier;
      if (c !== null && c !== undefined) map.set(c, (map.get(c) || 0) + 1);
    }
    return map;
  }

  isExtractorCard(unitId) {
    const u = this.log.units.get(unitId);
    const c = this.log.cards.get(unitId);
    return !!u && !!c && u.kind === 'vehicle' && c.capacity.objectives > 0 && c.actions.some(a => a.id === 'extract');
  }

  hasViableExtractor(r, side) {
    for (const [id, u] of this.log.units) {
      if (u.side !== side || !this.isExtractorCard(id)) continue;
      if (!['lost', 'withdrawn'].includes(r[kk(id)].status)) return true;
    }
    return false;
  }

  occupancy(r, unitId, changes) {
    const next = { ...r, ...changes };
    const x = next[lk(unitId)];
    changes[lk(unitId)] = {
      ...x,
      occupancy: { ...x.occupancy, objectives: this.number(next, unitId) },
      job: null,
      revision: r[lk(unitId)].revision + 1
    };
    return this.log.loadOk(unitId, changes[lk(unitId)]);
  }

  valid(r) {
    const sc = r[SCORE_KEY];
    if (
      !sc ||
      Object.keys(sc).length !== 6 ||
      !int(sc.US) ||
      !int(sc.VDV) ||
      !int(sc.revision) ||
      typeof sc.stalemate !== 'boolean' ||
      (sc.winner !== null && !['US', 'VDV', 'DRAW'].includes(sc.winner)) ||
      (sc.winner === null ? sc.endedAt !== null : !int(sc.endedAt, 0, r.clock.second))
    ) {
      return false;
    }
    let us = 0;
    let vdv = 0;
    for (const id of this.objectives.keys()) {
      const x = r[ok(id)];
      if (!x || Object.keys(x).length !== 6 || !STATUSES.includes(x.status) || !int(x.revision)) {
        return false;
      }
      if (x.status === 'on_ground') {
        if (!good(x.site) || x.carrier !== null || x.scoredBy !== null || x.scoredAt !== null) return false;
      } else if (x.status === 'carried') {
        const u = this.log.units.get(x.carrier);
        if (
          x.site !== null ||
          !u ||
          !this.isExtractorCard(u.id) ||
          r[kk(u.id)].status !== 'active' ||
          !['stationary', 'moving'].includes(r[tk(u.id)].phase) ||
          x.scoredBy !== null ||
          x.scoredAt !== null
        ) {
          return false;
        }
      } else {
        if (
          x.site !== null ||
          x.carrier !== null ||
          !SIDES.includes(x.scoredBy) ||
          !int(x.scoredAt, 0, r.clock.second)
        ) {
          return false;
        }
        if (x.scoredBy === 'US') us++;
        else vdv++;
      }
    }
    return sc.US === us && sc.VDV === vdv;
  }

  transition(a, b, keys) {
    for (const k of keys) {
      if (!k.startsWith('ext:')) continue;
      const x = a[k];
      const y = b[k];
      if (!x || !y || y.revision !== x.revision + 1) return false;
      if (k === SCORE_KEY && x.winner !== null) return false;
      if (k.startsWith('ext:obj:') && x.status === 'extracted') return false;
    }
    return true;
  }

  terminal(r, unitId, type, delivery, changes) {
    const carried = this.carriedBy(r, unitId);
    if (!carried.length) return { ok: true };
    if (type === 'withdraw') return fail('OBJECTIVES_ABOARD');
    if (type !== 'loss') return { ok: true };
    const tr = r[tk(unitId)];
    const dropSite = tr.phase === 'stationary' ? tr.site : delivery?.objectiveSite;
    if (!good(dropSite)) return fail('OBJECTIVE_DROP_SITE_REQUIRED');
    for (const objId of carried) {
      const x = r[ok(objId)];
      changes[ok(objId)] = {
        status: 'on_ground',
        site: dropSite,
        carrier: null,
        scoredBy: null,
        scoredAt: null,
        revision: x.revision + 1
      };
    }
    return { ok: true };
  }

  plan(r, side, id, revision, type, args = {}) {
    if (!SIDES.includes(side)) return fail('UNKNOWN_OR_FOREIGN_EXTRACTION');
    const sc = r[SCORE_KEY];
    if (sc.winner !== null) return fail('EXTRACTION_ENDED');

    if (type === 'resolveStalemate') {
      if (id !== SCORE_KEY) return fail('UNKNOWN_OR_FOREIGN_EXTRACTION');
      if (!int(revision) || sc.revision !== revision) return fail('STALE_EXTRACTION');
      if (!args || args.confirmed !== true || args.objectiveId !== SCORE_KEY || args.revision !== revision || args.event !== type) {
        return fail('UNCONFIRMED');
      }
      const remaining = [...this.objectives.keys()].filter(oid => r[ok(oid)].status !== 'extracted').length;
      const canScore = remaining > 0 && (this.hasViableExtractor(r, 'US') || this.hasViableExtractor(r, 'VDV'));
      if (canScore) return fail('EXTRACTION_STILL_POSSIBLE');
      const winner = sc.US > sc.VDV ? 'US' : sc.VDV > sc.US ? 'VDV' : 'DRAW';
      return {
        ok: true,
        changes: {
          [SCORE_KEY]: { ...sc, winner, endedAt: r.clock.second, stalemate: true, revision: sc.revision + 1 }
        }
      };
    }

    if (!this.objectives.has(id)) return fail('UNKNOWN_OR_FOREIGN_EXTRACTION');
    const x = r[ok(id)];
    if (!int(revision) || x.revision !== revision) return fail('STALE_EXTRACTION');
    if (!args || args.confirmed !== true || args.objectiveId !== id || args.revision !== revision || args.event !== type) {
      return fail('UNCONFIRMED');
    }

    const carrierId = args.carrier;
    const u = this.log.units.get(carrierId);
    if (!u || u.side !== side) return fail('UNKNOWN_OR_FOREIGN_CARRIER');
    if (!this.isExtractorCard(carrierId)) return fail('INELIGIBLE_CARRIER');
    if (r[kk(carrierId)].status !== 'active') return fail('NOT_ACTIVE');
    const tr = r[tk(carrierId)];
    const uLog = r[lk(carrierId)];
    if (tr.phase !== 'stationary' || uLog.job || uLog.revision !== args.carrierRevision) {
      return fail('CARRIER_UNAVAILABLE');
    }

    const changes = {};
    if (type === 'pickup') {
      if (x.status !== 'on_ground') return fail('OBJECTIVE_UNAVAILABLE');
      if (tr.site !== x.site) return fail('NOT_COLOCATED');
      const ready = this.log.action(r, carrierId, 'extract');
      if (!ready.ok) return ready;
      changes[ok(id)] = {
        status: 'carried',
        site: null,
        carrier: carrierId,
        scoredBy: null,
        scoredAt: null,
        revision: revision + 1
      };
      if (!this.occupancy(r, carrierId, changes)) return fail('CAPACITY');
      return { ok: true, changes };
    }

    if (type === 'drop') {
      if (x.status !== 'carried' || x.carrier !== carrierId) return fail('NOT_CARRYING');
      changes[ok(id)] = {
        status: 'on_ground',
        site: tr.site,
        carrier: null,
        scoredBy: null,
        scoredAt: null,
        revision: revision + 1
      };
      this.occupancy(r, carrierId, changes);
      return { ok: true, changes };
    }

    if (type === 'deliver') {
      if (x.status !== 'carried' || x.carrier !== carrierId) return fail('NOT_CARRYING');
      if (tr.site !== this.dropZones[side]) return fail('NOT_AT_DROPZONE');
      const ready = this.log.action(r, carrierId, 'extract');
      if (!ready.ok) return ready;
      const now = r.clock.second;
      changes[ok(id)] = {
        status: 'extracted',
        site: null,
        carrier: null,
        scoredBy: side,
        scoredAt: now,
        revision: revision + 1
      };
      this.occupancy(r, carrierId, changes);
      const nextScore = sc[side] + 1;
      const won = nextScore >= this.targetScore;
      changes[SCORE_KEY] = {
        ...sc,
        [side]: nextScore,
        winner: won ? side : null,
        endedAt: won ? now : null,
        revision: sc.revision + 1
      };
      return { ok: true, changes };
    }

    return fail('UNKNOWN_EXTRACTION_EVENT');
  }

  view(r) {
    return {
      targetScore: this.targetScore,
      dropZones: this.dropZones,
      score: r[SCORE_KEY],
      objectives: [...this.objectives.keys()].map(id => ({ id, ...r[ok(id)] }))
    };
  }
}

module.exports = { ExtractionDomain };
