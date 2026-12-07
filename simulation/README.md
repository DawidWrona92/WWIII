# ALPENFRONT: 1985 — v0.9 Domain Core, Tactical Simulator, Lab & Greybox 3D

Isolated, zero-dependency domain model, deterministic terrain-aware match simulator, Fog-of-War AI suite, interactive 2D Tactical Viewer & Human-vs-AI Sandbox, Greybox 3D prototype, and Simulation Lab v0.9 for the fictional 1985 Austrian second front (`alpenfront-domain`).

## Quick start

Requires **Node.js 22+** (no package installation needed). Run from `simulation/`:

```sh
npm test           # Full 29-suite regression (AW-02..AW-39 + audit_fixes)
npm run test:smoke # Lifecycle & identity smoke probes
npm run build      # Compile scenario and domain manifests into generated* directories
npm run sim:match -- --map waldpass --mode conquer --scale company --seed 42 --us airmobile --vdv mechanized
npm run sim:view   # Start local server on http://localhost:3085 (2D Viewer '/' & Greybox 3D '/greybox3d')
npm run sim:lab -- --cmd matrix --map waldpass --mode conquer --scale company --seeds 2 --format md
npm run sim:lab -- --cmd verify-replay --map lab-extraction --mode extraction --base-seed 1985
```

## Layout

- `core/` — `VersionedStore`, `FormationLedger`, and 10 optional domain modules (`personnel`, `command_domain`, `logistics_domain`, `transport_domain`, `equipment_domain`, `medical_domain`, `experience_domain`, `support_domain`, `extraction_domain`, `conquer_domain`, `person_identity*`, `transaction`).
- `design/` — Canonical scenario/catalogue JSONs, `unit-contract.js`, `map_contract.js`, campaign/LAB maps (`design/maps/waldpass.json`, `eisenbruck.json`, `lab-conquer.json`, `lab-extraction.json`), and manifest compilers (`compile1985.js`, `compile-aw08.js`..`compile-aw16.js`).
- `engine/` — Deterministic terrain-aware match simulator (`prng.js`, `terrain_los.js`, `combat_profiles.js`, `match_engine.js`, `cli.js`).
- `ai/` — Cheat-free Fog-of-War AI core (`ai_core.js`), USA 101st profiles (`profiles_usa.js`), USSR VDV profiles (`profiles_vdv.js`), and personalities/competences (`personalities.js`).
- `lab/` — Simulation Lab v0.9 (`stats.js`: 95% Wilson CI, paired bootstrap CI, SHA-256 replay hashing; `runner.js`: neutrality, 4×4 doctrine matrix, dominant strategies, 50-card diagnostics, Markdown/JSON reports).
- `tools/` — Zero-dependency HTTP server (`viewer-server.js` with `/api/sandbox/export`), 2D Tactical Viewer & Sandbox (`viewer.html`), and Greybox 3D Prototype (`greybox3d.html` at `/greybox3d`).
- `reference/v0.8/game-data.json` — Byte-identical frozen v0.8 baseline archive (not the active combat catalogue).
- `tests/` — Automated Node test suites (`formation.test.js` through `aw33_39_finalization.test.js`, `audit_fixes.test.js`) and smoke tests.

## Documentation

- Consolidated GDD: `../docs/ALPENFRONT_v0.9_GDD.md`
- Human Playtest Protocol: `../docs/playtests/AW-38_Human_Playtest_Protocol.md`
- v0.9 Readiness Review: `../docs/audits/AW-39_Readiness_Review.md`
