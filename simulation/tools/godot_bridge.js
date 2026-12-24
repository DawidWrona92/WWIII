'use strict';
// Godot bridge (integration stage I2): one match per process, one JSON request per line on stdin, one JSON reply per line
// on stdout. No network. Godot starts it with `node simulation/tools/godot_bridge.js` and never decides anything itself:
// MatchEngine settles every move, shot and loss, the doctrinal AI plays every side that is not the player's.
//
// Requests ({"id": n, "cmd": ..., ...}) and replies ({"id": n, "ok": true, ...} or {"id": n, "ok": false, "error": ...}):
//   hello                                  protocol, maps, AI profiles
//   start  {kind, side, map, mode, seed, scale, usProfile, vdvProfile, craters}
//          kind "single": `side` (US|VDV) is the player, the AI plays the other side;
//          kind "ai_vs_ai": both sides AI, as in Simulation Lab (lab/runner.js verify-replay builds the same match).
//          craters: [{x, y, radiusM}] already on the map; soldiers can use them as those of the match's own shells.
//   orders {orders: [...]}                 player's orders (MatchEngine.submitOrders), only in "single"
//   step   {count}                         up to `count` ticks (5 s each), returns every replay frame they produced
//   view                                   the current picture without stepping
//   hash                                   SHA-256 of the replay frames and telemetry (Simulation Lab's verify-replay)
//   quit
const readline = require('node:readline');
const { MatchEngine } = require('../engine/match_engine');
const { MAPS } = require('../engine/cli');
const { SharedAI } = require('../ai/ai_core');
const { USA_PROFILES } = require('../ai/profiles_usa');
const { VDV_PROFILES } = require('../ai/profiles_vdv');
const { hashCanonical } = require('../lab/stats');
const { distanceM } = require('../engine/terrain_los');

const PROTOCOL = 1;
const MAX_STEPS_PER_REQUEST = 2000;
let match = null;

function start(req) {
  const map = MAPS[req.map || 'waldpass'];
  if (!map) throw Error('Unknown map ' + req.map);
  const kind = req.kind === 'ai_vs_ai' ? 'ai_vs_ai' : 'single';
  const side = req.side === 'VDV' ? 'VDV' : 'US';
  const mode = req.mode || map.modes[0];
  if (!map.modes.includes(mode)) throw Error(`Map ${map.id} has no mode ${mode}`);
  const seed = Number(req.seed ?? 1985);
  const scale = req.scale || 'company';
  const stepSeconds = Math.max(1, Math.min(10, Number(req.stepSeconds ?? 5)));
  const engine = new MatchEngine({ map, mode, scale, seed, stepSeconds, recordReplay: true, craters: Array.isArray(req.craters) ? req.craters : [] });
  // The same AI construction as lab/runner.js verifyReplayDeterminism, so AI kontra AI reproduces its hash.
  const aiUS = kind === 'single' && side === 'US' ? null
    : new SharedAI({ side: 'US', profile: USA_PROFILES[req.usProfile] || USA_PROFILES.mixed, seed });
  const aiVDV = kind === 'single' && side === 'VDV' ? null
    : new SharedAI({ side: 'VDV', profile: VDV_PROFILES[req.vdvProfile] || VDV_PROFILES.mixed, seed });
  match = { engine, kind, side: kind === 'single' ? side : null, aiUS, aiVDV, mapId: map.id, mode, seed, scale, fallen: {} };
  return {
    match: { kind, side: match.side, map: map.id, mode, seed, scale, stepSeconds },
    map: { id: map.id, name: map.name, dimensions: map.dimensions, sites: map.sites, routes: map.routes },
    view: view()
  };
}

// What the screen may show: the player's side under fog of war, or the whole field for an AI match.
function view() {
  const { engine } = match;
  const frame = engine.replay[engine.replay.length - 1] || null;
  const finished = engine.isFinished();
  const out = { finished, result: finished ? summary(engine.result()) : null, frame };
  if (match.kind === 'single') out.observe = engine.observe(match.side);
  // Who fell in each shown unit, by place in its roster: [member, 'death'|'wound'] (bodies and casualties on the map).
  const shown = match.kind === 'single' ? [...out.observe.ownUnits, ...out.observe.visibleEnemies].map(u => u.id) : Object.keys(match.fallen);
  out.fallen = {};
  for (const id of shown) if (match.fallen[id]) out.fallen[id] = match.fallen[id];
  if (match.kind !== 'single') out.craters = engine.craters;
  if (match.kind !== 'single') out.smokeClouds = engine.smokeClouds.map(c => ({ x: c.x, y: c.y, radiusM: c.radiusM, expiresAt: c.expiresAt, side: c.side }));
  return out;
}

