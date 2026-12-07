'use strict';
// Zero-dependency statistical utilities for AW-25, AW-28, AW-29, AW-30, and AW-32.
// Provides 95% Wilson score intervals, deterministic paired bootstrap confidence
// intervals, and point-share / paired-difference summaries.
const crypto = require('node:crypto');
const { PRNG } = require('../engine/prng');

function hashCanonical(obj) {
  return crypto.createHash('sha256').update(JSON.stringify(obj)).digest('hex');
}

function round4(x) {
  return Math.round(x * 10000) / 10000;
}

function wilsonInterval(successes, total, z = 1.96) {
  if (total <= 0) return { p: 0, low: 0, high: 1, n: 0 };
  const p = successes / total;
  const z2 = z * z;
  const denom = 1 + z2 / total;
  const center = (p + z2 / (2 * total)) / denom;
  const margin = (z / denom) * Math.sqrt((p * (1 - p)) / total + z2 / (4 * total * total));
  return {
    p: round4(p),
    low: round4(Math.max(0, center - margin)),
    high: round4(Math.min(1, center + margin)),
    n: total
  };
}

function mean(arr) {
  if (!arr.length) return 0;
  let sum = 0;
  for (const x of arr) sum += x;
  return sum / arr.length;
}

function bootstrapMeanCI(values, { iterations = 1000, seed = 2026 } = {}) {
  if (!values.length) return { mean: 0, low: 0, high: 0, n: 0 };
  const prng = new PRNG(seed);
  const n = values.length;
  const samples = new Array(iterations);
  for (let i = 0; i < iterations; i++) {
    let s = 0;
    for (let j = 0; j < n; j++) {
      s += values[prng.nextInt(0, n - 1)];
    }
    samples[i] = s / n;
  }
  samples.sort((a, b) => a - b);
  const loIdx = Math.floor(iterations * 0.025);
  const hiIdx = Math.min(iterations - 1, Math.floor(iterations * 0.975));
  return {
    mean: round4(mean(values)),
    low: round4(samples[loIdx]),
    high: round4(samples[hiIdx]),
    n
  };
}

function pointShare(usScore, vdvScore) {
  const total = usScore + vdvScore;
  if (total <= 0) return 0.5;
  return usScore / total;
}

function summarizeOutcomes(matches) {
  let usWins = 0;
  let vdvWins = 0;
  let draws = 0;
  const shares = [];
  for (const m of matches) {
    if (m.winner === 'US') usWins++;
    else if (m.winner === 'VDV') vdvWins++;
    else draws++;
    shares.push(pointShare(m.score.US, m.score.VDV));
  }
  const n = matches.length;
  // Half-point credit for draws in Wilson win-share
  const effectiveWins = usWins + 0.5 * draws;
  return {
    n,
    usWins,
    vdvWins,
    draws,
    usWinRateWilson: wilsonInterval(effectiveWins, n),
    usPointShareBootstrap: bootstrapMeanCI(shares, { iterations: 1000, seed: 1985 + n })
  };
}

function pairedDiffStats(pairs) {
  // Each pair: { normal: matchResult, swapped: matchResult }
  const pairMeanShares = [];
  const positionDeltas = [];
  for (const p of pairs) {
    const sNorm = pointShare(p.normal.score.US, p.normal.score.VDV);
    const sSwap = pointShare(p.swapped.score.US, p.swapped.score.VDV);
    pairMeanShares.push((sNorm + sSwap) / 2);
    positionDeltas.push(sNorm - sSwap);
  }
  return {
    pairs: pairs.length,
    combinedUsPointShareCI: bootstrapMeanCI(pairMeanShares, { iterations: 1000, seed: 3001 }),
    positionEffectDeltaCI: bootstrapMeanCI(positionDeltas, { iterations: 1000, seed: 3002 })
  };
}

module.exports = {
  round4,
  hashCanonical,
  wilsonInterval,
  mean,
  bootstrapMeanCI,
  pointShare,
  summarizeOutcomes,
  pairedDiffStats
};
