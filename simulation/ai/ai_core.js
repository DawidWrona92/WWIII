'use strict';
// AW-20: Shared AI core consuming ONLY Fog-of-War observe(side) and emitting
// standard MatchEngine orders within a fixed decision budget. Zero cheats.
const { PRNG } = require('../engine/prng');
const { distanceM, shortestPathSites } = require('../engine/terrain_los');
const { shortestDistances } = require('../design/map_contract');

// Infantry flanking: a detour through a covered local position is accepted up to this factor
// of the direct route and only while enemies are seen near the target or the squad has losses.
const FLANK_MAX_DETOUR = 1.5;
const FLANK_THREAT_M = 650;
const FLANK_CHANCE_BPS = 6000;

class SharedAI {
  constructor({ side, profile, personality, competence, seed = 1985 }) {
    if (!['US', 'VDV'].includes(side)) throw Error('Invalid AI side');
    if (!profile || !profile.id) throw Error('AI profile required');
    this.side = side;
    this.profile = profile;
    this.personality = personality || { id: 'balanced', aggression: 50, reserveBufferRp: 0, orderCapDelta: 0 };
    this.competence = competence || { id: 'standard', maxOrdersPerTick: 4, decisionCadenceS: 5, useSupport: true, useRepairs: true };
    this.prng = new PRNG((seed ^ (side === 'US' ? 0x101 : 0x106)) >>> 0);
    this.lastDecisionAt = -999;
    this.stats = { ticks: 0, ordersEmitted: 0, buys: 0, moves: 0, flanks: 0, captures: 0, extractions: 0, supports: 0 };
  }

