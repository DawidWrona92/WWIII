'use strict';
// Zero-dependency local HTTP server for ALPENFRONT Replay Viewer & Interactive Sandbox.
// Run: node simulation/tools/viewer-server.js (default http://localhost:3085)
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const { MatchEngine } = require('../engine/match_engine');
const { MAPS } = require('../engine/cli');
const { SharedAI } = require('../ai/ai_core');
const { USA_PROFILES } = require('../ai/profiles_usa');
const { VDV_PROFILES } = require('../ai/profiles_vdv');
const { PERSONALITIES, COMPETENCES } = require('../ai/personalities');

const PORT = Number(process.env.PORT || 3085);
const VIEWER_HTML = path.join(__dirname, 'viewer.html');
const GREYBOX3D_HTML = path.join(__dirname, 'greybox3d.html');
const sessions = new Map();
let nextSessionId = 1;

function readJson(req) {
  return new Promise((resolve, reject) => {
    let body = '';
    req.on('data', chunk => {
      body += chunk;
      if (body.length > 1024 * 1024) reject(Error('Payload too large'));
    });
    req.on('end', () => {
      try {
        resolve(body ? JSON.parse(body) : {});
      } catch (e) {
        reject(e);
      }
    });
    req.on('error', reject);
  });
}

function sendJson(res, status, data) {
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify(data));
}

function sandboxSnapshot(session) {
  const { engine, humanSide } = session;
  const obs = engine.observe(humanSide);
  const lastFrame = engine.replay[engine.replay.length - 1] || null;
  return {
    sessionId: session.id,
    humanSide,
    finished: engine.isFinished(),
    result: engine.isFinished() ? engine.result() : null,
    observe: obs,
    frame: lastFrame,
    map: engine.map,
    telemetry: engine.telemetry
  };
}

