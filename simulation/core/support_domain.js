'use strict';
// AW-14: Finite off-map support contracts inside the shared VersionedStore.
// Air supply drops draw strictly from SIDE:HOME stock (zero resource creation).
// Held profiles (A-10A, Su-25, heavy artillery) remain explicitly non-callable.
const SIDES = ['US', 'VDV'];
const K = ['A', 'X', 'F', 'B', 'M'];
const STATUSES = ['available', 'inbound', 'completed', 'lost'];
const zero = () => ({ A: 0, X: 0, F: 0, B: 0, M: 0 });
const total = x => x.A + x.X + x.F + x.B + x.M;
const int = (n, min = 0, max = Number.MAX_SAFE_INTEGER) =>
  Number.isSafeInteger(n) && n >= min && n <= max;
const vec = x =>
  !!x && Object.keys(x).length === 5 && int(x.A) && int(x.X) && int(x.F) && int(x.B) && int(x.M);
const fits = (a, b) => a.A <= b.A && a.X <= b.X && a.F <= b.F && a.B <= b.B && a.M <= b.M;
const add = (a, b, sign = 1) => ({
  A: a.A + sign * b.A,
  X: a.X + sign * b.X,
  F: a.F + sign * b.F,
  B: a.B + sign * b.B,
  M: a.M + sign * b.M
});
const good = s => typeof s === 'string' && /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}$/.test(s);
const fail = reason => ({ ok: false, reason });
const sk = id => 'support:' + id;
const kk = id => 'kit:' + id;
const tk = id => 'transport:' + id;
const lk = id => 'log:unit:' + id;
const dk = id => 'log:depot:' + id;

class SupportDomain {
  constructor(m, logistics, transport) {
    const cfg = m.support;
    if (
      !logistics ||
      !transport ||
      cfg?.schema !== 1 ||
      !int(cfg.dropCapacity, 1, 1000) ||
      !cfg.delaySeconds ||
      !int(cfg.delaySeconds.airSupply, 1, m.duration) ||
      !int(cfg.delaySeconds.externalIndirect, 1, m.duration) ||
      !cfg.profiles ||
      typeof cfg.profiles !== 'object' ||
      !cfg.budgets ||
      typeof cfg.budgets !== 'object'
    ) {
      throw Error('Invalid support manifest');
    }
    this.log = logistics;
    this.t = transport;
    this.dropCapacity = cfg.dropCapacity;
    this.delays = cfg.delaySeconds;
    this.profiles = new Map();
    this.heldProfiles = new Set();
    this.missions = new Map();

    for (const [id, p] of Object.entries(cfg.profiles)) {
      if (
        !good(id) ||
        !p ||
        !SIDES.includes(p.side) ||
        !['air', 'airSupply', 'externalIndirect'].includes(p.category) ||
        !['aw14', 'hold'].includes(p.gate)
      ) {
        throw Error('Invalid support profile ' + id);
      }
      this.profiles.set(id, p);
      if (p.gate === 'hold') this.heldProfiles.add(id);
    }

    for (const side of SIDES) {
      const b = cfg.budgets[side];
      if (!b || !int(b.air, 0, 100) || !int(b.airSupply, 0, 100) || !int(b.externalIndirect, 0, 100)) {
        throw Error('Invalid support budget ' + side);
      }
      const dropProfile = [...this.profiles.entries()].find(
        ([, p]) => p.side === side && p.category === 'airSupply' && p.gate === 'aw14'
      )?.[0];
      const indirectProfile = [...this.profiles.entries()].find(
        ([, p]) => p.side === side && p.category === 'externalIndirect' && p.gate === 'aw14'
      )?.[0];
      if (b.airSupply > 0 && !dropProfile) throw Error('Missing airSupply profile ' + side);
      if (b.externalIndirect > 0 && !indirectProfile) throw Error('Missing indirect profile ' + side);
      for (let i = 1; i <= b.airSupply; i++) {
        const id = side + ':' + dropProfile + ':' + String(i).padStart(2, '0');
        this.missions.set(id, { id, side, profile: dropProfile, category: 'airSupply' });
      }
      for (let i = 1; i <= b.externalIndirect; i++) {
        const id = side + ':' + indirectProfile + ':' + String(i).padStart(2, '0');
        this.missions.set(id, { id, side, profile: indirectProfile, category: 'externalIndirect' });
      }
    }
    this.budgets = cfg.budgets;
  }

