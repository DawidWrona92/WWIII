# ALPENFRONT: 1985 — Domain Simulation Core, Tactical Simulator & Lab (AW-32)

Isolated, zero-dependency domain model, deterministic terrain-aware match simulator, Fog-of-War AI suite, interactive 2D Tactical Viewer & Human-vs-AI Sandbox, and statistical Simulation Lab for the fictional 1985 Austrian second front (`alpenfront-domain`).

## Quick start

Requires **Node.js 22+** (no package installation needed). Run from `simulation/`:

```sh
npm test           # Full domain, map, simulator, AI & balance validation suite (AW-02..AW-32 + audit_fixes)
npm run test:smoke # Lifecycle & identity smoke probes
npm run build      # Compile scenario and domain manifests into generated* directories
npm run sim:match -- --map waldpass --mode conquer --scale company --seed 42 --us airmobile --vdv mechanized
npm run sim:view   # Start local Tactical Replay Viewer & Human-vs-AI Sandbox on http://localhost:3085
npm run sim:lab -- --cmd matrix --map waldpass --mode conquer --scale company --seeds 2
```

## Layout

- `core/` — `VersionedStore`, `FormationLedger`, and optional domain modules (`personnel`, `command_domain`, `logistics_domain`, `transport_domain`, `equipment_domain`, `medical_domain`, `experience_domain`, `support_domain`, `extraction_domain`, `conquer_domain`, `person_identity*`, `transaction`).
- `design/` — Canonical scenario/catalogue JSONs, `unit-contract.js`, `map_contract.js`, campaign/LAB maps (`design/maps/waldpass.json`, `eisenbruck.json`, `lab-conquer.json`, `lab-extraction.json`), and manifest compilers (`compile1985.js`, `compile-aw08.js`..`compile-aw16.js`).
- `engine/` — Deterministic terrain-aware match simulator (`prng.js`, `terrain_los.js`, `combat_profiles.js`, `match_engine.js`, `cli.js`).
- `ai/` — Cheat-free Fog-of-War AI core (`ai_core.js`), USA 101st profiles (`profiles_usa.js`), USSR VDV profiles (`profiles_vdv.js`), and personalities/competences (`personalities.js`).
- `lab/` — Statistical helpers (`stats.js`: 95% Wilson CI, paired bootstrap CI) and batch Simulation Lab runner/analyzers (`runner.js`: neutrality, 4×4 doctrine matrix, dominant strategies, 50-card usage diagnostics).
- `tools/` — Zero-dependency HTTP server (`viewer-server.js`) and HTML5 Canvas tactical replay viewer & Human-vs-AI sandbox (`viewer.html`).
- `reference/v0.8/game-data.json` — Byte-identical frozen v0.8 baseline archive (not the active combat catalogue).
- `tests/` — Automated Node test suites (`formation.test.js` through `aw28_32_balance_validation.test.js`, `audit_fixes.test.js`) and smoke tests.

## Scope & status

- Combat profiles in `engine/combat_profiles.js` are initial auditable baseline profiles for simulation & AI testing; balance calibration and doctrine matrix verification are scheduled for AW-24 through AW-31.
- Allied factions (`CSLA`, `ALPINE`) remain deferred per `design/faction-policy.json`.
- See `../docs/ROADMAP_STATUS.md` and `../docs/audits/` for per-stage audit reports and open integration gates.
