# AW-15 — tryb Extraction ALPENFRONT: 1985

Data: 2026-12-06. Baza `7af95de` (AW-14 zweryfikowany na `main`). Status: opcjonalny moduł domenowy trybu Extraction w `VersionedStore`; brak geometrii mapy, fizyki ruchu i kalibracji balansu. Zachowano wszystkie 50 kart USA/ZSRR, ceny, przydziały, personel, logistykę, transport, sprzęt, medycynę, XP i wsparcie spoza mapy.

## Reguły ekstrakcji

`ExtractionDomain` korzysta z tego samego `VersionedStore` oraz współdzielonej pojemności `checkLoad()` (AW-06 / AW-09 / AW-10):

- **Obowiązkowy sprawny pojazd naziemny:** wyłącznie karty z `kind === 'vehicle'`, `capacity.objectives > 0` oraz akcją `extract` (`us_m35`, `su_gaz`, `su_btrd_supply`) mogą podnosić, przewozić i dostarczać cele (`INELIGIBLE_CARRIER` dla śmigłowców `us_uh60`/`us_ch47c`, piechoty i pozostałych pojazdów). Transport lotniczy nie obchodzi reguły ewakuacji celu.
- **Współdzielona ładownia i sprawność:** każdy cel zajmuje 2 jednostki wspólnej przestrzeni (`passengers + 2*wounded + cargo + 2*objectives <= space`, max 2 cele na nośnik). `TransportDomain.valid()` i `occupancy()` synchronizują `objectives` atomowo z `ExtractionDomain`. Awaria `operation` (AW-11) lub brak kwalifikowanej załogi blokuje `pickup` i `deliver`.
- **Brak sztucznej minimalnej godziny wygranej:** dostarczenie celu do własnego punktu zrzutu (`US:HOME` / `VDV:HOME`) punktuje natychmiast bez żadnej blokady czasowej i bez frakcyjnych mnożników punktów. Osiągnięcie `targetScore` (3/4/5 dla `company`/`reinforced`/`battalion`) natychmiast wyznacza zwycięzcę (`winner`) i zamraża dalsze operacje ekstrakcji (`EXTRACTION_ENDED`).
- **Utrata nośnika i konflikty ładunku:** wycofanie pojazdu z celem na pokładzie jest blokowane (`OBJECTIVES_ABOARD`). Zniszczenie pojazdu (`loss`) nie usuwa celu z gry — odkłada go z powrotem jako `on_ground` (w miejscu stacjonarnym albo wskazanym `delivery.objectiveSite` przy stracie w ruchu). Jednoczesne próby podniesienia tego samego celu w `batch()` rozstrzygane są atomowo przez rewizję (`STALE_EXTRACTION`), bez duplikacji celu.
- **Jednolita reguła obustronnej blokady (`resolveStalemate`):** gdy żadna ze stron nie posiada już żadnego zdolnego do użycia pojazdu ekstrakcyjnego (albo nie pozostały cele), `resolveStalemate` rozstrzyga wynik deterministycznie według bieżących punktów (`US`, `VDV` lub `DRAW`). Dopóki jakakolwiek strona może jeszcze punktować, odrzuca (`EXTRACTION_STILL_POSSIBLE`).

## API i integracja

Manifest trybu Extraction zawiera `extraction: { schema: 1, targetScore, dropZones, objectives }` (manifesty `conquer` zachowują opt-out `extractionView() === null`). Kompilator `compile-aw15.js` generuje 6 manifestów (3× `extraction` z `ExtractionDomain`, 3× `conquer` bez).
- `extractionView()` — projekcja hosta (`targetScore`, `dropZones`, `score`, `objectives`; `null` przy opt-out).
- `extractionEvent(side, id, revision, type, args)` — zaufane zdarzenia `pickup`, `drop`, `deliver`, `resolveStalemate` z wymogiem `confirmed: true`, `objectiveId`, `revision`, `event`; pełna obsługa w `FormationLedger.batch()`.
- Granice otwarte: geometria stref, czas załadunku celu na mapie, telemetria aktywności w przedziałach czasu i AI trybu Extraction (`AW-19`–`AW-28`).

## Weryfikacja

- `npm run test:aw15` — **12/12 grup PASS** w Node 22: kompilacja 3 skal `extraction` i opt-out `conquer`, natychmiastowe punktowanie bez minimalnego czasu wygranej, blokada śmigłowców i piechoty, konkurencja o wspólną przestrzeń ładowni z pasażerami, blokada po awarii `operation`, jawne `drop` i przejęcie przez drugą stronę, blokada `withdraw` i upuszczenie celu przy `loss`, atomowe rozstrzygnięcie konfliktu `pickup` w `batch()`, rozstrzygnięcie obustronnej blokady (`resolveStalemate`), strażniki potwierdzeń/współlokacji/dropzone/własności, przemienność `batch()`, odrzucanie błędnych manifestów i `MATCH_ENDED`.
- Pełna regresja Node 22: `npm test` (18/18 zestawów), `npm run test:smoke` (3/3), `npm run build` (9/9 kompilatorów) zaliczone.

AW-16 następny: tryb Conquer (sektory o zróżnicowanych funkcjach, punkty zwycięstwa bez mnożników frakcyjnych, koszt alternatywny).
