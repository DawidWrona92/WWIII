# AW-19 — mapy kontrolne LAB ALPENFRONT: 1985

Data: 2026-12-06. Status: symetryczne mapy kontroli technicznej `simulation/design/maps/lab-conquer.json` oraz `simulation/design/maps/lab-extraction.json` pod nowy model domenowy i testy neutralności `AW-25`.

## Kontrola symetrii
- **Wymiary:** 3000 m × 2000 m, `symmetricControl: true`.
- **Twarda weryfikacja 180° symetrii obrotowej w `validateMap()`:** każdy punkt `(x, y)` posiada dokładne odbicie `(widthM - x, heightM - y)` o identycznych parametrach `elevationM`, `radiusM`, `terrain`, `cover`, `concealment`, `vehiclePassable`, `landingEligible`, `fobEligible`, `blocksLos`, `vpRate` oraz identycznym odbiciu każdej krawędzi trasy (`distanceM`, `surface`, przejezdność).
- **Weryfikacja (`aw19.test.js`):** **4/4 PASS** — pełna symetria obu map, niezmienniczość wielozbiorów najkrótszych tras po `swapMapPositions()`, odrzucanie każdej wprowadzonej asymetrii (osłona, wysokość, `vpRate`, dystans trasy) oraz bindowanie do `FormationLedger` z blokadą błędnego trybu.
