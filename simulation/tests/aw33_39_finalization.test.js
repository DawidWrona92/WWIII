'use strict';
// AW-33..AW-39: Finalization, Modularity, Determinism, GDD Sync, Simulation Lab v0.9,
// Historical/Legal Audit, Greybox 3D, Human Playtest Export, and v0.9 Readiness Gate.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { cards } = require('../design/unit-catalog-aw06.json');
const labExtraction = require('../design/maps/lab-extraction.json');
const { verifyReplayDeterminism, runDoctrineMatrix, analyzeDominantStrategies, analyzeUnderusedUnits, formatMarkdownReport } = require('../lab/runner');
const { server: viewerServer } = require('../tools/viewer-server');

const ROOT = path.resolve(__dirname, '..', '..');
const SIM = path.resolve(__dirname, '..');

const tests = [];
function test(label, fn) {
  tests.push({ label, fn });
}

function readJsFiles(dir) {
  return fs
    .readdirSync(dir)
    .filter(f => f.endsWith('.js'))
    .map(f => ({ file: f, content: fs.readFileSync(path.join(dir, f), 'utf8') }));
}

test('AW-33.1: zero Math.random() calls in core/, engine/, ai/, and lab/', () => {
  for (const sub of ['core', 'engine', 'ai', 'lab']) {
    for (const { file, content } of readJsFiles(path.join(SIM, sub))) {
      assert.equal(content.includes('Math.random'), false, `Non-deterministic Math.random() found in ${sub}/${file}`);
    }
  }
});

test('AW-33.2: strict module layering (core does not import engine/ai/lab/tools; engine does not import ai/lab/tools)', () => {
  for (const { file, content } of readJsFiles(path.join(SIM, 'core'))) {
    assert.equal(/\.\.\/(engine|ai|lab|tools)\//.test(content), false, `Upward dependency in core/${file}`);
  }
  for (const { file, content } of readJsFiles(path.join(SIM, 'engine'))) {
    if (file === 'cli.js') continue; // CLI entrypoint wires engine + ai
    assert.equal(/\.\.\/(ai|lab|tools)\//.test(content), false, `Upward dependency in engine/${file}`);
  }
});

test('AW-33.3: bit-exact SHA-256 replay and telemetry determinism verified', () => {
  const rep = verifyReplayDeterminism({
    map: labExtraction,
    mode: 'extraction',
    scale: 'company',
    seed: 3303
  });
  assert.equal(rep.deterministic, true);
  assert.ok(rep.frames > 10);
  assert.equal(rep.replaySha256.length, 64);
  assert.equal(rep.telemetrySha256.length, 64);
});

test('AW-34: consolidated GDD is present and synchronized with JSONs, 4 maps, and R-01..R-16', () => {
  const gdd = fs.readFileSync(path.join(ROOT, 'docs', 'ALPENFRONT_v0.9_GDD.md'), 'utf8');
  for (const needle of ['waldpass.json', 'eisenbruck.json', 'lab-conquer.json', 'lab-extraction.json', '500 / 500 RP', 'us_dragon', 'R-01', 'R-16']) {
    assert.ok(gdd.includes(needle), `Consolidated GDD missing expected reference: ${needle}`);
  }
});

test('AW-35: Simulation Lab v0.9 generates structured Markdown reports with Wilson & Bootstrap CIs', () => {
  const matrix = runDoctrineMatrix({ map: labExtraction, mode: 'extraction', scale: 'company', seeds: [3501], swapPositions: false });
  const dom = analyzeDominantStrategies(matrix);
  const units = analyzeUnderusedUnits(matrix);
  const md = formatMarkdownReport(matrix, dom, units);
  assert.ok(md.includes('# ALPENFRONT Simulation Lab v0.9 Report'));
  assert.ok(md.includes('Wilson 95% CI'));
  assert.ok(md.includes('Bootstrap 95% CI'));
  assert.ok(md.includes('## 4x4 Doctrine Matrix'));
});

test('AW-36: all 50 AW-06 cards pass historical/legal hygiene audit and AW-36 report exists', () => {
  assert.equal(cards.length, 50);
  for (const c of cards) {
    assert.ok(['USA', 'USSR'].includes(c.faction), `Unexpected faction ${c.faction} on ${c.id}`);
    assert.ok(['historical', 'design', 'attached'].includes(c.classification), `Unexpected classification ${c.classification} on ${c.id}`);
    assert.equal(/bmd2|bmd-2|\bm24\b/i.test(c.id + ' ' + c.label), false, `Excluded post-1985 item leaked: ${c.id}`);
  }
  assert.ok(fs.existsSync(path.join(ROOT, 'docs', 'audits', 'AW-36_Historical_Legal_Audit.md')));
});

test('AW-37 & AW-38: Greybox 3D route (/greybox3d) and Human Playtest Export (/api/sandbox/export) work end-to-end', async () => {
  await new Promise(resolve => viewerServer.listen(0, '127.0.0.1', resolve));
  const { port } = viewerServer.address();
  const base = `http://127.0.0.1:${port}`;
  try {
    const g3dRes = await fetch(`${base}/greybox3d`);
    assert.equal(g3dRes.status, 200);
    const html = await g3dRes.text();
    assert.ok(html.includes('Greybox 3D'));
    assert.ok(html.includes('elevationM'));

    const startRes = await fetch(`${base}/api/sandbox/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ map: 'waldpass', mode: 'conquer', scale: 'company', seed: 3738, humanSide: 'US' })
    });
    assert.equal(startRes.status, 200);
    const snap = await startRes.json();

    const expRes = await fetch(`${base}/api/sandbox/export`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        sessionId: snap.sessionId,
        ratings: { readability: 5, agency: 5, asymmetry: 5 },
        notes: 'Automated AW-38 export check'
      })
    });
    assert.equal(expRes.status, 200);
    const report = await expRes.json();
    assert.equal(report.schema, 'alpenfront-playtest-v0.9');
    assert.equal(report.mapId, 'waldpass');
    assert.equal(report.humanSide, 'US');
    assert.deepEqual(report.ratings, { readability: 5, agency: 5, asymmetry: 5 });
  } finally {
    await new Promise(resolve => viewerServer.close(resolve));
  }
});

test('AW-39: v0.9 readiness artifacts exist and package.json maintains zero external dependencies', () => {
  const pkg = JSON.parse(fs.readFileSync(path.join(SIM, 'package.json'), 'utf8'));
  assert.equal(pkg.version, '0.9.0');
  assert.equal(pkg.dependencies, undefined);
  assert.ok(fs.existsSync(path.join(ROOT, 'docs', 'playtests', 'AW-38_Human_Playtest_Protocol.md')));
  assert.ok(fs.existsSync(path.join(ROOT, 'docs', 'audits', 'AW-39_Readiness_Review.md')));
});

(async () => {
  let passed = 0;
  for (const t of tests) {
    await t.fn();
    passed++;
    console.log('PASS ' + t.label);
  }
  console.log(`\nALL ${passed} AW-33..AW-39 FINALIZATION TESTS PASSED`);
})().catch(err => {
  console.error(err);
  process.exit(1);
});
