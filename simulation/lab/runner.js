'use strict';
// Simulation Lab Runner & Analyzers for AW-25 (Neutrality), AW-28 (4x4 Doctrine Matrix),
// AW-29 (Dominant Strategies), AW-30 (Underused Units), and AW-32 (Holdout Validation).
const fs = require('node:fs');
const { cards } = require('../design/unit-catalog-aw06.json');
const { MatchEngine } = require('../engine/match_engine');
const { MAPS } = require('../engine/cli');
const { SharedAI } = require('../ai/ai_core');
const { USA_PROFILES } = require('../ai/profiles_usa');
const { VDV_PROFILES } = require('../ai/profiles_vdv');
const { PERSONALITIES, COMPETENCES } = require('../ai/personalities');
const { summarizeOutcomes, pairedDiffStats, hashCanonical, round4 } = require('./stats');

const CARD_BY_ID = new Map(cards.map(c => [c.id, c]));

function runSingleMatch({
  map,
  mode,
  scale = 'company',
  seed = 42,
  swapPositions = false,
  usProfile = 'mixed',
  vdvProfile = 'mixed',
  personality = 'balanced',
  competence = 'standard'
}) {
  const engine = new MatchEngine({
    map,
    mode,
    scale,
    seed,
    swapPositions,
    recordReplay: false
  });
  const aiUS = new SharedAI({
    side: 'US',
    profile: USA_PROFILES[usProfile] || USA_PROFILES.mixed,
    personality: PERSONALITIES[personality] || PERSONALITIES.balanced,
    competence: COMPETENCES[competence] || COMPETENCES.standard,
    seed
  });
  const aiVDV = new SharedAI({
    side: 'VDV',
    profile: VDV_PROFILES[vdvProfile] || VDV_PROFILES.mixed,
    personality: PERSONALITIES[personality] || PERSONALITIES.balanced,
    competence: COMPETENCES[competence] || COMPETENCES.standard,
    seed
  });
  const out = engine.runMatch(aiUS, aiVDV);
  return {
    mapId: out.mapId,
    mode: out.mode,
    scale: out.scale,
    seed,
    swapPositions,
    usProfile,
    vdvProfile,
    winner: out.winner,
    durationS: out.durationS,
    score: out.score,
    accounts: out.accounts,
    telemetry: out.telemetry
  };
}

// AW-25: Paired neutrality check (normal + swapped positions on symmetric control maps)
function runNeutralitySuite({ map, mode, scale = 'company', seeds = [101, 102, 103, 104], usProfile = 'mixed', vdvProfile = 'mixed' }) {
  const pairs = [];
  const all = [];
  for (const seed of seeds) {
    const normal = runSingleMatch({ map, mode, scale, seed, swapPositions: false, usProfile, vdvProfile });
    const swapped = runSingleMatch({ map, mode, scale, seed, swapPositions: true, usProfile, vdvProfile });
    pairs.push({ seed, normal, swapped });
    all.push(normal, swapped);
  }
  return {
    mapId: map.id,
    mode,
    scale,
    seeds,
    summary: summarizeOutcomes(all),
    paired: pairedDiffStats(pairs)
  };
}

// AW-28: 4x4 USA x VDV Doctrine Matrix with optional position swaps
function runDoctrineMatrix({
  map,
  mode,
  scale = 'company',
  seeds = [1001, 1002],
  swapPositions = true,
  personality = 'balanced',
  competence = 'standard'
}) {
  const usKeys = Object.keys(USA_PROFILES);
  const vdvKeys = Object.keys(VDV_PROFILES);
  const cells = {};
  const allMatches = [];
  const cardTotals = new Map();
  for (const c of cards) {
    cardTotals.set(c.id, {
      id: c.id,
      side: c.side,
      kind: c.kind,
      cost: c.cost ?? 0,
      unlock: c.unlock ?? 0,
      matchesPresent: 0,
      startedActive: 0,
      called: 0,
      shots: 0,
      hits: 0,
      lost: 0
    });
  }

  for (const us of usKeys) {
    cells[us] = {};
    for (const vdv of vdvKeys) {
      const cellMatches = [];
      for (const seed of seeds) {
        const swaps = swapPositions ? [false, true] : [false];
        for (const sw of swaps) {
          const m = runSingleMatch({ map, mode, scale, seed, swapPositions: sw, usProfile: us, vdvProfile: vdv, personality, competence });
          cellMatches.push(m);
          allMatches.push(m);
          for (const [cardId, st] of Object.entries(m.telemetry.unitStats || {})) {
            const agg = cardTotals.get(cardId);
            if (!agg) continue;
            agg.matchesPresent++;
            agg.startedActive += st.startedActive;
            agg.called += st.called;
            agg.shots += st.shots;
            agg.hits += st.hits;
            agg.lost += st.lost;
          }
        }
      }
      cells[us][vdv] = summarizeOutcomes(cellMatches);
    }
  }

  return {
    mapId: map.id,
    mode,
    scale,
    seeds,
    swapPositions,
    totalMatches: allMatches.length,
    overall: summarizeOutcomes(allMatches),
    cells,
    cardUsage: [...cardTotals.values()]
  };
}

