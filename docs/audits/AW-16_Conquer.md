# AW-16 — tryb Conquer ALPENFRONT: 1985

Data: 2026-12-06. Baza `4a74996` (AW-15 zweryfikowany na `main`). Status: opcjonalny moduł domenowy trybu Conquer w `VersionedStore`; brak fizyki walki i kalibracji balansu.

## Reguły sektorów i punktacji

`ConquerDomain` współdzieli `VersionedStore` (włączany dla `conquer`, opt-out dla `extraction`):
- **Sektory o różnorodnym terenie i jawnych funkcjach:** tereny `{urban, open, forest, industrial, alpine_ridge, bridge}`, funkcje `{vp, supply, service, recon, air_infra, reserves}`. `conquerView().activeFunctions` zwraca aktywne (niezakwestionowane) funkcje per strona do wykorzystania przez przyszły symulator i AI.
- **Przejmowanie wyłącznie uprawnioną piechotą:** `capture` wymaga aktywnej, stacjonarnej jednostki własnej strony współlokowanej z sektorem i posiadającej gotową akcję `capture` (wg `LogisticsDomain.action()`). Pojazdy i śmigłowce bez akcji `capture` są odrzucane (`UNSUPPORTED`).
- **Stan `contested` i brak mnożników frakcyjnych:** zakwestionowany sektor pauzuje naliczanie VP i blokuje `capture` do czasu `clearContest`. `tick` co `tickIntervalSeconds = 10 s` nalicza identyczne `vpRate` dla US i VDV. Osiągnięcie `targetVp` (300/450/600) albo `finalize` po upływie `duration` wyznacza `winner` (`US`, `VDV` lub `DRAW`) i zamraża tryb (`CONQUER_ENDED`).

## Weryfikacja

- `npm run test:aw16` — **7/7 grup PASS** w Node 22: kompilacja 3 skal `conquer` i opt-out `extraction`, przejmowanie piechotą i blokada pojazdów, pauza `contested`, identyczne naliczanie VP i zamrożenie po zwycięstwie, `finalize` na końcu meczu, przemienność `batch()` oraz strażniki potwierdzeń/współlokacji/manifestu.