  initial() {
    const out = {};
    for (const id of this.missions.keys()) {
      out[sk(id)] = {
        status: 'available',
        target: null,
        caller: null,
        payload: zero(),
        orderedAt: null,
        endedAt: null,
        revision: 0
      };
    }
    return out;
  }

  count() {
    return this.missions.size;
  }

  inTransitStock(r, side) {
    const sum = zero();
    for (const [id, meta] of this.missions) {
      if (meta.side !== side || meta.category !== 'airSupply') continue;
      const x = r[sk(id)];
      if (x && x.status === 'inbound') {
        sum.A += x.payload.A;
        sum.X += x.payload.X;
        sum.F += x.payload.F;
        sum.B += x.payload.B;
        sum.M += x.payload.M;
      }
    }
    return sum;
  }

  callerReady(r, side, unitId) {
    const u = this.log.units.get(unitId);
    if (!u || u.side !== side) return false;
    if (r[kk(unitId)]?.status !== 'active') return false;
    if (r[tk(unitId)]?.phase !== 'stationary') return false;
    return this.log.action(r, unitId, 'command').ok || this.log.action(r, unitId, 'observe').ok;
  }

  valid(r) {
    for (const [id, meta] of this.missions) {
      const x = r[sk(id)];
      if (!x || Object.keys(x).length !== 7 || !STATUSES.includes(x.status) || !int(x.revision) || !vec(x.payload)) {
        return false;
      }
      if (x.orderedAt !== null && !int(x.orderedAt, 0, r.clock.second)) return false;
      if (x.endedAt !== null && !int(x.endedAt, 0, r.clock.second)) return false;
      if (x.status === 'available') {
        if (x.target !== null || x.caller !== null || x.orderedAt !== null || x.endedAt !== null || total(x.payload) !== 0) {
          return false;
        }
      } else if (x.status === 'inbound') {
        if (!good(x.target) || !this.log.units.has(x.caller) || x.orderedAt === null || x.endedAt !== null) {
          return false;
        }
        if (meta.category === 'airSupply') {
          const t = total(x.payload);
          if (t < 1 || t > this.dropCapacity) return false;
        } else if (total(x.payload) !== 0) {
          return false;
        }
      } else {
        if (!good(x.target) || !this.log.units.has(x.caller) || x.orderedAt === null || x.endedAt === null || x.endedAt < x.orderedAt || total(x.payload) !== 0) {
          return false;
        }
      }
    }
    return true;
  }

  transition(a, b, keys) {
    const allowed = {
      available: ['inbound'],
      inbound: ['completed', 'lost'],
      completed: [],
      lost: []
    };
    for (const k of keys) {
      if (!k.startsWith('support:')) continue;
      const x = a[k];
      const y = b[k];
      if (!x || !y || !allowed[x.status].includes(y.status) || y.revision !== x.revision + 1) {
        return false;
      }
    }
    return true;
  }

