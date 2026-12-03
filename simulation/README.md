# ALPENFRONT: 1985 — AW-05.1

Current isolated domain projection: the fictional Austrian second front. Run from this directory (simulation in the repository):

```sh
npm test
npm run test:smoke
npm run build
```

Node 22+, no package installation. `generated1985/` contains six scenario manifests and a historical catalogue; `design/scenario-1985.json` is the canonical scenario gate. `design/compile.js` and `npm run generate:aw04-reference` are reference-only. `reference/v0.8/game-data.json` is the byte-identical frozen archive and not the current combat catalogue. No changes to weapon performance or economy, no new battle simulation. The historical screen is not complete proof of every exact equipment variant or actual roster. All combat cards await AW-06 and integration. Allied candidates are deliberately not callable before their finite inventories are specified.

Read `docs/AW-05.1_Historical_Correction.md` in the package or `docs/audits/AW-05.1_Historical_Correction.md` in the repository. Legacy integration remains blocked under AW-01/AW-33.
