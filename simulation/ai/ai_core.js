'use strict';
// AW-20: Shared AI core consuming ONLY Fog-of-War observe(side) and emitting
// standard MatchEngine orders within a fixed decision budget. Zero cheats.
const { PRNG } = require('../engine/prng');
const { distanceM, shortestPathSites } = require('../engine/terrain_los');
const { shortestDistances } = require('../design/map_contract');
const { TOWERS, isGun } = require('../core/transport_domain');

// Infantry flanking: a detour through a covered local position is accepted up to this factor
// of the direct route and only while enemies are seen near the target or the squad has losses.
const FLANK_MAX_DETOUR = 1.5;
const FLANK_THREAT_M = 650;
const FLANK_CHANCE_BPS = 6000;
// Tactics (I5b). Ambush: a squad holding a place with good concealment keeps its fire (return fire) until the
// enemy it sees comes within AMBUSH_M, then opens up. Hunt: infantry advancing on a place where the enemy is seen
// moves on hunt (stops at contact, takes cover) and marches on once nothing is in sight within RESUME_M. Smoke: a
// squad pressed hard at a disputed place screens itself with its own grenades.
const TACTICAL_ORDERS = 3;
const AMBUSH_CONCEALMENT = 30;
const AMBUSH_M = 230;
const RESUME_M = 550;
const SMOKE_PRESSURE = 50;
const LZ_HOT_M = 450;
const HUNT_PAUSE_S = 30;
// A gun is towed to a quiet place behind the squads. At home it waits this long for a tractor before
// its crew starts pushing it.
const TRACTOR_WAIT_S = 300;
// A weapon team at home waits this long for an empty truck that is nearly back.
const LIFT_WAIT_S = 45;
const LIFT_NEAR_M = 450;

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
    this.haltedAt = new Map(); // unitId -> second it stopped on a hunt
    this.waitSince = new Map(); // gun or weapon team -> second it was first seen waiting at home
    this.stats = { ticks: 0, ordersEmitted: 0, buys: 0, moves: 0, flanks: 0, captures: 0, extractions: 0, supports: 0, supplyRuns: 0, tows: 0, teamLifts: 0 };
  }

  decide(obs) {
    if (obs.second - this.lastDecisionAt < this.competence.decisionCadenceS) return [];
    this.lastDecisionAt = obs.second;
    this.stats.ticks++;

    // The competence's order cap covers everything; a third of it (rounded down) is kept for quick tactical orders
    // (fire discipline, hunting, smoke), so a novice does no such micro at all.
    const cap = Math.max(1, this.competence.maxOrdersPerTick + (this.personality.orderCapDelta || 0));
    const tacticalCap = Math.min(TACTICAL_ORDERS, Math.floor(cap / 3));
    const budget = cap - tacticalCap;
    const orders = [];
    const push = o => {
      if (orders.length - tactical < budget) {
        orders.push(o);
        this.stats.ordersEmitted++;
        return true;
      }
      return false;
    };

    // Tactical settings (fire discipline, hunting, smoke) are quick orders on their own small share of the cap.
    let tactical = 0;
    const pushT = o => {
      if (tactical >= tacticalCap) return false;
      tactical++;
      orders.push(o);
      this.stats.ordersEmitted++;
      return true;
    };
    const sitesById = new Map(obs.map.sites.map(s => [s.id, s]));
    const homeSite = obs.map.spawns[obs.side].homeSite;
    const dropZone = obs.map.spawns[obs.side].dropZone;
    const busyUnits = new Set();

    // 1. Immediate objective actions (Conquer capture / Extraction pickup & deliver)
    if (obs.mode === 'conquer' && obs.conquer) {
      // Sectors are taken by standing on them (tug of war): a squad on a sector not yet ours stays and pulls.
      for (const sec of obs.conquer.sectors) {
        if (sec.owner === obs.side) continue;
        for (const u of obs.ownUnits) {
          if (u.phase === 'stationary' && u.site === sec.site && u.profile.canCapture) {
            if (!busyUnits.has(u.id)) this.stats.captures++;
            busyUnits.add(u.id);
          }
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
          // The crate is loaded first (I5b, a tug of war like a sector's): it is picked up once the bar is ours.
          const loaded = typeof obj.progress !== 'number' || obj.progress === (obs.side === 'US' ? 100 : -100);
          const carrier = loaded && obs.ownUnits.find(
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
    if (orders.length - tactical < budget) {
      // Supply trucks lift a squad only for the opening move in Conquer (before anyone needs ammunition).
      const opening = obs.mode === 'conquer' && obs.second < 60;
      // Later a supply truck leaves its round only to tow a gun; in Extraction the trucks stay with the objectives.
      const gun = this.#gunSite(obs, sitesById, homeSite)
        ? obs.ownUnits.find(u => isGun(u) && u.phase === 'stationary' && u.site === homeSite && u.assigned > 0)
        : null;
      const tows = u => gun && !busyUnits.has(gun.id) && TOWERS.has(u.type) && gun.assigned + (u.cargo ? u.cargo.A + u.cargo.X + u.cargo.F : 0) <= u.profile.passengerCap;
      const transports = obs.ownUnits.filter(
        u => !busyUnits.has(u.id) && (u.kind === 'air' || (u.kind === 'vehicle' && (!u.profile.canExtract || opening || tows(u) || (u.passengers && u.passengers.length > 0)))) && u.phase === 'stationary' && u.profile.passengerCap > 0
      );
      for (const tr of transports) {
        if (orders.length - tactical >= budget) break;
        if (tr.passengers && tr.passengers.length > 0 && tr.site !== homeSite && tr.readyActions?.includes('unload')) {
          if (push({ type: 'leave', carrierId: tr.id, passengerId: tr.passengers[0] })) {
            busyUnits.add(tr.id);
          }
        } else if ((!tr.passengers || tr.passengers.length === 0) && tr.site === homeSite && tr.stock.F >= 2 && tr.readyActions?.includes('load')) {
          if (tows(tr) && (!tr.condition || tr.condition.mobility)) {
            if (push({ type: 'board', carrierId: tr.id, passengerId: gun.id })) {
              busyUnits.add(tr.id);
              busyUnits.add(gun.id);
              this.stats.tows++;
            }
            continue;
          }
          if (tr.profile.canExtract && !opening) continue;
          // A squad that can take ground goes first (a carrier full of staff captures nothing), the biggest that fits.
          const fits = obs.ownUnits
            .filter(
              u =>
                !busyUnits.has(u.id) &&
                (u.kind === 'infantry' || (tr.kind === 'vehicle' && u.kind === 'team' && !isGun(u))) &&
                u.phase === 'stationary' &&
                u.site === homeSite &&
                u.assigned > 0 &&
                u.assigned <= tr.profile.passengerCap &&
                (tr.kind === 'air' ? u.profile.canCapture : u.profile.weapons.length > 0)
            )
            .sort((a, b) => Number(b.profile.canCapture) - Number(a.profile.canCapture) || b.assigned - a.assigned);
          const sq = fits[0];
          if (sq && push({ type: 'board', carrierId: tr.id, passengerId: sq.id })) {
            busyUnits.add(tr.id);
            busyUnits.add(sq.id);
            if (sq.kind === 'team') this.stats.teamLifts++;
          }
        }
      }
    }

    // 1.7. Field supply (I5b): supply trucks shuttle ammunition and fuel from the home depot to units that ran low.
    // A truck with an empty bed loads at home (and fills its own tank there); a loaded one drives to the place where
    // its load is most needed and hands it out, the neediest unit first. In Extraction the trucks that carry
    // objectives stay on that job.
    if (orders.length - tactical < budget) {
      const need = u => {
        const f = u.fullStock;
        if (!f) return { A: 0, X: 0, F: 0 };
        const armed = u.profile.weapons.length > 0 && u.site !== homeSite;
        const lowAmmo = armed && (Math.max(0, f.A - u.stock.A) + Math.max(0, f.X - u.stock.X)) * 2 >= f.A + f.X;
        const lowFuel = f.F > 0 && u.stock.F * 3 <= f.F;
        return {
          A: lowAmmo ? Math.max(0, f.A - u.stock.A) : 0,
          X: lowAmmo ? Math.max(0, f.X - u.stock.X) : 0,
          F: lowFuel ? Math.max(0, f.F - u.stock.F) : 0
        };
      };
      const ownExtractors = obs.ownUnits.filter(u => u.profile.canExtract).length;
      const isTruck = u =>
        u.kind === 'vehicle' &&
        u.cargoCap > 0 &&
        u.profile.weapons.length === 0 &&
        !(u.passengers && u.passengers.length) &&
        !(obs.mode === 'extraction' && u.profile.canExtract && (ownExtractors < 3 || u.occupancy?.objectives > 0));
      const needy = obs.ownUnits.filter(u => u.phase === 'stationary' && !isTruck(u) && (n => n.A + n.X + n.F > 0)(need(u)));
      const trucks = obs.ownUnits.filter(u => !busyUnits.has(u.id) && isTruck(u) && (!u.condition || u.condition.mobility));
      const depot = obs.homeDepot;
      for (const tr of trucks) {
        if (orders.length - tactical >= budget) break;
        busyUnits.add(tr.id);
        if (tr.phase !== 'stationary') continue;
        const f = tr.fullStock;
        const ownFuel = f ? f.F - tr.stock.F : 0;
        const held = tr.cargo.A + tr.cargo.X + tr.cargo.F;
        // Its own tank first, from its bed.
        if (ownFuel > 0 && tr.cargo.F > 0 && (tr.site === homeSite || tr.stock.F <= 2)) {
          push({ type: 'supply_unload', carrierId: tr.id, targetId: tr.id });
          continue;
        }
        const gives = u => {
          const n = need(u);
          return Math.min(tr.cargo.A, n.A) + Math.min(tr.cargo.X, n.X) + Math.min(tr.cargo.F, n.F);
        };
        const here = needy.filter(u => u.site === tr.site && gives(u) > 0).sort((a, b) => gives(b) - gives(a));
        if (here.length) {
          push({ type: 'supply_unload', carrierId: tr.id, targetId: here[0].id });
          continue;
        }
        if (tr.site === homeSite && depot && held < tr.cargoCap) {
          // Load what the front is short of, its own tank first.
          const total = needy.reduce((t, u) => {
            const n = need(u);
            return { A: t.A + n.A, X: t.X + n.X, F: t.F + n.F };
          }, { A: 0, X: 0, F: ownFuel > 0 && tr.stock.F * 2 <= f.F ? ownFuel : 0 });
          const room = tr.cargoCap - held;
          const F = Math.min(total.F, depot.stock.F, room);
          const rest = room - F;
          const ammo = total.A + total.X;
          const A = ammo ? Math.min(total.A, depot.stock.A, Math.ceil((rest * total.A) / ammo)) : 0;
          const X = Math.min(total.X, depot.stock.X, rest - A);
          if (A + X + F > 0) {
            push({ type: 'supply_load', carrierId: tr.id, amount: { A, X, F } });
            continue;
          }
        }
        if (!held) {
          if (tr.site !== homeSite && tr.stock.F > 0) push({ type: 'move', unitId: tr.id, targetSite: homeSite });
          // Nothing to supply: the idle truck drives a waiting weapon team to the front.
          if (tr.site === homeSite && obs.mode === 'conquer' && tr.stock.F >= 2 && tr.readyActions?.includes('load')) {
            const team = obs.ownUnits.find(
              u => !busyUnits.has(u.id) && u.kind === 'team' && !isGun(u) && u.phase === 'stationary' && u.site === homeSite && u.assigned > 0 && u.assigned <= tr.profile.passengerCap
            );
            if (team && push({ type: 'board', carrierId: tr.id, passengerId: team.id })) {
              busyUnits.add(team.id);
              this.stats.teamLifts++;
            }
          }
          continue;
        }
        const bySite = new Map();
        for (const u of needy) {
          const site = sitesById.get(u.site) || (u.site === homeSite ? { id: homeSite, vehiclePassable: true, x: u.x, y: u.y } : null);
          if (!site || !site.vehiclePassable || u.site === tr.site) continue;
          bySite.set(u.site, { site, need: (bySite.get(u.site)?.need || 0) + gives(u) });
        }
        const contested = new Set((obs.conquer?.sectors || []).filter(s => s.contested).map(s => s.site));
        const best = [...bySite.values()]
          .filter(x => x.need > 0)
          .map(x => ({ id: x.site.id, score: x.need * 10 - Math.floor(distanceM(tr, x.site) / 50) - (contested.has(x.site.id) ? 40 : 0) }))
          .sort((a, b) => b.score - a.score)[0];
        if (best && tr.stock.F > 0) {
          if (push({ type: 'move', unitId: tr.id, targetSite: best.id })) this.stats.supplyRuns++;
        }
      }
    }

    // 2. Field repairs (AW-11) when competent and co-located
    if (this.competence.useRepairs && orders.length - tactical < budget) {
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
    if (orders.length - tactical < budget) {
      const spendable = obs.rp - (this.personality.reserveBufferRp || 0);
      const unlocked = obs.ownReserve.filter(u => u.unlock <= obs.second && u.cost <= obs.rpCap);
      if (unlocked.length && spendable > 0) {
        const enemyArmorSeen = obs.visibleEnemies.some(e => e.armorClass === 'armored');
        const enemyAirSeen = obs.visibleEnemies.some(e => e.armorClass === 'air');
        const ownExtractors = obs.ownUnits.filter(u => u.profile.canExtract).length;
        const ownAirDefence = obs.ownUnits.filter(u => u.type.includes('_aa') || u.type.includes('_zu')).length;

        const gunStranded = obs.mode === 'conquer' && obs.ownUnits.some(u => isGun(u) && u.site === homeSite) && !this.#hasTractor(obs);

        let best = null;
        for (const u of unlocked) {
          let w = (this.profile.buyWeights[u.type] ?? this.profile.kindWeights[u.kind] ?? 10);
          if (obs.mode === 'extraction' && u.profile.canExtract && ownExtractors < 2) w += 60;
          if (obs.mode === 'conquer' && u.profile.canCapture) w += 15;
          if (enemyArmorSeen && (u.type.includes('tow') || u.type.includes('dragon') || u.type.includes('fagot'))) w += 35;
          // Air defence answers seen enemy aircraft, one team at a time; without them it is dead weight.
          if (u.type.includes('_aa') || u.type.includes('_zu')) w += enemyAirSeen ? (ownAirDefence ? -10 : 35) : -30;
          // A car with no gun, no squad to carry and no repair kit adds nothing to the fight for ground or objectives.
          const p = u.profile;
          if (u.kind === 'vehicle' && !p.weapons.length && !p.canRepair && !p.canExtract && p.passengerCap < 6) w -= 35;
          if (gunStranded && TOWERS.has(u.type)) w += 60;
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
    if (this.competence.useSupport && orders.length - tactical < budget) {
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

    // 4.5. Tactics: ambush fire discipline, resuming a halted hunt, smoke under pressure.
    {
      const near = (u, m) => obs.visibleEnemies.some(e => distanceM(u, e) <= m);
      const contested = new Set((obs.conquer?.sectors || []).filter(x => x.contested).map(x => x.site));
      for (const u of obs.ownUnits) {
        if (tactical >= tacticalCap) break;
        if (u.kind !== 'infantry' && u.kind !== 'team') continue;
        if (u.phase === 'stationary' && u.site && u.site !== homeSite) {
          const site = sitesById.get(u.site);
          const hidden = site && site.concealment >= AMBUSH_CONCEALMENT;
          const springs = near(u, AMBUSH_M) || u.suppression > 0 || contested.has(u.site);
          const want = hidden && !springs ? 'return' : 'free';
          if (u.fireMode !== want && u.fireMode !== 'hold') {
            pushT({ type: 'fire_mode', unitId: u.id, mode: want });
            continue;
          }
          if (contested.has(u.site) && u.suppression >= SMOKE_PRESSURE && u.smokeLeft > 0 && obs.second >= u.smokeReadyAt && near(u, 400)) {
            pushT({ type: 'unit_smoke', unitId: u.id, x: u.x, y: u.y });
            continue;
          }
        }
        // A hunt that stopped at contact goes on when the coast is clear, or, after HUNT_PAUSE_S of fighting from
        // where it stopped, as an assault (unless the squad is pinned down).
        if (u.phase === 'moving' && u.halted && u.moveMode === 'hunt' && u.movingTo) {
          if (!this.haltedAt.has(u.id)) this.haltedAt.set(u.id, obs.second);
          const waited = obs.second - this.haltedAt.get(u.id);
          const clear = !near(u, RESUME_M) && !(u.suppression > 0);
          if (clear || (waited >= HUNT_PAUSE_S && !u.pinned)) {
            // An assault marches in (a hunt would stop again at the first shot).
            if (!clear) pushT({ type: 'move_mode', unitId: u.id, mode: 'march' });
            if (pushT({ type: 'move', unitId: u.id, targetSite: u.movingTo, redirect: true })) {
              busyUnits.add(u.id);
              this.haltedAt.delete(u.id);
            }
          }
        } else this.haltedAt.delete(u.id);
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
      if (orders.length - tactical >= budget) break;
      if (u.kind === 'team' && (isGun(u) ? this.#gunStays(obs, u, sitesById, homeSite) : this.#liftComing(obs, u, homeSite, sitesById))) continue;
      const targetSite = this.#chooseDestination(obs, u, sitesById, homeSite, dropZone, assignedCounts);
      if (targetSite && targetSite !== u.site) {
        const viaSite = this.#chooseFlank(obs, u, targetSite, sitesById);
        // Into a place where the enemy is seen (or that is in dispute) infantry goes hunting; elsewhere it marches.
        if (u.kind === 'infantry' || u.kind === 'team') {
          const dest = sitesById.get(targetSite);
          const hot = (obs.conquer?.sectors || []).some(x => x.site === targetSite && x.contested) || obs.visibleEnemies.some(e => dest && distanceM(e, dest) <= FLANK_THREAT_M);
          const mode = hot ? 'hunt' : 'march';
          if (u.moveMode !== mode) pushT({ type: 'move_mode', unitId: u.id, mode });
        }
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

  // Where a towed gun goes: the nearest quiet place by a road on the side's own half of the map, not one the enemy holds
  // or disputes.
  #gunSite(obs, sitesById, homeSite) {
    if (obs.mode !== 'conquer' || !obs.conquer) return null;
    const home = sitesById.get(homeSite);
    const enemyHome = sitesById.get(obs.map.spawns[obs.side === 'US' ? 'VDV' : 'US'].homeSite);
    const lost = new Set(obs.conquer.sectors.filter(s => s.contested || (s.owner !== obs.side && s.owner !== 'neutral')).map(s => s.site));
    const quiet = obs.map.sites
      .filter(s => s.vehiclePassable && s.role !== 'home' && !lost.has(s.id) && distanceM(home, s) < distanceM(enemyHome, s))
      .filter(s => !obs.visibleEnemies.some(e => distanceM(e, s) <= LZ_HOT_M))
      .sort((a, b) => distanceM(home, a) - distanceM(home, b));
    return quiet.length ? quiet[0].id : null;
  }

  // A gun reaches far: it stays where it was set down, and at home while there is no quiet place to go to.
  #gunStays(obs, u, sitesById, homeSite) {
    if (obs.mode !== 'conquer') return false;
    if (u.site !== homeSite || !this.#gunSite(obs, sitesById, homeSite)) return true;
    return this.#waited(obs, u) < TRACTOR_WAIT_S;
  }

  #hasTractor(obs) {
    return obs.ownUnits.some(x => TOWERS.has(x.type) && (!x.condition || x.condition.mobility));
  }

  #liftComing(obs, u, homeSite, sitesById) {
    if (obs.mode !== 'conquer' || u.site !== homeSite) return false;
    const home = sitesById.get(homeSite);
    const truck = obs.ownUnits.some(
      x => x.profile.canExtract && x.movingTo === homeSite && !(x.passengers && x.passengers.length) && x.profile.passengerCap >= u.assigned && distanceM(x, home) <= LIFT_NEAR_M
    );
    return truck && this.#waited(obs, u) < LIFT_WAIT_S;
  }

  #waited(obs, u) {
    if (!this.waitSince.has(u.id)) this.waitSince.set(u.id, obs.second);
    return obs.second - this.waitSince.get(u.id);
  }

  // 0 for places on our half of the map, growing towards the enemy's home (in 100 m steps).
  #frontCost(obs, sitesById, homeSite) {
    const ownHome = sitesById.get(homeSite);
    const enemyHome = sitesById.get(obs.map.spawns[obs.side === 'US' ? 'VDV' : 'US'].homeSite);
    return id => {
      const site = sitesById.get(id);
      if (!site || !ownHome || !enemyHome) return 0;
      return Math.max(0, Math.floor((distanceM(ownHome, site) - distanceM(enemyHome, site)) / 100));
    };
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
          const front = this.#frontCost(obs, sitesById, homeSite);
          // A cold landing zone: no enemy seen within LZ_HOT_M (a helicopter on the ground is an easy target).
          const hot = id => obs.visibleEnemies.some(e => e.kind !== 'air' && distanceM(e, sitesById.get(id)) <= LZ_HOT_M);
          const secLzs = obs.conquer.sectors
            .filter(s => s.owner !== obs.side && sitesById.get(s.site)?.landingEligible && !s.contested && !hot(s.site))
            .sort((a, b) => (assignedCounts.get(a.site) || 0) - (assignedCounts.get(b.site) || 0) || front(a.site) - front(b.site) || b.vpRate - a.vpRate || distanceM(u, sitesById.get(a.site)) - distanceM(u, sitesById.get(b.site)));
          if (secLzs.length) return secLzs[0].site;
        }
        if (obs.mode === 'extraction' && obs.extraction) {
          const freeObjs = obs.extraction.objectives.filter(o => o.status === 'on_ground');
          if (freeObjs.length) {
            // The squad is flown to the crate in the middle, the one both sides race for (the ones near our home are
            // the trucks' easy part), and set down at the nearest cold landing zone to it.
            const ownHome = sitesById.get(homeSite);
            const enemyHome = sitesById.get(obs.map.spawns[obs.side === 'US' ? 'VDV' : 'US'].homeSite);
            const middle = o => (ownHome && enemyHome ? Math.abs(distanceM(ownHome, sitesById.get(o.site)) - distanceM(enemyHome, sitesById.get(o.site))) : 0);
            const goal = sitesById.get(freeObjs.slice().sort((a, b) => middle(a) - middle(b))[0].site);
            const coldLz = s => !obs.visibleEnemies.some(e => e.kind !== 'air' && distanceM(e, s) <= LZ_HOT_M);
            const bestLz = lzs
              .filter(coldLz)
              .sort((a, b) => distanceM(a, goal) - distanceM(b, goal))[0];
            if (bestLz) return bestLz.id;
          }
        }
        // Otherwise the nearest cold landing zone (or home, if every one is hot).
        const cold = lzs.find(s => !obs.visibleEnemies.some(e => e.kind !== 'air' && distanceM(e, s) <= LZ_HOT_M));
        return cold ? cold.id : homeSite;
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

    // A loaded ground carrier takes its squad to the nearest free sector it can drive to (as the helicopters do).
    // A gun goes to a quiet place behind them; a weapon team, like any support unit, where the squads are (below).
    const riders = u.kind === 'vehicle' && u.passengers ? obs.ownUnits.filter(x => u.passengers.includes(x.id)) : [];
    if (riders.some(isGun)) {
      const quiet = this.#gunSite(obs, sitesById, homeSite);
      if (quiet) return quiet;
    }
    if (u.kind === 'vehicle' && u.passengers && u.passengers.length > 0 && !riders.some(x => x.kind === 'team') && obs.mode === 'conquer' && obs.conquer) {
      const front = this.#frontCost(obs, sitesById, homeSite);
      const free = obs.conquer.sectors
        .filter(s => s.owner !== obs.side && sitesById.get(s.site)?.vehiclePassable)
        .sort((a, b) => (assignedCounts.get(a.site) || 0) - (assignedCounts.get(b.site) || 0) || front(a.site) - front(b.site) || distanceM(u, sitesById.get(a.site)) - distanceM(u, sitesById.get(b.site)));
      if (free.length) return free[0].site;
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

      // The front: how much nearer the enemy's home a place lies than ours (an early dash to the enemy's doorstep
      // dies there). Support units (no capture) follow the squads into places already held or in dispute.
      const ownHome = sitesById.get(homeSite);
      const enemyHome = sitesById.get(obs.map.spawns[obs.side === 'US' ? 'VDV' : 'US'].homeSite);
      const squadsAt = new Map();
      for (const x of obs.ownUnits) {
        const loc = x.movingTo || x.site;
        if (loc && x.profile.canCapture) squadsAt.set(loc, (squadsAt.get(loc) || 0) + 1);
      }
      let best = null;
      for (const s of pool) {
        const site = sitesById.get(s.site);
        // Squads spread among squads (staff and support heading somewhere do not keep a squad away).
        const crowd = u.profile.canCapture ? squadsAt.get(s.site) || 0 : assignedCounts.get(s.site) || 0;
        let score = s.vpRate * 15 - Math.floor(distanceM(u, site) / 35) - crowd * 30;
        if (preferred.has(s.sectorFunction)) score += 20;
        if (s.contested) score += Math.floor(this.personality.aggression / 4);
        if (s.owner !== obs.side && u.profile.canCapture) score += 30;
        if (ownHome && enemyHome) score -= Math.max(0, Math.floor((distanceM(ownHome, site) - distanceM(enemyHome, site)) / 25));
        if (!u.profile.canCapture) {
          if (s.contested || s.owner === obs.side) score += 15;
          else if (!squadsAt.get(s.site)) score -= 40;
          score += Math.min(2, squadsAt.get(s.site) || 0) * 25 + crowd * 30;
        }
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
        // Escorts go first to the crates in the middle, which both sides can reach (troops there stop the enemy's
        // loading); the ones by our own home are the trucks' easy part.
        const ownHome = sitesById.get(homeSite);
        const enemyHome = sitesById.get(obs.map.spawns[obs.side === 'US' ? 'VDV' : 'US'].homeSite);
        const middle = s => (ownHome && enemyHome ? Math.floor(Math.abs(distanceM(ownHome, s) - distanceM(enemyHome, s)) / 200) : 0);
        const reachable = onGround
          .map(o => sitesById.get(o.site))
          .filter(s => s && (u.kind !== 'vehicle' || s.vehiclePassable))
          .sort((a, b) => middle(a) - middle(b) || Math.floor(distanceM(u, a) / 300) - Math.floor(distanceM(u, b) / 300) || (assignedCounts.get(a.id) || 0) - (assignedCounts.get(b.id) || 0));
        if (reachable.length) return reachable[0].id;
      }
    }

    return null;
  }
}

module.exports = { SharedAI };
