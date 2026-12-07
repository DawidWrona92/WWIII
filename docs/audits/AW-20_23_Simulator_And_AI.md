# Audyt AW-20 – AW-23: Deterministyczny Symulator Terenowy, Rdzeń AI, Profile USA/VDV, Osobowości oraz Interaktywny Viewer/Sandbox

Data: 2026-12-07

## Zakres wdrożenia

### 1. Deterministyczny symulator terenowy (`simulation/engine/`)
- `prng.js`: 32-bitowy deterministyczny generator Mulberry32 (`chanceBps`, `nextInt`, `pick`).
- `terrain_los.js`: geometria całkowitoliczbowa w metrach, okluzja LOS przez obiekty `blocksLos` i chmury dymne AW-14, premia wysokości (+90 m ponad przeszkodą), maskowanie (`concealment`), mnożniki prędkości nawierzchni (`road`, `bridge`, `dirt`, `offroad`, `mountain_trail`) oraz wyznaczanie najkrótszych tras grafowych z rozróżnieniem `vehiclePassable` i `infantryPassable`.
- `combat_profiles.js`: jawne, audytowalne profile bojowe, mobilności i obserwacji wyprowadzone dla wszystkich 50 kart AW-06 bez ukrytych premii frakcyjnych.
- `match_engine.js`: `MatchEngine` spięty bezpośrednio z `FormationLedger` i `VersionedStore`. Zapewnia ścisłą obserwację Fog-of-War `observe(side)` (ekspozycja wyłącznie własnych jednostek, własnego RP, własnych misji wsparcia, własnych rannych i wyłącznie wykrytych jednostek przeciwnika), ujednolicone API rozkazów `submitOrders(side, orders)` (identyczne dla AI i człowieka), deterministyczny krok `step()`, zapis klatek replayu oraz pełną telemetrię.
- `cli.js`: narzędzie CLI (`npm run sim:match`) do uruchamiania meczów z wyborem mapy, trybu, skali, seeda, profili, osobowości, kompetencji, zamiany pozycji (`--swap`) i zapisu replayu.

### 2. Moduły AI (`simulation/ai/`)
- **AW-20 (`ai_core.js`):** `SharedAI` korzystający wyłącznie z `observe(side)` (zero ukrytej informacji), ze stałym budżetem rozkazów na turę, rozpraszaniem jednostek po sektorach, obsługą Conquer/Extraction, napraw polowych, zakupów rezerw i wsparcia spoza mapy (z weryfikacją `readyActions` z `EquipmentDomain`, co wyeliminowało odrzucane rozkazy `CALLER_UNAVAILABLE`).
- **AW-21 (`profiles_usa.js`):** 4 profile doktrynalne 101. Dywizji Powietrznodesantowej USA: `airmobile`, `infantry`, `support`, `mixed`.
- **AW-22 (`profiles_vdv.js`):** 4 profile doktrynalne WDW ZSRR: `mechanized`, `infantry`, `artillery`, `mixed`.
- **AW-23 (`personalities.js`):** 3 osobowości (`balanced`, `aggressive`, `defensive`) oraz 3 poziomy kompetencji (`novice`, `standard`, `commander`) modyfikujące kadencję, budżet rozkazów i dyscyplinę wsparcia bez ingerencji w legalność reguł.

### 3. Interaktywny Viewer i Sandbox (`simulation/tools/`)
- `viewer-server.js`: bez-zależnościowy lokalny serwer HTTP (`npm run sim:view`, domyślnie port `3085`) udostępniający API replayów AI-vs-AI oraz interaktywnej sesji Człowiek-vs-AI (`/api/meta`, `/api/run-match`, `/api/sandbox/*`).
- `viewer.html`: interfejs taktyczny 2D (HTML5 Canvas) z odtwarzaczem replayów (1x/4x/16x, oś czasu, przełącznik Fog-of-War, telemetria) oraz trybem Sandbox (wydawanie rozkazów ruchu, przejęcia, ekstrakcji, dymu, wezwania rezerw i podgląd imiennego składu żołnierzy).

## Weryfikacja
- `tests/aw20_23.test.js`: 8/8 testów zaliczonych (50/50 profili bojowych, geometria LOS/dym/teren, bitowa deterministyczność `MatchEngine`, ścisła izolacja Fog-of-War, pełne mecze Conquer na Waldpass i Extraction na Eisenbrück, wszystkie 4 profile USA i 4 profile VDV, osobowości i kompetencje AW-23, test integracyjny HTTP serwera `viewer-server.js`).
- Pełna regresja Node 22 (`npm test`, `npm run test:smoke`, `npm run build`).

## Otwarte zadania
- Kalibracja parametrów bojowych i testy macierzy doktryn pozostają zakresem etapów AW-24 – AW-31 (testy scenariuszowe jednostek, neutralność, ekonomia/logistyka, macierz doktryn i strategie dominujące).