  decide(obs) {
    if (obs.second - this.lastDecisionAt < this.competence.decisionCadenceS) return [];
    this.lastDecisionAt = obs.second;
    this.stats.ticks++;

    const budget = Math.max(1, this.competence.maxOrdersPerTick + (this.personality.orderCapDelta || 0));
    const orders = [];
    const push = o => {
      if (orders.length < budget) {
        orders.push(o);
        this.stats.ordersEmitted++;
        return true;
      }
      return false;
    };

    const sitesById = new Map(obs.map.sites.map(s => [s.id, s]));
    const homeSite = obs.map.spawns[obs.side].homeSite;
    const dropZone = obs.map.spawns[obs.side].dropZone;
    const busyUnits = new Set();

    // 1. Immediate objective actions (Conquer capture / Extraction pickup & deliver)
    if (obs.mode === 'conquer' && obs.conquer) {
      for (const sec of obs.conquer.sectors) {
        if (sec.owner === obs.side || sec.contested) continue;
        const capturer = obs.ownUnits.find(u => !busyUnits.has(u.id) && u.phase === 'stationary' && u.site === sec.site && u.profile.canCapture);
        if (capturer && push({ type: 'capture', unitId: capturer.id, sectorId: sec.id })) {
          busyUnits.add(capturer.id);
          this.stats.captures++;
        }
      }
    } else if (obs.mode === 'extraction' && obs.extraction) {
      for (const obj of obs.extraction.objectives) {
        if (obj.status === 'carried') {
          const carrier = obs.ownUnits.find(u => !busyUnits.has(u.id) && u.id === obj.carrier && u.phase === 'stationary' && u.site === dropZone);
          if (carrier && push({ type: 'extract_deliver', carrierId: carrier.id, objectiveId: obj.id })) {
            busyUnits.add(carrier.id);
            this.stats.extractions++;
          }
        } else if (obj.status === 'on_ground') {
          const carrier = obs.ownUnits.find(
            u => !busyUnits.has(u.id) && u.phase === 'stationary' && u.site === obj.site && u.profile.canExtract && u.occupancy.objectives < 2 && (!u.condition || u.condition.operation)
          );
          if (carrier && push({ type: 'extract_pickup', carrierId: carrier.id, objectiveId: obj.id })) {
            busyUnits.add(carrier.id);
            this.stats.extractions++;
          }
        }
      }
    }

    // 1.5. Symmetric air & mechanized transport orchestration (AW-31 H4: board at homeSite, disembark at forward site)
    if (orders.length < budget) {
      const transports = obs.ownUnits.filter(
        u => !busyUnits.has(u.id) && (u.kind === 'air' || (u.kind === 'vehicle' && !u.profile.canExtract)) && u.phase === 'stationary' && u.profile.passengerCap > 0
      );
      for (const tr of transports) {
        if (orders.length >= budget) break;
        if (tr.passengers && tr.passengers.length > 0 && tr.site !== homeSite && tr.readyActions?.includes('unload')) {
          if (push({ type: 'leave', carrierId: tr.id, passengerId: tr.passengers[0] })) {
            busyUnits.add(tr.id);
          }
        } else if ((!tr.passengers || tr.passengers.length === 0) && tr.site === homeSite && tr.stock.F >= 2 && tr.readyActions?.includes('load')) {
          const sq = obs.ownUnits.find(
            u =>
              !busyUnits.has(u.id) &&
              u.kind === 'infantry' &&
              u.phase === 'stationary' &&
              u.site === homeSite &&
              u.assigned > 0 &&
              u.assigned <= tr.profile.passengerCap &&
              (tr.kind === 'air' ? u.profile.canCapture : u.profile.weapons.length > 0)
          );
          if (sq && push({ type: 'board', carrierId: tr.id, passengerId: sq.id })) {
            busyUnits.add(tr.id);
            busyUnits.add(sq.id);
          }
        }
      }
    }

    // 2. Field repairs (AW-11) when competent and co-located
    if (this.competence.useRepairs && orders.length < budget) {
      const repairers = obs.ownUnits.filter(u => !busyUnits.has(u.id) && u.phase === 'stationary' && u.profile.canRepair && u.stock.B > 0);
      for (const eng of repairers) {
        const broken = obs.ownUnits.find(
          u => u.phase === 'stationary' && u.site === eng.site && u.condition && (!u.condition.mobility || !u.condition.operation || !u.condition.communication)
        );
        if (broken) {
          const ch = !broken.condition.mobility ? 'mobility' : !broken.condition.operation ? 'operation' : 'communication';
          if (push({ type: 'repair', actorId: eng.id, targetId: broken.id, channel: ch })) {
            busyUnits.add(eng.id);
          }
        }
      }
    }

    // 3. Purchasing from finite reserves according to profile weights, tactical counters & planned saving (AW-31 H1)
    if (orders.length < budget) {
      const spendable = obs.rp - (this.personality.reserveBufferRp || 0);
      const unlocked = obs.ownReserve.filter(u => u.unlock <= obs.second && u.cost <= obs.rpCap);
      if (unlocked.length && spendable > 0) {
        const enemyArmorSeen = obs.visibleEnemies.some(e => e.armorClass === 'armored');
        const enemyAirSeen = obs.visibleEnemies.some(e => e.armorClass === 'air');
        const ownExtractors = obs.ownUnits.filter(u => u.profile.canExtract).length;

        let best = null;
        for (const u of unlocked) {
          let w = (this.profile.buyWeights[u.type] ?? this.profile.kindWeights[u.kind] ?? 10);
          if (obs.mode === 'extraction' && u.profile.canExtract && ownExtractors < 2) w += 60;
          if (obs.mode === 'conquer' && u.profile.canCapture) w += 15;
          if (enemyArmorSeen && (u.type.includes('tow') || u.type.includes('dragon') || u.type.includes('fagot'))) w += 35;
          if (enemyAirSeen && (u.type.includes('_aa') || u.type.includes('_zu'))) w += 35;
          if (u.cost <= spendable) w += 10; // slight preference for immediately deployable reinforcement
          w += this.prng.nextInt(0, 8);
          if (!best || w > best.w) best = { u, w };
        }
        if (best) {
          if (best.u.cost <= spendable) {
            if (push({ type: 'call', unitId: best.u.id })) this.stats.buys++;
          } else if (best.u.cost > spendable + 240 || obs.rp >= obs.rpCap - 40) {
            // Fallback to best currently affordable unit if top target is too far away or near RP cap
            const affordable = unlocked.filter(u => u.cost <= spendable);
            if (affordable.length) {
              affordable.sort((a, b) => (this.profile.buyWeights[b.type] ?? 10) - (this.profile.buyWeights[a.type] ?? 10));
              if (push({ type: 'call', unitId: affordable[0].id })) this.stats.buys++;
            }
          }
        }
      }
    }

    // 4. Off-map support (AW-14: smoke & airdrop)
    if (this.competence.useSupport && orders.length < budget) {
      const validCaller = u =>
        u.phase === 'stationary' &&
        Array.isArray(u.readyActions) &&
        (u.readyActions.includes('observe') || u.readyActions.includes('command'));
      const smokeMission = obs.supportMissions.find(m => m.category === 'externalIndirect' && m.status === 'available');
      if (smokeMission && this.prng.chanceBps((this.profile.smokeChanceBps ?? 1500))) {
        const spotter = obs.ownUnits.find(validCaller);
        const threat = obs.visibleEnemies[0];
        if (spotter && threat && threat.site) {
          if (push({ type: 'smoke', callerId: spotter.id, targetSite: threat.site })) {
            this.stats.supports++;
          }
        }
      }
      const dropMission = obs.supportMissions.find(m => m.category === 'airSupply' && m.status === 'available');
      if (dropMission && obs.homeDepot && obs.homeDepot.stock.A >= 4 && this.prng.chanceBps(this.profile.airdropChanceBps ?? 1200)) {
        const lowAmmo = obs.ownUnits.find(u => u.phase === 'stationary' && u.site !== homeSite && u.stock.A <= 2 && u.profile.weapons.length > 0);
        const caller = obs.ownUnits.find(validCaller);
        if (lowAmmo && caller) {
          if (push({ type: 'airdrop', callerId: caller.id, targetSite: lowAmmo.site, payload: { A: 4, X: 0, F: 0, B: 0, M: 0 } })) {
            this.stats.supports++;
          }
        }
      }
    }

    // 5. Movement & tactical positioning (with sector assignment spreading)
    const assignedCounts = new Map();
    for (const u of obs.ownUnits) {
      const loc = u.movingTo || u.site;
      if (loc) assignedCounts.set(loc, (assignedCounts.get(loc) || 0) + 1);
    }

    const idleUnits = obs.ownUnits.filter(u => !busyUnits.has(u.id) && u.phase === 'stationary' && (!u.condition || u.condition.mobility));
    for (const u of idleUnits) {
      if (orders.length >= budget) break;
      const targetSite = this.#chooseDestination(obs, u, sitesById, homeSite, dropZone, assignedCounts);
      if (targetSite && targetSite !== u.site) {
        const viaSite = this.#chooseFlank(obs, u, targetSite, sitesById);
        const order = viaSite ? { type: 'move', unitId: u.id, targetSite, viaSite } : { type: 'move', unitId: u.id, targetSite };
        if (push(order)) {
          assignedCounts.set(targetSite, (assignedCounts.get(targetSite) || 0) + 1);
          this.stats.moves++;
          if (viaSite) this.stats.flanks++;
        }
      }
    }

    return orders;
  }

