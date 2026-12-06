'use strict';
const { compileMedical } = require('./compile-aw12');
const { FormationLedger } = require('../core/formation_ledger');
const { DEFAULT_TIERS } = require('../core/experience_domain');

function compileExperience(scale, mode, seed = 1985) {
  const result = compileMedical(scale, mode, seed);
  const m = JSON.parse(JSON.stringify(result.manifest));
  m.id = 'aw13-' + scale + '-' + mode;
  m.experience = {
    schema: 1,
    maxXp: 1000,
    maxAward: 100,
    tiers: DEFAULT_TIERS.map(t => ({ ...t }))
  };
  const l = new FormationLedger(m);
  return { ...result, manifest: m, experience: l.experienceView(), combatReady: false };
}

module.exports = { compileExperience };

if (require.main === module) {
  const fs = require('node:fs');
  const path = require('node:path');
  const out = process.argv[2] || path.join(__dirname, '../generatedAW13');
  fs.mkdirSync(out, { recursive: true });
  for (const scale of ['company', 'reinforced', 'battalion']) {
    for (const mode of ['conquer', 'extraction']) {
      fs.writeFileSync(
        path.join(out, scale + '-' + mode + '.json'),
        JSON.stringify(compileExperience(scale, mode), null, 2) + '\n'
      );
    }
  }
}
