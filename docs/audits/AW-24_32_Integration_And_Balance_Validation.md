# Audyt AW-24 – AW-32: Testy integracyjne i walidacja balansu

Data: 2026-12-07

## 1. Zestawy testów integracyjnych (AW-24 – AW-27)

- **AW-24 ([aw24_unit_scenarios.test.js](../../simulation/tests/aw24_unit_scenarios.test.js)) — 4/4 PASS:**
  - Wszystkie **50/50 kart AW-06** obecne w manifeście `battalion` z dodatnim kosztem RP, obsadą i jawną rolą bojową/wsparcia.
  - Zgodność 1:1 akcji broni w `combat_profiles.js` z kontraktem `EquipmentDomain` oraz skończone zapasy amunicji `A`/`X`.
  - Scenariusz bojowy na żywo w `MatchEngine`: ubytek skończonej amunicji `A` przy strzale, przewaga PPK (`us_tow`, `us_dragon`, `vdv_fagot`) w zasięgu i penetracji nad granatnikami piechoty, przewaga OPL (`us_aa`, `vdv_aa`) przeciw celom powietrznym.
  - Kontrmechaniki terenowe i dymne: blokada pojazdów na alpejskiej grani (`wp-north-ridge`), blokada LOS naziemnego przez chmurę dymną AW-14.

- **AW-25 ([aw25_neutrality.test.js](../../simulation/tests/aw25_neutrality.test.js)) — 4/4 PASS:**
  - Kwalifikacja neutralności technicznej wykryła **dwa realne błędy biasu pozycyjnego** (pierwotny delta zamiany pozycji na symetrycznej mapie `lab-conquer` wynosił `-47.35%`):
    1. `bindMapToManifest` w `map_contract.js` nie aktualizował `site` magazynu bazowego `home` na `map.spawns[side].homeSite` po `swapMapPositions()`.
    2. `SharedAI` iterował po sektorach w kolejności z tablicy `map.sites` zamiast w kanonicznej kolejności odległości, a śmigłowce mogły losować bazę przeciwnika jako LZ.
  - Po naprawie obu błędów sparowana delta pozycji spadła do **+0.0375** (`CI [-0.1125, +0.15]`) na `lab-extraction` oraz **+0.06** (`CI [-0.2523, +0.3176]`) na `lab-conquer` (oba 95% przedziały ufności bootstrap obejmują `0.00`).

- **AW-26 ([aw26_economy_logistics.test.js](../../simulation/tests/aw26_economy_logistics.test.js)) — 3/3 PASS:**
  - Zerowy `overflow` RP w obu trybach i skalach (`company`, `reinforced`), dodatnie wydatki RP i realny przepływ dostaw rezerw.
  - Ścisła zasada zachowania skończonych zasobów `A/X/F/B/M`: `magazyny + jednostki + ładunek + zrzuty w locie + zużyte + utracone === zasób początkowy`.

- **AW-27 ([aw27_mechanics.test.js](../../simulation/tests/aw27_mechanics.test.js)) — 5/5 PASS:**
  - Pełne testy end-to-end w `MatchEngine`: wezwanie i dostawa C2, lot śmigłowców wyłącznie na `landingEligible`, chmura dymna AW-14 i zrzut z `US:HOME`, uszkodzenie (`fault`) i polowa naprawa (`repair`) za kredyty `B`, przyznawanie indywidualnego XP i awans na `trained`, przejmowanie sektorów Conquer z naliczaniem VP oraz podjęcie i dostarczenie celu Extraction (`extract_pickup` / `extract_deliver`).

## 2. Narzędzie Simulation Lab i kampania empiryczna (AW-28 – AW-32)

Utworzono moduły [stats.js](../../simulation/lab/stats.js) (95% przedziały Wilsona, deterministyczny sparowany bootstrap 95% CI) oraz [runner.js](../../simulation/lab/runner.js) (`npm run sim:lab`) wraz z testem potoku [aw28_32_balance_validation.test.js](../../simulation/tests/aw28_32_balance_validation.test.js) (3/3 PASS).

