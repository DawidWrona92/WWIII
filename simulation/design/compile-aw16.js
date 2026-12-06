'use strict';
const { compileExtraction } = require('./compile-aw15');
const { FormationLedger } = require('../core/formation_ledger');
const policy = require('./conquer-aw16.json');

function compileConquer(scale, mode = 'conquer', seed = 1985) {
  const result = compileExtraction(scale, mode, seed);
  const m = JSON.parse(JSON.stringify(result.manifest));
  m.id = 'aw16-' + scale + '-' + mode;
  if (mode === 'conquer') {
    const cfg = policy.scales[scale];
    if (!cfg) throw Error('Unknown conquer scale ' + scale);
    m.conquer = {
      schema: 1,
      targetVp: cfg.targetVp,
      tickIntervalSeconds: policy.tickIntervalSeconds,
      sectors: cfg.sectors.map(s => ({ ...s }))
    };
  }
  const l = new FormationLedger(m);
  return { ...result, manifest: m, conquer: l.conquerView(), combatReady: false };
}

module.exports = { compileConquer };

if (require.main === module) {
  const fs = require('node:fs');
  const path = require('node:path');
  const out = process.argv[2] || path.join(__dirname, '../generatedAW16');
  fs.mkdirSync(out, { recursive: true });
  for (const scale of ['company', 'reinforced', 'battalion']) {
    for (const mode of ['conquer', 'extraction']) {
      fs.writeFileSync(
        path.join(out, scale + '-' + mode + '.json'),
        JSON.stringify(compileConquer(scale, mode), null, 2) + '\n'
      );
    }
  }
}
