'use strict';
const { compileSupport } = require('./compile-aw14');
const { FormationLedger } = require('../core/formation_ledger');
const policy = require('./extraction-aw15.json');

function compileExtraction(scale, mode = 'extraction', seed = 1985) {
  const result = compileSupport(scale, mode, seed);
  const m = JSON.parse(JSON.stringify(result.manifest));
  m.id = 'aw15-' + scale + '-' + mode;
  if (mode === 'extraction') {
    const cfg = policy.scales[scale];
    if (!cfg) throw Error('Unknown extraction scale ' + scale);
    m.extraction = {
      schema: 1,
      targetScore: cfg.targetScore,
      dropZones: { ...policy.dropZones },
      objectives: cfg.objectives.map(o => ({ ...o }))
    };
  }
  const l = new FormationLedger(m);
  return { ...result, manifest: m, extraction: l.extractionView(), combatReady: false };
}

module.exports = { compileExtraction };

if (require.main === module) {
  const fs = require('node:fs');
  const path = require('node:path');
  const out = process.argv[2] || path.join(__dirname, '../generatedAW15');
  fs.mkdirSync(out, { recursive: true });
  for (const scale of ['company', 'reinforced', 'battalion']) {
    for (const mode of ['conquer', 'extraction']) {
      fs.writeFileSync(
        path.join(out, scale + '-' + mode + '.json'),
        JSON.stringify(compileExtraction(scale, mode), null, 2) + '\n'
      );
    }
  }
}