function summary(result) {
  const { telemetry, ...rest } = result;
  return rest;
}

function visibleIds(engine, side) {
  const obs = engine.observe(side);
  return new Set([...obs.ownUnits, ...obs.visibleEnemies].map(u => u.id));
}

function step(req) {
  const count = Math.max(1, Math.min(MAX_STEPS_PER_REQUEST, Number(req.count || 1)));
  const { engine } = match;
  const first = engine.replay.length;
  // What hits did in these steps (wounds and deaths of soldiers, hull hits, faults, wrecks), for the animations.
  const hits = [];
  for (let i = 0; i < count && !engine.isFinished(); i++) {
    const seenBefore = match.kind === 'single' ? visibleIds(engine, match.side) : null;
    engine.tick(match.aiUS, match.aiVDV);
    const second = engine.ledger.view().second;
    const seenAfter = match.kind === 'single' ? visibleIds(engine, match.side) : null;
    for (const h of engine.hitEvents) {
      if (h.kind === 'death' || h.kind === 'wound') (match.fallen[h.to] ||= []).push([h.member, h.kind]);
      if (match.kind !== 'single' || seenBefore.has(h.to) || seenAfter.has(h.to)) {
        hits.push({ ...h, second });
      }
    }
  }
  return { frames: engine.replay.slice(first), hits, view: view() };
}

// Line-of-sight probe for the player's cursor (I3e/I3f): the very rule the match spots and fires by
// (the visibility grid on maps that have one, smoke included). `to` is a point on the ground.
function los(req) {
  const { engine } = match;
  const from = req.from || {};
  const to = req.to || {};
  const nearest = point => engine.map.sites.reduce((best, s) =>
    (!best || distanceM(point, s) < distanceM(point, best) ? s : best), null);
  const fromPos = { x: from.x, y: from.y, elevationM: from.elevationM ?? nearest(from).elevationM };
  const toPos = { x: to.x, y: to.y, elevationM: to.elevationM ?? nearest(to).elevationM };
  const sight = engine.lineOfSight(fromPos, toPos, { observerAir: from.air === true, observerKind: from.kind || 'infantry' });
  return { visible: sight.visible, by: sight.by, distanceM: Math.round(distanceM(fromPos, toPos)) };
}

// Sight zones of one own unit (I3f), cell by cell; see MatchEngine.viewshed.
function viewshed(req) {
  const { engine } = match;
  const side = match.kind === 'single' ? match.side : (req.side || 'US');
  return engine.viewshed(side, req.unitId, req.at || null);
}

function handle(req) {
  switch (req.cmd) {
    case 'hello':
      return {
        protocol: PROTOCOL,
        node: process.version,
        maps: Object.values(MAPS).map(m => ({ id: m.id, name: m.name, modes: m.modes })),
        usProfiles: Object.keys(USA_PROFILES),
        vdvProfiles: Object.keys(VDV_PROFILES)
      };
    case 'start':
      return start(req);
  }
  if (!match) throw Error('No match: send start first');
  switch (req.cmd) {
    case 'orders':
      if (match.kind !== 'single') throw Error('Orders are only accepted in a single-player match');
      return { results: match.engine.submitOrders(match.side, req.orders || []), view: view() };
    case 'step':
      return step(req);
    case 'view':
      return { view: view() };
    case 'los':
      return los(req);
    case 'viewshed':
      return viewshed(req);
    case 'hash':
      return {
        frames: match.engine.replay.length,
        replaySha256: hashCanonical(match.engine.replay),
        telemetrySha256: hashCanonical(match.engine.telemetry)
      };
    default:
      throw Error('Unknown command ' + req.cmd);
  }
}

if (require.main === module) {
  const input = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
  input.on('line', line => {
    if (!line.trim()) return;
    let req = {};
    let reply;
    try {
      req = JSON.parse(line);
      if (req.cmd === 'quit') {
        process.stdout.write(JSON.stringify({ id: req.id ?? null, ok: true }) + '\n', () => process.exit(0));
        return;
      }
      reply = { id: req.id ?? null, ok: true, ...handle(req) };
    } catch (err) {
      reply = { id: req.id ?? null, ok: false, error: err.message };
    }
    process.stdout.write(JSON.stringify(reply) + '\n');
  });
  // When stdin closes the process ends by itself once stdout has drained (process.exit could cut a pipe write short).
  input.on('close', () => { process.exitCode = 0; });
}

module.exports = { handle };
