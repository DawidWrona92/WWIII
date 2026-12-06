# ALPENFRONT: 1985 — Domain Simulation Core (AW-19)

Isolated, zero-dependency domain model for the fictional 1985 Austrian second front (`alpenfront-domain`). Covers finite formations, individual personnel & identities, 50-card unit capability contracts, mobile C2 routing, scale economy, asymmetric logistics, abstract transport, equipment readiness, medical recovery, individual experience/crews, finite off-map support, Extraction & Conquer mode rules, and terrain-aware campaign/LAB maps inside a single `VersionedStore`.

## Quick start

Requires **Node.js 22+** (no package installation needed). Run from `simulation/`:

```sh
npm test          # Full domain & map regression suite (AW-02 through AW-19 + audit_fixes)
npm run test:smoke # Lifecycle & identity smoke probes
npm run build     # Compile scenario and domain manifests into generated* directories
```

## Layout

- `core/` — `VersionedStore`, `FormationLedger`, and optional domain modules (`personnel`, `command_domain`, `logistics_domain`, `transport_domain`, `equipment_domain`, `medical_domain`, `experience_domain`, `support_domain`, `extraction_domain`, `conquer_domain`, `person_identity*`, `transaction`).
- `design/` — Canonical scenario/catalogue JSONs, `unit-contract.js`, `map_contract.js`, campaign/LAB maps (`design/maps/waldpass.json`, `eisenbruck.json`, `lab-conquer.json`, `lab-extraction.json`), and manifest compilers (`compile1985.js`, `compile-aw08.js`..`compile-aw16.js`). `compile.js` (`npm run generate:aw04-reference`) is reference-only.
- `reference/v0.8/game-data.json` — Byte-identical frozen v0.8 baseline archive (not the active combat catalogue).
- `tests/` — Automated Node test suites (`formation.test.js` through `aw19.test.js`, `audit_fixes.test.js`) and smoke tests.

## Scope & status

- All 50 USA/USSR cards remain `combatReady: false` (domain accounting only; no combat physics, map geometry, AI, or multiplayer).
- Allied factions (`CSLA`, `ALPINE`) remain deferred per `design/faction-policy.json`.
- See `../docs/ROADMAP_STATUS.md` and `../docs/audits/` for per-stage audit reports and open integration gates.