  plan(r, side, id, revision, type, args = {}) {
    if (!SIDES.includes(side)) return fail('UNKNOWN_OR_FOREIGN_SUPPORT');
    if (args && typeof args.profile === 'string' && this.heldProfiles.has(args.profile)) {
      return fail('SUPPORT_HELD');
    }
    const meta = this.missions.get(id);
    if (!meta || meta.side !== side) return fail('UNKNOWN_OR_FOREIGN_SUPPORT');
    const x = r[sk(id)];
    if (!int(revision) || x.revision !== revision) return fail('STALE_SUPPORT');
    if (
      !args ||
      args.confirmed !== true ||
      args.missionId !== id ||
      args.revision !== revision ||
      args.event !== type
    ) {
      return fail('UNCONFIRMED');
    }
    const now = r.clock.second;
    const changes = {};

    if (type === 'request') {
      if (x.status !== 'available') return fail('MISSION_UNAVAILABLE');
      if (args.profile !== undefined && args.profile !== meta.profile) return fail('PROFILE_MISMATCH');
      if (!good(args.target)) return fail('INVALID_TARGET');
      if (!this.callerReady(r, side, args.caller)) return fail('CALLER_UNAVAILABLE');

      let payload = zero();
      if (meta.category === 'airSupply') {
        if (!vec(args.payload) || total(args.payload) < 1 || total(args.payload) > this.dropCapacity) {
          return fail('INVALID_PAYLOAD');
        }
        const homeId = side + ':HOME';
        const homeKey = dk(homeId);
        const home = r[homeKey];
        if (!home || args.depotRevision !== home.revision) return fail('STALE_ENDPOINT');
        if (!fits(args.payload, home.stock)) return fail('INSUFFICIENT_STOCK');
        payload = { ...args.payload };
        changes[homeKey] = { ...home, stock: add(home.stock, payload, -1), revision: home.revision + 1 };
      } else if (args.payload !== undefined && (!vec(args.payload) || total(args.payload) !== 0)) {
        return fail('INVALID_PAYLOAD');
      }

      changes[sk(id)] = {
        status: 'inbound',
        target: args.target,
        caller: args.caller,
        payload,
        orderedAt: now,
        endedAt: null,
        revision: revision + 1
      };
      return { ok: true, changes };
    }

    if (type === 'complete') {
      if (x.status !== 'inbound') return fail('NOT_INBOUND');
      const delay = this.delays[meta.category];
      if (now - x.orderedAt < delay) return fail('SUPPORT_INBOUND');

      if (meta.category === 'airSupply') {
        const recipient = args.recipient;
        const depot = this.log.depots.get(recipient);
        const unit = this.log.units.get(recipient);
        if (depot && depot.side === side) {
          const dKey = dk(recipient);
          const d = r[dKey];
          if (d.phase !== 'active' || d.site !== x.target) return fail('RECIPIENT_UNAVAILABLE');
          if (args.recipientRevision !== d.revision) return fail('STALE_ENDPOINT');
          const nextStock = add(d.stock, x.payload, 1);
          if (total(nextStock) > depot.capacity) return fail('CAPACITY');
          changes[dKey] = { ...d, stock: nextStock, revision: d.revision + 1 };
        } else if (unit && unit.side === side) {
          const uKey = lk(recipient);
          const uLog = r[uKey];
          const uTr = r[tk(recipient)];
          if (r[kk(recipient)].status !== 'active' || uTr.phase !== 'stationary' || uTr.site !== x.target) {
            return fail('RECIPIENT_UNAVAILABLE');
          }
          if (args.recipientRevision !== uLog.revision) return fail('STALE_ENDPOINT');
          const nextStock = add(uLog.stock, x.payload, 1);
          if (!fits(nextStock, this.log.cards.get(recipient).startingResources)) return fail('CAPACITY');
          changes[uKey] = { ...uLog, stock: nextStock, job: null, revision: uLog.revision + 1 };
        } else {
          return fail('RECIPIENT_UNAVAILABLE');
        }
      }

      changes[sk(id)] = {
        ...x,
        status: 'completed',
        payload: zero(),
        endedAt: now,
        revision: revision + 1
      };
      return { ok: true, changes };
    }

    if (type === 'loss') {
      if (x.status !== 'inbound') return fail('NOT_INBOUND');
      if (meta.category === 'airSupply' && total(x.payload) > 0) {
        this.log.account(r, changes, side, 'lost', x.payload);
      }
      changes[sk(id)] = {
        ...x,
        status: 'lost',
        payload: zero(),
        endedAt: now,
        revision: revision + 1
      };
      return { ok: true, changes };
    }

    return fail('UNKNOWN_SUPPORT_EVENT');
  }

  view(r) {
    const missions = [...this.missions.values()].map(meta => ({
      ...meta,
      ...r[sk(meta.id)]
    }));
    const summary = Object.fromEntries(
      SIDES.map(side => {
        const own = missions.filter(m => m.side === side);
        return [
          side,
          {
            budgets: this.budgets[side],
            available: own.filter(m => m.status === 'available').length,
            inbound: own.filter(m => m.status === 'inbound').length,
            completed: own.filter(m => m.status === 'completed').length,
            lost: own.filter(m => m.status === 'lost').length
          }
        ];
      })
    );
    return {
      dropCapacity: this.dropCapacity,
      delays: this.delays,
      heldProfiles: [...this.heldProfiles].sort(),
      summary,
      missions
    };
  }
}

module.exports = { SupportDomain };