// AW-29: Identify dominant strategies (profiles with no effective opposing counter)
function analyzeDominantStrategies(matrixReport, { dominanceThreshold = 0.65, counterThreshold = 0.45 } = {}) {
  const usKeys = Object.keys(matrixReport.cells);
  const vdvKeys = Object.keys(matrixReport.cells[usKeys[0]] || {});
  const usProfiles = [];
  const vdvProfiles = [];

  for (const us of usKeys) {
    const shares = vdvKeys.map(vdv => ({
      vs: vdv,
      usPointShare: matrixReport.cells[us][vdv].usPointShareBootstrap.mean,
      usWinRate: matrixReport.cells[us][vdv].usWinRateWilson.p
    }));
    const minShare = Math.min(...shares.map(s => s.usPointShare));
    const avgShare = round4(shares.reduce((a, b) => a + b.usPointShare, 0) / shares.length);
    const worstMatchup = shares.reduce((a, b) => (b.usPointShare < a.usPointShare ? b : a));
    const dominant = minShare >= dominanceThreshold || worstMatchup.usPointShare > 1 - counterThreshold;
    usProfiles.push({ profile: us, avgPointShare: avgShare, minPointShare: round4(minShare), bestCounter: worstMatchup.vs, dominant });
  }

  for (const vdv of vdvKeys) {
    const shares = usKeys.map(us => ({
      vs: us,
      vdvPointShare: round4(1 - matrixReport.cells[us][vdv].usPointShareBootstrap.mean),
      vdvWinRate: round4(1 - matrixReport.cells[us][vdv].usWinRateWilson.p)
    }));
    const minShare = Math.min(...shares.map(s => s.vdvPointShare));
    const avgShare = round4(shares.reduce((a, b) => a + b.vdvPointShare, 0) / shares.length);
    const worstMatchup = shares.reduce((a, b) => (b.vdvPointShare < a.vdvPointShare ? b : a));
    const dominant = minShare >= dominanceThreshold || worstMatchup.vdvPointShare > 1 - counterThreshold;
    vdvProfiles.push({ profile: vdv, avgPointShare: avgShare, minPointShare: round4(minShare), bestCounter: worstMatchup.vs, dominant });
  }

  return {
    mapId: matrixReport.mapId,
    mode: matrixReport.mode,
    usProfiles,
    vdvProfiles,
    dominantFound: [...usProfiles.filter(x => x.dominant), ...vdvProfiles.filter(x => x.dominant)]
  };
}

// AW-30: Identify zero/marginal-use cards and diagnose bottleneck cause
function analyzeUnderusedUnits(matrixReport) {
  const totalMatches = matrixReport.totalMatches || 1;
  const underused = [];
  const activeUsed = [];

  for (const u of matrixReport.cardUsage) {
    const card = CARD_BY_ID.get(u.id);
    const fielded = u.startedActive + u.called;
    const calledRate = round4(u.called / totalMatches);
    const fieldedRate = round4(fielded / totalMatches);

    let diagnosis = 'healthy';
    if (u.matchesPresent === 0) {
      diagnosis = 'not_in_scale_manifest';
    } else if (fielded === 0) {
      if (u.unlock >= 600) diagnosis = 'late_unlock_and_uncalled';
      else if (u.cost >= 300) diagnosis = 'high_cost_bottleneck';
      else diagnosis = 'low_ai_priority_weight';
    } else if (u.shots === 0 && card && card.actions.some(a => a.id === 'engage' || a.id === 'special')) {
      diagnosis = 'fielded_but_never_fired';
    }

    const row = {
      id: u.id,
      side: u.side,
      kind: u.kind,
      cost: u.cost,
      unlock: u.unlock,
      matchesPresent: u.matchesPresent,
      startedActive: u.startedActive,
      called: u.called,
      calledRate,
      fieldedRate,
      shots: u.shots,
      hits: u.hits,
      lost: u.lost,
      diagnosis
    };

    if (diagnosis !== 'healthy') underused.push(row);
    else activeUsed.push(row);
  }

  return {
    totalCards: matrixReport.cardUsage.length,
    healthyCount: activeUsed.length,
    underusedCount: underused.length,
    underused,
    topActive: activeUsed.sort((a, b) => b.called + b.shots - (a.called + a.shots)).slice(0, 12)
  };
}

