# AW-17 — mapa kampanijna Waldpass ALPENFRONT: 1985

Data: 2026-12-06. Status: definicja mapy terenowej (`simulation/design/maps/waldpass.json`) oraz wspólny walidator kontraktu map (`simulation/design/map_contract.js`) gotowe pod symulator terenowy i AI.

## Charakterystyka terenu i doktryn
- **Wymiary:** 3200 m × 2000 m (całkowitoliczbowe metry, wysokości `elevationM` 610–960 m).
- **Asymetria terenu (nie geometrii niesprawiedliwej):** północna grań `wp-north-ridge` (`elevationM: 960`, `vehiclePassable: false`, `landingEligible: true`, funkcja `recon`) faworyzuje aeromobilność 101st Airborne; droga dolinna przez `wp-pass-village` (`urban`, `vpRate: 4`) oraz `wp-east-depot` (`industrial`, `service`) i `wp-south-forest` (`forest`, `supply`) umożliwiają manewr zmechanizowany VDV.
- **Dostępność obu trybów:** wszystkie 5 sektorów osiągalne dla piechoty z obu baz; wszystkie 5 stref ekstrakcji osiągalne dla pojazdów naziemnych z obu baz; centralna przełęcz w zbliżonym dystansie drogowym (1460 m vs 1480 m).
- **Weryfikacja (`aw17.test.js`):** **4/4 PASS** — walidacja geometrii tras (`distanceM >= Euclidean`), przejezdność, inwolucja `swapMapPositions()` oraz bindowanie do `FormationLedger` dla `conquer` i `extraction`.
