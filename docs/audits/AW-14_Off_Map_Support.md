# AW-14 — wsparcie spoza mapy ALPENFRONT: 1985

Data: 2026-12-06. Baza `e872075` (AW-13 zweryfikowany na `main`). Status: opcjonalny moduł domenowy w `VersionedStore`; bez symulacji efektów bojowych, bez kreacji darmowych zapasów i bez obchodzenia bramek historycznych AW-05.1. Zachowano wszystkie 50 kart USA/ZSRR, ceny, przydziały, personel, logistykę i ekonomię.

## Skończone pule i bramki historyczne

`SupportDomain` korzysta bezpośrednio z budżetów planistycznych `supportBudget` (AW-04 / AW-05.1 / AW-08) oraz bramek `scenario-1985.json`:

| Skala | USA (`air` / `airSupply` / `externalIndirect`) | ZSRR (`air` / `airSupply` / `externalIndirect`) |
|---|---:|---:|
| company | 2 (`hold`) / 2 / 1 | 1 (`hold`) / 1 / 1 |
| reinforced | 4 (`hold`) / 4 / 2 | 2 (`hold`) / 2 / 2 |
| battalion | 6 (`hold`) / 6 / 3 | 3 (`hold`) / 3 / 3 |

- **Profile dopuszczone (`gate: 'aw14'`):**
  - `us_drop` / `vdv_drop` (`airSupply`): zrzut zaopatrzenia z **istniejącego magazynu bazowego `SIDE:HOME`**. Ładunek (`A/X/F/B/M`, limit `dropCapacity = 12`) jest atomowo zdejmowany z `SIDE:HOME` w momencie `request` i pozostaje księgowany jako `inTransitStock` w inwariancie zachowania zasobów `LogisticsDomain.valid()` aż do `complete` (przekazanie do współlokowanego aktywnego FOB lub aktywnej stacjonarnej jednostki w granicach ich pojemności) albo `loss` (trwałe zaksięgowanie całego ładunku na koncie `lost` i utrata misji — brak zwrotu do bazy).
  - `us_smoke` / `vdv_smoke` (`externalIndirect`): abstrakcyjna salwa dymna ze skończonej puli, wymagająca gotowego, stacjonarnego obserwatora/dowództwa (`observe` lub `command` gotowe wg `LogisticsDomain.action()`). Brak fizycznej zasłony LOS.
- **Profile wstrzymane (`gate: 'hold'`):**
  - `us_air` (A-10A), `vdv_air` (Su-25), `us_heavy_art`, `vdv_heavy_art` pozostają jawnie zablokowane (`SUPPORT_HELD`) zgodnie z `scenario-1985.json`, dopóki historyczny donor i skończona dostępność nie zostaną rozstrzygnięte.
- **Opóźnienia robocze:** `airSupply = 15 s`, `externalIndirect = 10 s` (parametry eksperymentalne w `simulation/design/support-aw14.json`, nie kalibracja balansu).

## API i granice

Manifest opcjonalnie zawiera `support: { schema: 1, dropCapacity, delaySeconds, profiles, budgets }` (wymaga `logistics` i `transport`). Kompilator `compile-aw14.js` weryfikuje zgodność bramek ze `scenario-1985.json` i rozszerza manifesty AW-13.
- `supportView()` — projekcja hosta (`dropCapacity`, `delays`, `heldProfiles`, `summary`, `missions`; `null` przy opt-out).
- `supportEvent(side, id, revision, type, args)` — zaufane zdarzenia `request`, `complete`, `loss` z wymogiem `confirmed: true`, `missionId`, `revision`, `event`; obsługiwane także w `FormationLedger.batch()` z zachowaniem przemienności stron (`reverseSides`).
- Granice otwarte: fizyczna trajektoria lotu, przechwycenie OPL, rozrzut zrzutu, zasłona LOS dymu, odblokowanie profili `hold` (CAS / ciężka artyleria) oraz adaptery hosta.

## Weryfikacja

- `npm run test:aw14` — **12/12 grup PASS** w Node 22: sześć manifestów i bramki `hold`, blokada `SUPPORT_HELD`, atomowe pobieranie z `SIDE:HOME` i zachowanie zasobów w trakcie zrzutu do FOB oraz jednostki (z limitem pojemności), trwała strata ładunku i slotu przy `loss`, wyczerpanie skończonej puli dymu, walidacja gotowości obserwatora/dowództwa, granice ładunku i rewizja bazy, strażniki potwierdzeń/własności/rewizji, przemienność `batch()`, odrzucanie błędnych manifestów, opt-out legacy i zamrożenie po końcu meczu.
- Pełna regresja Node 22: `npm test` (17/17 zestawów), `npm run test:smoke` (3/3), `npm run build` (8/8 kompilatorów) zaliczone.

AW-15 następny: tryb Extraction (reguły celu ekstrakcji, obsługa `objectives` w transporcie/logistyce, konflikty ładunku, brak sztucznej blokady czasowej).
