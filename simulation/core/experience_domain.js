'use strict';
// AW-13: Abstract individual experience, specialist qualifications, and crew
// projection inside the shared VersionedStore. No combat multipliers, no
// person generation, and no faction-specific XP bonuses.
const { cards } = require('../design/unit-catalog-aw06.json');

const SIDES = ['US', 'VDV'];
const SOURCES = ['action', 'objective', 'survival', 'support'];
const byCard = new Map(cards.map(c => [c.id, c]));
const pk = id => 'person:' + id;
const ek = id => 'exp:' + id;
const kk = id => 'kit:' + id;
const tk = id => 'transport:' + id;
const fail = reason => ({ ok: false, reason });
const int = (n, min = 0, max = Number.MAX_SAFE_INTEGER) =>
  Number.isSafeInteger(n) && n >= min && n <= max;

const DEFAULT_TIERS = Object.freeze([
  Object.freeze({ id: 'green', minXp: 0, level: 0 }),
  Object.freeze({ id: 'trained', minXp: 100, level: 1 }),
  Object.freeze({ id: 'veteran', minXp: 300, level: 2 }),
  Object.freeze({ id: 'elite', minXp: 600, level: 3 })
]);

function validateTiers(tiers, maxXp) {
  if (!Array.isArray(tiers) || tiers.length < 2) return false;
  const ids = new Set();
  for (let i = 0; i < tiers.length; i++) {
    const t = tiers[i];
    if (!t || typeof t.id !== 'string' || !t.id || ids.has(t.id)) return false;
    if (!int(t.minXp, 0, maxXp) || !int(t.level, 0, 100)) return false;
    if (i === 0 ? t.minXp !== 0 || t.level !== 0 : t.minXp <= tiers[i - 1].minXp || t.level !== i) {
      return false;
    }
    ids.add(t.id);
  }
  return true;
}

class ExperienceDomain {
  constructor(m, personnel, transport) {
    const cfg = m.experience;
    if (
      !personnel ||
      !transport ||
      cfg?.schema !== 1 ||
      !int(cfg.maxXp, 1, 100000) ||
      !int(cfg.maxAward, 1, cfg.maxXp) ||
      !validateTiers(cfg.tiers, cfg.maxXp)
    ) {
      throw Error('Invalid experience manifest');
    }
    this.p = personnel;
    this.t = transport;
    this.maxXp = cfg.maxXp;
    this.maxAward = cfg.maxAward;
    this.tiers = cfg.tiers;
    this.tierIds = new Set(cfg.tiers.map(t => t.id));
    this.units = new Map(m.units.map(u => [u.id, u]));
    this.cards = new Map();
    for (const u of m.units) {
      const c = byCard.get(u.type);
      if (!c) throw Error('Unknown card for experience ' + u.id);
      this.cards.set(u.id, c);
    }
  }

  tierFor(xp) {
    let tier = this.tiers[0].id;
    for (let i = 1; i < this.tiers.length; i++) {
      if (xp >= this.tiers[i].minXp) tier = this.tiers[i].id;
      else break;
    }
    return tier;
  }

  initial() {
    const out = {};
    for (const id of this.p.people.keys()) {
      out[ek(id)] = { tier: this.tiers[0].id, awards: 0, revision: 0 };
    }
    return out;
  }

  count() {
    return this.p.people.size;
  }

  valid(r) {
    for (const id of this.p.people.keys()) {
      const x = r[ek(id)];
      const p = r[pk(id)];
      if (!x || !p || Object.keys(x).length !== 3) return false;
      if (!this.tierIds.has(x.tier) || !int(x.awards) || !int(x.revision)) return false;
      if (p.xp > this.maxXp) return false;
      if (x.tier !== this.tierFor(p.xp)) return false;
      if (p.xp === 0 && x.awards !== 0) return false;
      if (p.xp > 0 && x.awards === 0) return false;
    }
    return true;
  }

  transition(a, b, keys) {
    for (const k of keys) {
      if (!k.startsWith('exp:')) continue;
      const x = a[k];
      const y = b[k];
      if (!x || !y || y.revision !== x.revision + 1 || y.awards < x.awards) return false;
    }
    return true;
  }

  guardPerson(r, id, type, args) {
    if (type === 'xp') return fail('USE_EXPERIENCE_EVENT');
    if (type === 'transfer') {
      const p = r[pk(id)];
      const srcSlot = p?.slot ? this.p.slots.get(p.slot) : null;
      const dstSlot = args?.slot ? this.p.slots.get(args.slot) : null;
      if (srcSlot && dstSlot) {
        const a = r[tk(srcSlot.unit)];
        const b = r[tk(dstSlot.unit)];
        if (!a || !b || a.phase !== 'stationary' || b.phase !== 'stationary' || a.site !== b.site) {
          return fail('NOT_COLOCATED');
        }
      }
    }
    return { ok: true };
  }