// AW-33 / AW-35: Bit-exact SHA-256 replay determinism verification
function verifyReplayDeterminism({ map, mode, scale = 'company', seed = 1985, swapPositions = false, usProfile = 'mixed', vdvProfile = 'mixed' }) {
  const run = () => {
    const engine = new MatchEngine({ map, mode, scale, seed, swapPositions, recordReplay: true });
    const aiUS = new SharedAI({ side: 'US', profile: USA_PROFILES[usProfile] || USA_PROFILES.mixed, seed });
    const aiVDV = new SharedAI({ side: 'VDV', profile: VDV_PROFILES[vdvProfile] || VDV_PROFILES.mixed, seed });
    const out = engine.runMatch(aiUS, aiVDV);
    return {
      winner: out.winner,
      score: out.score,
      durationS: out.durationS,
      frames: out.replay.frames.length,
      replaySha256: hashCanonical(out.replay.frames),
      telemetrySha256: hashCanonical(out.telemetry)
    };
  };
  const a = run();
  const b = run();
  return {
    deterministic: a.replaySha256 === b.replaySha256 && a.telemetrySha256 === b.telemetrySha256,
    mapId: map.id,
    mode,
    scale,
    seed,
    frames: a.frames,
    replaySha256: a.replaySha256,
    telemetrySha256: a.telemetrySha256
  };
}

// AW-35: Format human-readable Markdown report from Simulation Lab matrix
function formatMarkdownReport(matrix, dominant, units) {
  const ov = matrix.overall;
  const lines = [
    `# ALPENFRONT Simulation Lab v0.9 Report`,
    ``,
    `- **Map:** \`${matrix.mapId}\` | **Mode:** \`${matrix.mode}\` | **Scale:** \`${matrix.scale}\` | **Matches:** ${matrix.totalMatches}`,
    `- **US WinRate (Wilson 95% CI):** ${(ov.usWinRateWilson.p * 100).toFixed(2)}% \`[${(ov.usWinRateWilson.low * 100).toFixed(2)}%, ${(ov.usWinRateWilson.high * 100).toFixed(2)}%]\``,
    `- **US PointShare (Bootstrap 95% CI):** ${(ov.usPointShareBootstrap.mean * 100).toFixed(2)}% \`[${(ov.usPointShareBootstrap.low * 100).toFixed(2)}%, ${(ov.usPointShareBootstrap.high * 100).toFixed(2)}%]\``,
    `- **Active Healthy Cards (AW-30):** ${units.healthyCount} / ${units.totalCards}`,
    ``,
    `## 4x4 Doctrine Matrix (US PointShare)`,
    ``,
    `| US \\ VDV | ${Object.keys(matrix.cells[Object.keys(matrix.cells)[0]]).join(' | ')} |`,
    `|---|${Object.keys(matrix.cells[Object.keys(matrix.cells)[0]]).map(() => '---:').join('|')}|`
  ];
  for (const [us, row] of Object.entries(matrix.cells)) {
    const vals = Object.values(row).map(c => (c.usPointShareBootstrap.mean * 100).toFixed(1) + '%');
    lines.push(`| ${us} | ${vals.join(' | ')} |`);
  }
  lines.push('', `## Dominant Strategies (AW-29): ${dominant.dominantFound.length}`);
  for (const d of dominant.dominantFound) {
    lines.push(`- \`${d.profile}\`: avg ${(d.avgPointShare * 100).toFixed(1)}%, min ${(d.minPointShare * 100).toFixed(1)}% (best counter: \`${d.bestCounter}\`)`);
  }
  return lines.join('\n') + '\n';
}

if (require.main === module) {
  const args = process.argv.slice(2);
  const get = (flag, def) => {
    const i = args.indexOf(flag);
    return i >= 0 && args[i + 1] ? args[i + 1] : def;
  };
  const cmd = get('--cmd', 'matrix');
  const mapId = get('--map', 'waldpass');
  const map = MAPS[mapId];
  if (!map) {
    console.error('Unknown map:', mapId);
    process.exit(1);
  }
  const mode = get('--mode', map.modes[0]);
  const scale = get('--scale', 'company');
  const count = Number(get('--seeds', 2));
  const baseSeed = Number(get('--base-seed', 1000));
  const format = get('--format', 'json');
  const outPath = get('--out', null);
  const seeds = Array.from({ length: count }, (_, i) => baseSeed + i);

  let outputText = '';
  if (cmd === 'verify-replay') {
    outputText = JSON.stringify(verifyReplayDeterminism({ map, mode, scale, seed: baseSeed }), null, 2);
  } else if (cmd === 'neutrality') {
    outputText = JSON.stringify(runNeutralitySuite({ map, mode, scale, seeds }), null, 2);
  } else {
    const matrix = runDoctrineMatrix({ map, mode, scale, seeds, swapPositions: true });
    const dominant = analyzeDominantStrategies(matrix);
    const units = analyzeUnderusedUnits(matrix);
    outputText =
      format === 'md'
        ? formatMarkdownReport(matrix, dominant, units)
        : JSON.stringify({ matrix: { ...matrix, cardUsage: undefined }, dominant, units }, null, 2);
  }

  if (outPath) {
    fs.writeFileSync(outPath, outputText, 'utf8');
    console.log('Wrote Simulation Lab report to ' + outPath);
  } else {
    console.log(outputText);
  }
}

module.exports = {
  runSingleMatch,
  runNeutralitySuite,
  runDoctrineMatrix,
  analyzeDominantStrategies,
  analyzeUnderusedUnits,
  verifyReplayDeterminism,
  formatMarkdownReport
};