### Wyniki empiryczne (128 pełnych meczów `company` z zamianą pozycji)

| Kampania | Mapa / Tryb | Mecze | US WinRate (Wilson 95% CI) | US PointShare (Bootstrap 95% CI) | Aktywne karty (AW-30) | Dominujące profile VDV (AW-29) |
|---|---|---:|---|---|---:|---|
| Baseline (AW-28) | Waldpass / Conquer | 32 | 18.75% `[8.89%, 35.31%]` | 34.02% `[26.06%, 44.15%]` | 29 | `mechanized` (79.0%), `infantry` (76.5%) |
| Baseline (AW-28) | Eisenbrück / Extraction | 32 | 14.06% `[5.90%, 29.93%]` | 34.38% `[30.31%, 39.22%]` | 27 | `infantry` (71.3%), `mixed` (69.4%), `mechanized` (64.4%) |
| Holdout (AW-32 po AW-31) | Waldpass / Conquer (`seed 9500`) | 32 | 10.94% `[4.08%, 26.17%]` | 27.06% `[20.63%, 34.23%]` | **32** (+3) | `mechanized` (76.1%), `infantry` (75.1%), `artillery` (70.5%) |
| Holdout (AW-32 po AW-31) | Eisenbrück / Extraction (`seed 9600`) | 32 | 9.38% `[3.24%, 24.22%]` | 33.02% `[30.21%, 36.46%]` | **31** (+4) | `infantry` (70.8%), `mixed` (69.2%), `mechanized` (66.7%), `artillery` (61.3%) |

### Kalibracja AW-31 (dwie hipotezy bez ukrytych premii frakcyjnych)
- **H1 (`ai_core.js`):** Planowe oszczędzanie RP w `SharedAI` na docelowe jednostki sygnaturowe i kontry (zamiast impulsywnego zakupu najtańszej karty co turę). Efekt: liczba aktywnie używanych kart wzrosła z 29→32 (Waldpass) i 27→31 (Eisenbrück), a udział punktów `us_airmobile` wzrósł z **25.2%→35.6%** (Waldpass) i **28.8%→37.5%** (Eisenbrück).
- **H2 (`match_engine.js`):** Symetryczne, zależne wyłącznie od aktywnej liczebności (`assigned`) skalowanie siły ognia piechoty wokół bazy 6 żołnierzy (9-osobowa drużyna USA = 122%, 6-osobowa VDV = 100%, straty realnie obniżają siłę ognia obu stron).

### Otwarte ustalenia balansowe po AW-32 (do świadomej decyzji projektowej przed v0.9)
Walidacja holdout (AW-32) ujawnia **uczciwie**, że w skali `company` VDV nadal utrzymuje przewagę tempa (~67–73% udziału punktów). Trzy konkretne przyczyny strukturalne zdiagnozowane z danych:
1. **Odziedziczona premia startowa `+175 RP` dla VDV** (`accounts: { US: 500, VDV: 675 }` z AW-08) przy jednoczesnym niższym koszcie drużyn VDV (`150 RP` vs `230 RP`).
2. **Asymetria składu startowego `company`:** VDV zaczyna z uzbrojonym, opancerzonym `su_bmd1` (`12 m/s`, `100 HP`), podczas gdy USA zaczyna z nieuzbrojonym `us_uh60` — a `SharedAI` nie orkiestruje jeszcze desantu śmigłowcowego (`board`/`disembark` piechoty na przednie LZ).
3. **Późny unlock `us_ah1s` (`465 RP @ 900s`):** w trybie `company` Extraction mecze kończą się w ~650s (zanim Cobra w ogóle się odblokuje).

Rozstrzygnięcie powyższych trzech dźwigni (np. wyrównanie `startRP` do `500/500`, dodanie orkiestracji desantu śmigłowcowego `board`/`disembark` w AI, ewentualna korekta czasu odblokowania `us_ah1s` w trybie Extraction) jest gotowe do przetestowania jednym poleceniem `npm run sim:lab`.