  plan(r, side, id, revision, type, args = {}) {
    const d = this.p.people.get(id);
    if (!d || d.side !== side) return fail('UNKNOWN_OR_FOREIGN_PERSON');
    const x = r[ek(id)];
    const p = r[pk(id)];
    if (!int(revision) || x.revision !== revision) return fail('STALE_EXPERIENCE');
    if (
      !args ||
      args.confirmed !== true ||
      args.personId !== id ||
      args.revision !== revision ||
      args.personRevision !== p.revision ||
      args.event !== type
    ) {
      return fail('UNCONFIRMED');
    }
    if (type === 'award') {
      if (!SOURCES.includes(args.source)) return fail('INVALID_XP_SOURCE');
      if (!int(args.amount, 1, this.maxAward)) return fail('BAD_XP');
      if (p.status !== 'assigned') return fail('NOT_ASSIGNED');
      const slot = this.p.slots.get(p.slot);
      if (!slot || r[kk(slot.unit)].status !== 'active') return fail('NOT_ACTIVE');
      if (r[tk(slot.unit)].phase === 'unplaced') return fail('UNIT_UNPLACED');
      if (p.xp >= this.maxXp) return fail('AT_MAX_XP');
      const delta = Math.min(args.amount, this.maxXp - p.xp);
      const nextXp = p.xp + delta;
      const changes = {
        [pk(id)]: this.p.next(p, 'assigned', p.slot, r.clock.second, nextXp),
        [ek(id)]: {
          tier: this.tierFor(nextXp),
          awards: x.awards + 1,
          revision: revision + 1
        }
      };
      return { ok: true, changes };
    }
    return fail('UNKNOWN_EXPERIENCE_EVENT');
  }

  view(r) {
    const byUnit = new Map();
    for (const id of this.units.keys()) byUnit.set(id, []);
    const reserves = Object.fromEntries(
      SIDES.map(side => [side, { total: 0, byQualification: {}, byTier: {} }])
    );
    const casualties = Object.fromEntries(
      SIDES.map(side => [side, { dead: 0, deadXp: 0, wounded: 0, treatment: 0 }])
    );
    const people = [];

    for (const [id, d] of this.p.people) {
      const p = r[pk(id)];
      const e = r[ek(id)];
      people.push({
        id,
        side: d.side,
        nation: d.nation,
        status: p.status,
        slot: p.slot,
        qualifications: d.qualifications,
        xp: p.xp,
        personRevision: p.revision,
        ...e
      });
      if (p.status === 'assigned' && p.slot) {
        const slot = this.p.slots.get(p.slot);
        if (slot) byUnit.get(slot.unit).push({ d, p, e, role: slot.role });
      } else if (p.status === 'available') {
        const res = reserves[d.side];
        res.total++;
        res.byTier[e.tier] = (res.byTier[e.tier] || 0) + 1;
        for (const q of d.qualifications) {
          res.byQualification[q] = (res.byQualification[q] || 0) + 1;
        }
      } else if (p.status === 'dead') {
        casualties[d.side].dead++;
        casualties[d.side].deadXp += p.xp;
      } else if (p.status === 'wounded') {
        casualties[d.side].wounded++;
      } else if (p.status === 'treatment') {
        casualties[d.side].treatment++;
      }
    }

    const units = [...this.units.values()].map(u => {
      const crew = byUnit.get(u.id);
      const totalXp = crew.reduce((n, c) => n + c.p.xp, 0);
      const meanXp = crew.length ? Math.floor(totalXp / crew.length) : 0;
      const tier = crew.length ? this.tierFor(meanXp) : 'uncrewed';
      const c = this.cards.get(u.id);
      const roleCounts = {};
      for (const m of crew) roleCounts[m.role] = (roleCounts[m.role] || 0) + 1;
      const missingRoles = {};
      for (const role of c.roles) {
        const have = roleCounts[role.role] || 0;
        if (have < role.count) missingRoles[role.role] = role.count - have;
      }
      return {
        id: u.id,
        side: u.side,
        type: u.type,
        status: r[kk(u.id)].status,
        billets: u.billets,
        assigned: crew.length,
        vacancies: u.billets - crew.length,
        totalXp,
        meanXp,
        tier,
        missingRoles
      };
    });

    return { units, reserves, casualties, people };
  }
}

module.exports = { ExperienceDomain, DEFAULT_TIERS, XP_SOURCES: SOURCES };
