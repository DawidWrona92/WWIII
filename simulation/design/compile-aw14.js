'use strict';
const { compileExperience } = require('./compile-aw13');
const { FormationLedger } = require('../core/formation_ledger');
const policy = require('./support-aw14.json');
const scenario = require('./scenario-1985.json');

function compileSupport(scale, mode, seed = 1985) {
  // Verify AW-14 profiles strictly match scenario-1985 historical gates.
  for (const [id, p] of Object.entries(policy.profiles)) {
    const gate = scenario.support[id]?.[1];
    if (gate !== p.gate) throw Error('Support gate mismatch ' + id);
  }
  const result = compileExperience(scale, mode, seed);
  const m = JSON.parse(JSON.stringify(result.manifest));
  m.id = 'aw14-' + scale + '-' + mode;
  m.support = {
    schema: 1,
    dropCapacity: policy.dropCapacity,
    delaySeconds: { ...policy.delaySeconds },
    profiles: JSON.parse(JSON.stringify(policy.profiles)),
    budgets: JSON.parse(JSON.stringify(result.supportBudget))
  };
  const l = new FormationLedger(m);
  return {
    ...result,
    manifest: m,
    supportBudgetStatus: 'aw14_domain_only_held_profiles_blocked',
    support: l.supportView(),
    combatReady: false
  };
}

module.exports = { compileSupport };

if (require.main === module) {
  const fs = require('node:fs');
  const path = require('node:path');
  const out = process.argv[2] || path.join(__dirname, '../generatedAW14');
  fs.mkdirSync(out, { recursive: true });
  for (const scale of ['company', 'reinforced', 'battalion']) {
    for (const mode of ['conquer', 'extraction']) {
      fs.writeFileSync(
        path.join(out, scale + '-' + mode + '.json'),
        JSON.stringify(compileSupport(scale, mode), null, 2) + '\n'
      );
    }
  }
}
