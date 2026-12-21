'use strict';
// CLI runner for ALPENFRONT terrain-aware match simulator.
// Usage:
//   node engine/cli.js --map waldpass --mode conquer --scale company --seed 42 --us airmobile --vdv mechanized --replay out.json
const fs = require('node:fs');
const path = require('node:path');
const { MatchEngine } = require('./match_engine');
const { SharedAI } = require('../ai/ai_core');
const { USA_PROFILES } = require('../ai/profiles_usa');
const { VDV_PROFILES } = require('../ai/profiles_vdv');
const { PERSONALITIES, COMPETENCES } = require('../ai/personalities');

const MAPS = {
  waldpass: require('../design/maps/waldpass.json'),
  'waldpass-next': require('../design/maps/waldpass-next.json'),
  eisenbruck: require('../design/maps/eisenbruck.json'),
  'lab-conquer': require('../design/maps/lab-conquer.json'),
  'lab-extraction': require('../design/maps/lab-extraction.json')
};

function parseArgs(argv) {
  const out = {
    map: 'waldpass',
    mode: 'conquer',
    scale: 'company',
    seed: 42,
    us: 'mixed',
    vdv: 'mixed',
    personality: 'balanced',
    competence: 'standard',
    swap: false,
    replay: null
  };
  for (let i = 0; i < argv.length; i++) {
    const k = argv[i];
    if (k === '--swap') out.swap = true;
    else if (k.startsWith('--') && i + 1 < argv.length) {
      out[k.slice(2)] = argv[++i];
    }
  }
  out.seed = Number(out.seed);
  return out;
}

if (require.main === module) {
  const args = parseArgs(process.argv.slice(2));
  const map = MAPS[args.map];
  if (!map) {
    console.error('Unknown map:', args.map, 'Available:', Object.keys(MAPS).join(', '));
    process.exit(1);
  }
  const usProfile = USA_PROFILES[args.us];
  const vdvProfile = VDV_PROFILES[args.vdv];
  if (!usProfile || !vdvProfile) {
    console.error('Unknown profile. USA:', Object.keys(USA_PROFILES), 'VDV:', Object.keys(VDV_PROFILES));
    process.exit(1);
  }
  const personality = PERSONALITIES[args.personality] || PERSONALITIES.balanced;
  const competence = COMPETENCES[args.competence] || COMPETENCES.standard;

  const engine = new MatchEngine({
    map,
    mode: args.mode,
    scale: args.scale,
    seed: args.seed,
    swapPositions: args.swap,
    recordReplay: Boolean(args.replay)
  });
  const aiUS = new SharedAI({ side: 'US', profile: usProfile, personality, competence, seed: args.seed });
  const aiVDV = new SharedAI({ side: 'VDV', profile: vdvProfile, personality, competence, seed: args.seed });
  const res = engine.runMatch(aiUS, aiVDV);

  if (args.replay) {
    fs.writeFileSync(path.resolve(args.replay), JSON.stringify(res.replay, null, 2));
  }
  const { replay, ...summary } = res;
  console.log(JSON.stringify(summary, null, 2));
}

module.exports = { MAPS };