  // Picks a covered waypoint for an infantry advance when the direct approach is watched.
  // Uses only the static map and what the side itself can see (observe), never hidden units.
  #chooseFlank(obs, u, targetSite, sitesById) {
    if (!['infantry', 'team'].includes(u.kind) || !u.site) return null;
    const target = sitesById.get(targetSite);
    const threats = obs.visibleEnemies.filter(e => distanceM(e, target) <= FLANK_THREAT_M);
    const losses = u.billets > 0 && u.assigned < u.billets;
    if (!threats.length && !losses) return null;
    if (!this.prng.chanceBps(FLANK_CHANCE_BPS)) return null;
    const from = shortestDistances(obs.map, u.site);
    const to = shortestDistances(obs.map, targetSite);
    const direct = from.get(targetSite);
    if (!direct) return null;
    const onDirect = new Set(shortestPathSites(obs.map, u.site, targetSite) || []);
    let best = null;
    for (const site of obs.map.sites) {
      if (onDirect.has(site.id) || site.role === 'home' || !from.has(site.id) || !to.has(site.id)) continue;
      const detour = from.get(site.id) + to.get(site.id);
      if (detour > direct * FLANK_MAX_DETOUR) continue;
      const exposure = threats.length ? Math.min(...threats.map(e => distanceM(e, site))) : FLANK_THREAT_M;
      const score = site.concealment * 2 + site.cover + Math.floor(exposure / 20) - Math.floor((detour - direct) / 15);
      if (!best || score > best.score) best = { id: site.id, score };
    }
    return best ? best.id : null;
  }

  #chooseDestination(obs, u, sitesById, homeSite, dropZone, assignedCounts) {
    // Extraction carriers: deliver carried objectives first, else head to nearest on_ground objective
    if (obs.mode === 'extraction' && obs.extraction && u.profile.canExtract) {
      const carrying = obs.extraction.objectives.some(o => o.status === 'carried' && o.carrier === u.id);
      if (carrying) return dropZone;
      const freeObjs = obs.extraction.objectives.filter(o => o.status === 'on_ground');
      if (freeObjs.length) {
        freeObjs.sort((a, b) => distanceM(u, sitesById.get(a.site)) - distanceM(u, sitesById.get(b.site)));
        return freeObjs[0].site;
      }
    }

    // Air units: airlift shuttle when carrying/loading infantry; otherwise recon/gunship overwatch on non-home LZs
    if (u.kind === 'air') {
      if (u.stock.F <= 1) return null;
      const lzs = obs.map.sites
        .filter(s => s.landingEligible && s.role !== 'home')
        .sort((a, b) => distanceM(u, a) - distanceM(u, b));
      if (!lzs.length) return null;

      // Loaded transport helicopter: fly directly to best unowned landingEligible sector or nearest objective LZ
      if (u.passengers && u.passengers.length > 0) {
        if (obs.mode === 'conquer' && obs.conquer) {
          const secLzs = obs.conquer.sectors
            .filter(s => s.owner !== obs.side && sitesById.get(s.site)?.landingEligible)
            .sort((a, b) => (assignedCounts.get(a.site) || 0) - (assignedCounts.get(b.site) || 0) || b.vpRate - a.vpRate || distanceM(u, sitesById.get(a.site)) - distanceM(u, sitesById.get(b.site)));
          if (secLzs.length) return secLzs[0].site;
        }
        if (obs.mode === 'extraction' && obs.extraction) {
          const freeObjs = obs.extraction.objectives.filter(o => o.status === 'on_ground');
          if (freeObjs.length) {
            const bestLz = lzs
              .slice()
              .sort((a, b) => {
                const da = Math.min(...freeObjs.map(o => distanceM(a, sitesById.get(o.site))));
                const db = Math.min(...freeObjs.map(o => distanceM(b, sitesById.get(o.site))));
                return da - db;
              })[0];
            if (bestLz) return bestLz.id;
          }
        }
        return lzs[0].id;
      }

      // Empty transport helicopter at forward LZ: return to homeSite if a squad is waiting to be airlifted
      if (u.profile.passengerCap > 0 && u.site !== homeSite && u.stock.F >= 3) {
        const waitingSquad = obs.ownUnits.some(
          x => x.kind === 'infantry' && x.phase === 'stationary' && x.site === homeSite && x.profile.canCapture && x.assigned > 0 && x.assigned <= u.profile.passengerCap
        );
        if (waitingSquad) return homeSite;
      }

      if (u.site === homeSite || this.prng.chanceBps(2000)) {
        return this.prng.pick(lzs).id;
      }
      return null;
    }

    // Conquer mode: hold contested sectors to fight; otherwise spread across unowned sectors
    if (obs.mode === 'conquer' && obs.conquer) {
      const hereSec = obs.conquer.sectors.find(s => s.site === u.site);
      if (hereSec && hereSec.contested) return null;
      if (hereSec && hereSec.owner === obs.side && this.personality.aggression < 55 && (assignedCounts.get(u.site) || 0) <= 2) {
        return null;
      }

      const preferred = new Set(this.profile.preferredFunctions || []);
      const candidates = obs.conquer.sectors.filter(s => {
        const site = sitesById.get(s.site);
        if (u.kind === 'vehicle' && !site.vehiclePassable) return false;
        return true;
      });
      if (!candidates.length) return null;

      const unowned = candidates.filter(s => s.owner !== obs.side);
      const pool = (unowned.length ? unowned : candidates).slice().sort((a, b) => {
        const da = distanceM(u, sitesById.get(a.site));
        const db = distanceM(u, sitesById.get(b.site));
        return da - db || b.vpRate - a.vpRate;
      });
      if (!unowned.length && u.site !== homeSite) return null;

      let best = null;
      for (const s of pool) {
        const site = sitesById.get(s.site);
        const crowd = assignedCounts.get(s.site) || 0;
        let score = s.vpRate * 15 - Math.floor(distanceM(u, site) / 35) - crowd * 30;
        if (preferred.has(s.sectorFunction)) score += 20;
        if (s.contested) score += Math.floor(this.personality.aggression / 4);
        if (s.owner !== obs.side && u.profile.canCapture) score += 30;
        score += this.prng.nextInt(0, 12);
        if (!best || score > best.score) best = { site: s.site, score };
      }
      return best ? best.site : null;
    }

    // Extraction combat escort: move towards spotted enemies or active on_ground objectives
    if (obs.mode === 'extraction' && obs.extraction) {
      const targetEnemy = obs.visibleEnemies.find(e => e.site);
      if (targetEnemy && this.personality.aggression >= 50) {
        const s = sitesById.get(targetEnemy.site);
        if (s && (u.kind !== 'vehicle' || s.vehiclePassable)) return s.id;
      }
      const onGround = obs.extraction.objectives.filter(o => o.status === 'on_ground');
      const hereHasObj = onGround.some(o => o.site === u.site);
      if (onGround.length && !hereHasObj) {
        const reachable = onGround
          .map(o => sitesById.get(o.site))
          .filter(s => s && (u.kind !== 'vehicle' || s.vehiclePassable))
          .sort((a, b) => (assignedCounts.get(a.id) || 0) - (assignedCounts.get(b.id) || 0) || distanceM(u, a) - distanceM(u, b));
        if (reachable.length) return reachable[0].id;
      }
    }

    return null;
  }
}

module.exports = { SharedAI };