const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, 'http://localhost:' + PORT);

    if (req.method === 'GET' && url.pathname === '/') {
      const html = fs.readFileSync(VIEWER_HTML, 'utf8');
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      res.end(html);
      return;
    }

    if (req.method === 'GET' && url.pathname === '/greybox3d') {
      const html = fs.readFileSync(GREYBOX3D_HTML, 'utf8');
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      res.end(html);
      return;
    }

    if (req.method === 'GET' && url.pathname === '/api/meta') {
      sendJson(res, 200, {
        maps: Object.values(MAPS).map(m => ({ id: m.id, name: m.name, modes: m.modes })),
        usaProfiles: Object.keys(USA_PROFILES),
        vdvProfiles: Object.keys(VDV_PROFILES),
        personalities: Object.keys(PERSONALITIES),
        competences: Object.keys(COMPETENCES)
      });
      return;
    }

    if (req.method === 'POST' && url.pathname === '/api/run-match') {
      const body = await readJson(req);
      const map = MAPS[body.map || 'waldpass'];
      if (!map) return sendJson(res, 400, { error: 'Unknown map' });
      const mode = body.mode || map.modes[0];
      const scale = body.scale || 'company';
      const seed = Number(body.seed ?? 42);
      const personality = PERSONALITIES[body.personality] || PERSONALITIES.balanced;
      const competence = COMPETENCES[body.competence] || COMPETENCES.standard;
      const usProfile = USA_PROFILES[body.usProfile] || USA_PROFILES.mixed;
      const vdvProfile = VDV_PROFILES[body.vdvProfile] || VDV_PROFILES.mixed;

      const engine = new MatchEngine({
        map,
        mode,
        scale,
        seed,
        swapPositions: Boolean(body.swapPositions),
        recordReplay: true
      });
      const aiUS = new SharedAI({ side: 'US', profile: usProfile, personality, competence, seed });
      const aiVDV = new SharedAI({ side: 'VDV', profile: vdvProfile, personality, competence, seed });
      const out = engine.runMatch(aiUS, aiVDV);
      sendJson(res, 200, out);
      return;
    }

    if (req.method === 'POST' && url.pathname === '/api/sandbox/start') {
      const body = await readJson(req);
      const map = MAPS[body.map || 'waldpass'];
      if (!map) return sendJson(res, 400, { error: 'Unknown map' });
      const mode = body.mode || map.modes[0];
      const scale = body.scale || 'company';
      const seed = Number(body.seed ?? 42);
      const humanSide = body.humanSide === 'VDV' ? 'VDV' : 'US';
      const aiSide = humanSide === 'US' ? 'VDV' : 'US';
      const aiProfile =
        aiSide === 'US'
          ? USA_PROFILES[body.aiProfile] || USA_PROFILES.mixed
          : VDV_PROFILES[body.aiProfile] || VDV_PROFILES.mixed;
      const personality = PERSONALITIES[body.personality] || PERSONALITIES.balanced;
      const competence = COMPETENCES[body.competence] || COMPETENCES.standard;

      const engine = new MatchEngine({ map, mode, scale, seed, recordReplay: true });
      const ai = new SharedAI({ side: aiSide, profile: aiProfile, personality, competence, seed });
      const id = 'sb-' + nextSessionId++;
      const session = { id, engine, humanSide, aiSide, ai };
      sessions.set(id, session);
      sendJson(res, 200, sandboxSnapshot(session));
      return;
    }

    if (req.method === 'POST' && url.pathname === '/api/sandbox/order') {
      const body = await readJson(req);
      const session = sessions.get(body.sessionId);
      if (!session) return sendJson(res, 404, { error: 'Unknown session' });
      const results = session.engine.submitOrders(session.humanSide, body.orders || []);
      sendJson(res, 200, { results, ...sandboxSnapshot(session) });
      return;
    }

    if (req.method === 'POST' && url.pathname === '/api/sandbox/step') {
      const body = await readJson(req);
      const session = sessions.get(body.sessionId);
      if (!session) return sendJson(res, 404, { error: 'Unknown session' });
      const steps = Math.max(1, Math.min(20, Number(body.steps || 1)));
      for (let i = 0; i < steps && !session.engine.isFinished(); i++) {
        const obs = session.engine.observe(session.aiSide);
        const aiOrders = session.ai.decide(obs);
        if (aiOrders.length) session.engine.submitOrders(session.aiSide, aiOrders);
        session.engine.step();
      }
      sendJson(res, 200, sandboxSnapshot(session));
      return;
    }

    if (req.method === 'GET' && url.pathname === '/api/sandbox/unit') {
      const session = sessions.get(url.searchParams.get('sessionId'));
      const unitId = url.searchParams.get('unitId');
      if (!session) return sendJson(res, 404, { error: 'Unknown session' });
      const { engine } = session;
      const slots = new Set(engine.ledger.manifest().personnel.slots.filter(s => s.unit === unitId).map(s => s.id));
      const people = engine.ledger.personnel().filter(p => slots.has(p.slot));
      const expMap = new Map(engine.ledger.experienceView().people.map(e => [e.id, e]));
      const roster = people.map(p => ({
        id: p.id,
        name: p.firstName + ' ' + p.lastName,
        rank: p.rankLabel,
        status: p.status,
        xp: p.xp,
        tier: expMap.get(p.id)?.tier || 'green'
      }));
      sendJson(res, 200, { unitId, roster });
      return;
    }

    if (req.method === 'POST' && url.pathname === '/api/sandbox/export') {
      const body = await readJson(req);
      const session = sessions.get(body.sessionId);
      if (!session) return sendJson(res, 404, { error: 'Unknown session' });
      const { engine, humanSide, aiSide } = session;
      const obs = engine.observe(humanSide);
      sendJson(res, 200, {
        schema: 'alpenfront-playtest-v0.9',
        exportedAt: new Date().toISOString(),
        sessionId: session.id,
        mapId: engine.map.id,
        mode: engine.mode,
        scale: engine.scale,
        seed: engine.seed,
        humanSide,
        aiSide,
        durationS: obs.second,
        finished: engine.isFinished(),
        result: engine.result(),
        telemetry: engine.telemetry,
        ratings: body.ratings || null,
        notes: body.notes || ''
      });
      return;
    }

    sendJson(res, 404, { error: 'Not found' });
  } catch (err) {
    sendJson(res, 500, { error: err.message });
  }
});

if (require.main === module) {
  server.listen(PORT, () => {
    console.log('ALPENFRONT Tactical Viewer & Sandbox listening on http://localhost:' + PORT);
  });
}

module.exports = { server };
