# AW-18 — mapa kampanijna Eisenbrück ALPENFRONT: 1985

Data: 2026-12-06. Status: definicja mapy terenowej (`simulation/design/maps/eisenbruck.json`) zweryfikowana wspólnym kontraktem `map_contract.js`.

## Charakterystyka terenu i doktryn
- **Wymiary:** 3400 m × 2200 m (dolina rzeczna, wysokości `elevationM` 300–345 m).
- **Węzły taktyczne:** dwa mosty (`eb-north-bridge`, `eb-south-bridge` — `vehiclePassable: true`, brak lądowania i brak FOB), centralna huta `eb-steelworks` (`industrial`, `cover: 75`, `blocksLos: true`, równy dystans drogowy 1540 m z obu baz), węzeł kolejowy `eb-east-railyard` (`service`), zachodnie lądowisko `eb-west-helipad` (`air_infra`) oraz lasy/zabudowa na flankach.
- **Weryfikacja (`aw18.test.js`):** **4/4 PASS** — walidacja kontraktu, przejezdności, inwolucji `swapMapPositions()` oraz bindowania do `FormationLedger` w trybach `conquer` i `extraction`.
