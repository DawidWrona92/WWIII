# ALPENFRONT: 1985 — Domain Simulation Core (AW-15)

Isolated, zero-dependency domain model for the fictional 1985 Austrian second front (`alpenfront-domain`). Covers finite formations, individual personnel & identities, 50-card unit capability contracts, mobile C2 routing, scale economy, asymmetric logistics, abstract transport, equipment readiness, medical recovery, individual experience/crews, finite off-map support, and Extraction mode rules inside a single `VersionedStore`.

## Quick start

Requires **Node.js 22+** (no package installation needed). Run from `simulation/`:

```sh
npm test          # Full domain regression suite (AW-02 through AW-15 + audit_fixes)
npm run test:smoke # Lifecycle & identity smoke probes
npm run build     # Compile scenario and domain manifests into generated* directories
```

## Layout

- `core/` — `VersionedStore`, `FormationLedger`, and optional domain modules (`personnel`, `command_domain`, `logistics_domain`, `transport_domain`, `equipment_domain`, `medical_domain`, `experience_domain`, `support_domain`, `extraction_domain`, `person_identity*`, `transaction`).
- `design/` — Canonical scenario/catalogue JSONs (`scenario-1985.json`, `vehicle-catalog-1985.json`, `unit-catalog-aw06.json`, `economy-aw08.json`, `logistics-aw09.json`, `support-aw14.json`, `extraction-aw15.json`, `faction-policy.json`), capability contract (`unit-contract.js`), and manifest compilers (`compile1985.js`, `compile-aw08.js`..`compile-aw15.js`). `compile.js` (`npm run generate:aw04-reference`) is reference-only.
- `reference/v0.8/game-data.json` — Byte-identical frozen v0.8 baseline archive (not the active combat catalogue).
- `tests/` — Automated Node test suites (`formation.test.js` through `aw15.test.js`, `audit_fixes.test.js`) and smoke tests.

## Scope & status

- All 50 USA/USSR cards remain `combatReady: false` (domain accounting only; no combat physics, map geometry, AI, or multiplayer).
- Allied factions (`CSLA`, `ALPINE`) remain deferred per `design/faction-policy.json`.
- See `../docs/ROADMAP_STATUS.md` and `../docs/audits/` for per-stage audit reports and open integration gates.
