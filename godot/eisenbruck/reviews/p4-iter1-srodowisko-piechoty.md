# Prompt 4, Iteracja I — Funkcjonalne środowisko piechoty (Eisenbrück 1985)

Data: 2026-12-17 | Gałąź: `eisenbruck-3d` | Kontrakt: `simulation/design/maps/eisenbruck.json` (bez zmian balansu/sektorów)

## 1. Analiza istniejących mechanik symulacji (`terrain_los.js` & `eisenbruck.json`)
- **Rzeczywiście istniejące w `simulation/engine/terrain_los.js`:**
  - `cover` (0–100 → `terrainCoverPct = max(30, 100 - floor(cover * 0.6))`),
  - `concealment` (0–100 → redukcja zasięgu wykrycia `detectionRangeM` do 55%),
  - `blocksLos` (`true/false` na poziomie `sites`, z nadpisaniem przy przewadze wysokości ≥ 90 m),
  - klasy nawierzchni `SURFACE_SPEED_PCT`: `road` (100%), `bridge` (90%), `dirt` (75%), `offroad` (55%), `mountain_trail` (50%),
  - przechodniość/przejezdność (`infantryPassable`, `vehiclePassable`), `landingEligible`, `fobEligible`.
- **Ograniczenia obecnego `MatchEngine` v0.9 (udokumentowane jawnie jako dane przygotowawcze):**
  - Brak mechaniki garnizonowania pojedynczych budynków i wnętrz/pięter (symulacja ocenia `cover`/`concealment`/`blocksLos` na poziomie stanowisk `sites`). Dla wszystkich budynków wygenerowano w `world.json -> tactical.buildingRegistry` przygotowawcze punkty wejścia (`entryPoint`) i limity drużyn (`maxSquads`) bez symulowania nieistniejącej mechaniki.
  - Brak mechaniki ugrzęźnięcia pojazdów w błocie — zostanie przygotowana warstwa metadanych wilgotności w Iteracji II.

## 2. Niezależny rejestr właściwości obiektów (`eb_tactical.py -> ASSET_GAMEPLAY_REGISTRY`)
Rozdzielono niezależnie `coverClass`/`coverValue`, `concealmentValue`, `blocksLos`, `collision`, `vehiclePassable`, `infantryPassable` i `buildingRole`:
- **Twarda osłona (`hard`, 55–80):** budynki, wagony kolejowe (`blocksLos=true`), betonowe bloki `concrete_kerb`, kamienne murki, barykady (`blocksLos=false`).
- **Częściowa osłona (`partial`, 35):** pnie/drewno `fallenwood`, pojazdy cywilne, budynki gospodarcze.
- **Wyłącznie ukrycie przestrzenne (`concealment_only`, `coverValue=0`, `vehiclePassable=true`):** wysoka trawa (`35`), trzciny (`50`), paprocie (`30`), krzewy/jeżyny (`55`), samosiejki (`65`, `blocksLos=true`), żywopłoty (`45`). Małe zarośla nigdy nie tworzą sztucznej bariery dla pojazdów.
- **Elementy dekoracyjne (`decorative`, `coverValue=0`):** znaki drogowe, latarnie, słupki.

## 3. Roślinność 3D i naturalne osłony miejskie (reuse Waldpass `tactical_assets.py`)
- **93 kity GLB** (bez modyfikacji `godot/waldpass/`): zaimportowano 7 modeli z `waldpass/source/tactical_assets.py` (`grass_tall`, `reed_tall`, `fern_colony`, `bramble`, `sapling`, `concrete_kerb`, `fallenwood`), 4 indywidualne stany pojazdów (`evacuation`, `ditch`, `service`, `burnt`) oraz 4 rekwizyty incydentów (`fence_broken`, `sign_bent`, `spill_crate`, `luggage`).
- **1690 instancji przestrzennej roślinności ukrycia 3D** w 14 naturalnych pasach (nabrzeża rzeki Eisen, staw i podszyt Stadtparku z wolną polaną centralną, nasypy kolejowe i nieużytki przemysłowe Eisenwerk/Altes Werk, ogrody mieszkaniowe, obrzeża przy A9 i lasach). Renderowane przez `MultiMeshInstance3D` z `visibility_range_end` (280–620 m).
- **31 obiektów naturalnych osłon fizycznych** (betonowe bloki przy rampach i przyczółkach, składy drewna przy tartaku i parku, 4 unikalne sceny pojazdów poza światłem jezdni).
- Dodano flagę **`--no-tactical`** w `eisenbruck.gd` (wzorem Waldpass) do czystych porównań.

## 4. Wyniki weryfikacji i rendery (`reviews/`)
- **Audyt urbanistyki (`p4-iter1-audit.json`):** `totalIssues = 0`.
- **Godot 4.4.1 (`--audit` + `--capture`, OpenGL3/llvmpipe):** `AUDIT_OK`, 0 błędów skryptu/shaderów, czas ładowania **17,41 s** (1690 roślin 3D + 31 osłon + 1169 dressingu + 1086 budynków).
- **Symulacja:** `aw18.test.js` (**4/4 PASS**), `aw20_23.test.js` (**8/8 PASS**).
- **Regresja Waldpass:** brak zmian w `godot/waldpass/`.
- **Rendery i plansze PRZED/PO:**
  - `p4-iter1-porownanie-stadtpark.webp` — Stadtpark: trzciny wokół stawu, podszyt w zagajnikach, otwarty środek polany
  - `p4-iter1-porownanie-railyard.webp` — Railyard i Eisenwerk: nieużytki kolejowe, betonowe bloki, osłony przy wjeździe
  - `p4-iter1-11-tactical-riverbank.webp` — Nabrzeża rzeki Eisen z pasami trzcin i blokami przy Nordbrücke
  - `p4-iter1-12-tactical-railyard.webp` — Stacja towarowa: wagony jako twarda osłona + bloki betonowe na przedpolu

## 5. Słabe strony i plan na Iteracje II–IV Promptu 4
- **Iteracja II (Sieć komunikacyjna, mobilność, rzeka):** potrzebne jawne mapy klas nawierzchni (`road`, `bridge`, `dirt`, `offroad`, `mountain_trail`) i wilgotności, drogi gruntowe na obrzeżach, weryfikacja zgodności mostów i kosztów tras z `eisenbruck.json`.
- **Iteracja III (Spójność przestrzeni i synchronizacja 3D z kontraktem):** skrypt `contract_sync.py`, `environment_query.gd`, `route_network.gd`, generacja kompletu map warstw kontrolnych (osłona, ukrycie, LOS, nawierzchnie, przechodniość, kolizje, sektory, LZ) oraz audyt komórkowy 100% mapy.
- **Iteracja IV (Walidacja rozgrywki, neutralność i wydajność):** pełny `npm test`, deterministyczny replay, testy Simulation Lab z `swapMapPositions` (Conquer + Extraction na parach seedów), profilowanie FPS/draw calls w Godocie oraz sprawdzenie regresji Waldpass.
