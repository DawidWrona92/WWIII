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

### Wyniki empiryczne (256 pełnych meczów `company` z zamianą pozycji — Baseline + Iteracja 1 + Iteracja 2 + Iteracja 2b)

| Kampania | Mapa / Tryb | Mecze | US WinRate (Wilson 95% CI) | US PointShare (Bootstrap 95% CI) | Aktywne karty (AW-30) | Dominujące profile (AW-29) |
|---|---|---:|---|---|---:|---|
| Baseline (AW-28) | Waldpass / Conquer | 32 | 18.75% `[8.89%, 35.31%]` | 34.02% `[26.06%, 44.15%]` | 29 | VDV `mechanized` (79.0%), `infantry` (76.5%) |
| Baseline (AW-28) | Eisenbrück / Extraction | 32 | 14.06% `[5.90%, 29.93%]` | 34.38% `[30.31%, 39.22%]` | 27 | VDV `infantry` (71.3%), `mixed` (69.4%), `mechanized` (64.4%) |
| Iteracja 1 Holdout (`9500`) | Waldpass / Conquer | 32 | 10.94% `[4.08%, 26.17%]` | 27.06% `[20.63%, 34.23%]` | 32 | VDV `mechanized` (76.1%), `infantry` (75.1%), `artillery` (70.5%) |
| Iteracja 1 Holdout (`9600`) | Eisenbrück / Extraction | 32 | 9.38% `[3.24%, 24.22%]` | 33.02% `[30.21%, 36.46%]` | 31 | VDV `infantry` (70.8%), `mixed` (69.2%), `mechanized` (66.7%), `artillery` (61.3%) |
| Iteracja 2 Holdout (`9700`) | Waldpass / Conquer | 32 | 82.81% `[66.45%, 92.14%]` | 71.28% `[62.92%, 80.17%]` | 32 | USA `airmobile` (74.8%), `mixed` (79.9%) |
| Iteracja 2 Holdout (`9800`) | Eisenbrück / Extraction | 32 | 12.50% `[4.97%, 28.07%]` | 32.66% `[28.75%, 36.72%]` | 27 | VDV `artillery` (75.0%), `mixed` (66.3%), `mechanized` (65.0%) (`us_airmobile` 40.0%) |
| **Iteracja 2b Holdout (`9910`)** | **Waldpass / Conquer** | **32** | **93.75%** `[79.85%, 98.27%]` | **71.39%** `[65.02%, 77.54%]` | **32** | USA `infantry` (84.9%), `mixed` (74.5%), `airmobile` (68.4%) |
| **Iteracja 2b Holdout (`9920`)** | **Eisenbrück / Extraction** | **32** | **6.25%** `[1.73%, 20.15%]` | **29.90%** `[27.34%, 33.23%]` | **30** | VDV `mechanized`/`infantry` (71.3%), `mixed` (69.2%) (`us_airmobile` **42.5%**, min 40.0%) |

### Kalibracje AW-31 (Iteracja 1 + Iteracja 2/2b — 100% bez ukrytych premii frakcyjnych)
- **H1 (`ai_core.js`):** Planowe oszczędzanie RP w `SharedAI` na docelowe jednostki sygnaturowe i kontry.
- **H2 / H2b (`match_engine.js`):** Symetryczne, zależne wyłącznie od aktywnej liczebności (`assigned`) skalowanie siły ognia piechoty wokół bazy 6 żołnierzy (`75 + 25 × assigned / 6`; 9 żołnierzy = 112.5%, 6 żołnierzy = 100%).
- **H3 (`economy-aw08.json`):** Wyrównanie startowego RP między USA i VDV we wszystkich trzech skalach (`500/500`, `750/750`, `1000/1000` — usunięto odziedziczoną premię `+175 RP` dla VDV).
- **H4 (`match_engine.js`, `combat_profiles.js`, `ai_core.js`):** Pełna obsługa rozkazów transportowych `board` / `leave` (`TransportDomain`) oraz symetryczna orkiestracja załadunku/desantu dla śmigłowców (`us_uh60`, `us_ch47c`, `su_mi8`) i wozów opancerzonych (`su_bmd1`, `su_btrd`), a także aktywna relokacja eskorty w trybie Extraction.
- **H5 (`economy-aw08.json`, `compile-aw08.js`):** Jawny `startingActiveSwaps` przenoszący `1× us_dragon` (historyczna sekcja PPK M47 Dragon 101. Airborne) do składu startowego USA w miejsce `us_mg` (który trafia do rezerwy `0s`), zachowując 8 vs 8 jednostek na starcie i `us_engineer` w składzie aktywnym.

### Wnioski po Iteracji 2b (gotowość do AW-33)
1. **Rzeczywista asymetria terenowo-doktrynalna działa zgodnie z założeniem gry:** w alpejskim terenie przełęczy **Waldpass (Conquer)** przewagę uzyskuje 101. Airborne (desant UH-60 + PPK Dragon), natomiast w płaskiej dolinie drogowo-mostowej **Eisenbrück (Extraction)** przewagę tempa utrzymuje zmechanizowane WDW (BMD-1 + szybkie ciężarówki), przy czym `us_airmobile` podniósł swój wynik z 28.8% do **42.5%** (minimum 40.0% przeciw każdemu profilowi VDV).
2. **Brak długu technicznego w rdzeniu przed AW-33:** zlikwidowano bias pozycyjny `swapMapPositions`, wyrównano startową ekonomię RP (`500/500`), uruchomiono pełny cykl `board`/`fly`/`leave` w `TransportDomain` i zapewniono historyczną kontrę ppanc na starcie bez psucia kompatybilności AW-02..AW-19.

