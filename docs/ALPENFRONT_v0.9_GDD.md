# ALPENFRONT: 1985 — Skonsolidowany GDD (v0.9 / AW-34)

Data: 2026-12-07  
Status: Zsynchronizowany z plikami JSON w `simulation/design/` oraz kodem rdzenia `simulation/core/` i `simulation/engine/`.

---

## 1. Wizja i filar asymetrii
**ALPENFRONT: 1985** to taktyczna gra wojenna osadzona w fikcyjnym konflikcie 1985 roku na alpejskim teatrze działań (Austria). Rdzeń v0.9 skupia się na asymetrycznym starciu 1v1:
- **USA — 101st Airborne Division (Air Assault):** wysoka mobilność śmigłowcowa (`us_uh60`, `us_ch47c`, `us_oh58a`, `us_ah1s`), liczniejsze 9-osobowe drużyny piechoty, organiczna sekcja PPK `us_dragon` (M47 Dragon) na starcie oraz zaopatrzenie powietrzne.
- **ZSRR — WDW (VDV, Wojska Powietrznodesantowe):** zrzucane lekkie wozy opancerzone (`su_bmd1`, `su_btrd`, `su_bmd1k`, `su_nona`), 6-osobowe tańsze drużyny piechoty, mobilna OPL (`vdv_aa`, `vdv_zu`) i zmechanizowane tempo w dolinach.
- **Frakcje sojusznicze (`CSLA`, `ALPINE`):** jawnie odłożone poza v0.9 (`simulation/design/faction-policy.json`).

---

## 2. Numerowane reguły rdzenia domenowego (`VersionedStore`)

- **R-01 (Skończone zgrupowania, AW-02):** Brak produkcji nieskończonych jednostek. Każda karta w manifeście ma skończoną pulę egzemplarzy; trwała utrata (`loss`) jest nieodwracalna.
- **R-02 (Indywidualny personel i tożsamość, AW-03 / AW-03.1):** Każdy żołnierz ma unikalne ID, deterministyczne imię, nazwisko, stopień, narodowość, kwalifikację i indywidualne XP. Brak kreacji ludzi w trakcie meczu.
- **R-03 (Katalog 50 kart, AW-05.1 – AW-06):** `simulation/design/unit-catalog-aw06.json` definiuje 50 zatwierdzonych kart (USA + ZSRR) z jawnymi akcjami (`engage`, `special`, `indirect`, `air_defense`, `capture`, `extract`, `load`, `unload`, `observe`, `command`, `repair`, `stabilize`, `deliver`).
- **R-04 (Mobilne C2, AW-07):** Wezwanie rezerw wymaga aktywnego, stacjonarnego węzła C2; utrata C2 nie usuwa jednostek już na polu, ale zamyka trasę dostaw do czasu ponownej aktywacji.
- **R-05 (Ekonomia skal, AW-08 + AW-31 H3/H5):** Źródło prawdy: `simulation/design/economy-aw08.json`.
  - `company`: 2100s (Conquer) / 1800s (Extraction), dochód `35 RP/min`, limit `900 RP`, start **`500 / 500 RP`**.
  - `reinforced`: 2700s / 2400s, dochód `65 RP/min`, limit `1500 RP`, start **`750 / 750 RP`**.
  - `battalion`: 3300s / 3000s, dochód `115 RP/min`, limit `2400 RP`, start **`1000 / 1000 RP`**.
  - Skład startowy USA w `company` zawiera historyczną sekcję `us_dragon` w miejsce `us_mg` (rezerwa `0s`; 8 vs 8).
- **R-06 (Skończona logistyka, AW-09):** 5 klas zasobów: `A` (amunicja), `X` (specjalna/PPK/OPL), `F` (paliwo), `B` (części naprawcze), `M` (medykamenty). Ścisła zasada zachowania: `magazyny + jednostki + ładunek + zrzuty w locie + zużyte + utracone === zasób początkowy`.
- **R-07 (Transport lądowy i powietrzny, AW-10 + AW-31 H4):** Ruch pobiera paliwo `F`; śmigłowce lądują wyłącznie na punktach `landingEligible`; rozkazy `board` / `leave` obsługują załadunek całych drużyn piechoty z kontrolą wspólnej pojemności.
- **R-08 (Sprawność sprzętu i naprawy, AW-11):** Trzy niezależne kanały (`mobility`, `operation`, `communication`); polowa naprawa wymaga współlokacji z jednostką `repair` i zużywa kredyty `B`.
- **R-09 (Medycyna i ewakuacja, AW-12):** Indywidualni ranni zachowują tożsamość i XP; stabilizacja zużywa `M`; brak darmowego leczenia.
- **R-10 (Doświadczenie, AW-13):** Progi `green (0)` → `trained (100)` → `veteran (300)` → `elite (600)`, limit `maxXp = 1000`, maksymalny pojedynczy `award = 50`.
- **R-11 (Wsparcie spoza mapy, AW-14):** Skończone pule `externalIndirect` (zasłona dymna blokująca naziemny LOS przez 40s) oraz `airSupply` (zrzuty pobierane atomowo z `SIDE:HOME`); profile `hold` (`us_air`, `vdv_air`, `us_heavy_art`, `vdv_heavy_art`) zablokowane.
- **R-12 (Tryb Extraction, AW-15):** Wyłącznie sprawny pojazd naziemny z akcją `extract` (`us_m35`, `su_gaz`, `su_btrd_supply`) może podnosić i dostarczać cele (2 jednostki pojemności/cel). Przy stracie nośnika cel spada na ziemię.
- **R-13 (Tryb Conquer, AW-16):** Przejęcie sektora wymaga piechoty z akcją `capture`; sektory `contested` pauzują VP; identyczne naliczanie VP bez mnożników frakcyjnych.
- **R-14 (Teren, LOS i skalowanie walki, AW-17 – AW-19 + AW-31 H2b):** Geometria całkowitoliczbowa w metrach (`map_contract.js`), okluzja `blocksLos` i chmur dymnych, przewaga wysokości `+90 m`, maskowanie `concealment`, prędkości nawierzchni (`road`/`bridge`/`dirt`/`offroad`/`mountain_trail`) oraz symetryczne skalowanie siły ognia piechoty względem aktywnej liczebności (`75 + 25 × assigned / 6`).
- **R-15 (Neutralne AI bez oszustw, AW-20 – AW-23):** Wspólny rdzeń `SharedAI` korzysta wyłącznie z `MatchEngine.observe(side)` (ścisły Fog-of-War, zero ukrytych informacji), 4 profile USA, 4 profile VDV, 3 osobowości i 3 poziomy kompetencji.
- **R-16 (Determinizm i powtarzalność, AW-33 / AW-35):** Deterministyczny PRNG Mulberry32, brak losowości `Math.random()`, identyczny hash SHA-256 klatek replayu i telemetrii dla tego samego seeda.

---

## 3. Mapy v0.9 (`simulation/design/maps/`)
| Mapa | Plik | Tryby | Charakterystyka |
|---|---|---|---|
| Waldpass | `waldpass.json` | Conquer, Extraction | Alpejska przełęcz, grań piechoty/LZ (`elevationM=960`), 5 sektorów |
| Eisenbrück | `eisenbruck.json` | Extraction, Conquer | Dolina przemysłowa, 2 mosty drogowe, huta centralna, szybkie trasy kołowe |
| LAB Conquer | `lab-conquer.json` | Conquer | Mapa kontrolna o twardej 180° symetrii lustrzanej |
| LAB Extraction | `lab-extraction.json` | Extraction | Mapa kontrolna o twardej 180° symetrii lustrzanej |

---

## 4. Narzędzia uruchomieniowe (`simulation/`)
- `npm test` — pełna regresja 29 zestawów testów (AW-02..AW-39 + `audit_fixes`).
- `npm run sim:match` — deterministyczny mecz CLI z zapisem replayu.
- `npm run sim:view` — lokalny serwer HTTP (`http://localhost:3085`): 2D Tactical Viewer & Sandbox (`/`) oraz Greybox 3D Prototype (`/greybox3d`).
- `npm run sim:lab` — Simulation Lab v0.9 (macierz 4×4, neutralność, weryfikacja SHA-256 replayu, raporty Markdown/JSON).

---

## 5. Kanon produkcyjny v1.0 (Kuźnia Animacji + Godot)

| Obszar | Zatwierdzona decyzja v1.0 |
|---|---|
| **Silnik i pipeline graficzny** | **Kuźnia Animacji + Godot** (frontend 3D, animacje jednostek i UI w Godot; logika rozliczeniowa zgodna 1:1 z referencyjnym rdzeniem v0.9). |
| **Termin kampanii i oprawa** | **Koniec września 1985** — jesienne Alpy (Austria), przed opadami zimowymi; historyczny stopień USA **`SP4`** (przed przemianowaniem na `SPC` w październiku 1985). |
| **Zakres trybów v1.0** | **Pełne 1v1 USA (101st Airborne) vs ZSRR (VDV) — singleplayer + AI** (Conquer + Extraction, mapy Waldpass i Eisenbrück + kontrolne LAB). |
| **Zakres v1.1+ (poza v1.0)** | Multiplayer sieciowy (oparty o deterministyczne rozkazy `submitOrders`) oraz frakcje sojusznicze (`CSLA`, `ALPINE`) i tryb 2v2 (`faction-policy.json`). |
| **Pojemność desantu `su_bmd1`** | Zachowano historyczne **4 miejsca desantu** (zespoły zwiadu/KM/PPK); pełna 6-osobowa drużyna `vdv_rifle` korzysta z `su_btrd` (10 miejsc). |

---

## 6. Kontrakt integracyjny API dla Godot (`MatchEngine` / `VersionedStore`)

Frontend w Godot komunikuje się z rdzeniem symulacji wyłącznie przez **dwa deterministyczne punkty styku** (identyczne dla gracza i AI):

### 6.1. Obserwacja Fog-of-War: `observe(side)`
Zwraca niemutowalną migawkę stanu widoczną wyłącznie dla `side` (`"US"` lub `"VDV"`):
- `second`, `duration`, `mode`, `side`, `map` (geometria całkowitoliczbowa w metrach, `elevationM`, `sites`, `routes`),
- `rp`, `rpCap`, `homeDepot`,
- `ownUnits[]` — pełny stan własnych jednostek: `id`, `type`, `kind`, `phase`, `site`, `x`, `y`, `elevationM`, `stock` (`A/X/F/B/M`), `cargo`, `occupancy`, `passengers[]`, `condition` (`mobility`/`operation`/`communication`), `readyActions[]`, `hullHp`, `maxHullHp`, `assigned`, `billets`, `tier`, `meanXp`, `movingTo`, `profile`,
- `ownReserve[]` — dostępne rezerwy (`id`, `type`, `cost`, `unlock`, `revision`),
- `visibleEnemies[]` — **wyłącznie** wykryte jednostki wroga (tylko publiczne pola wizualne: `id`, `side`, `type`, `kind`, `phase`, `site`, `x`, `y`, `elevationM`, `armorClass`; brak RP/zapasów/rezerw wroga),
- `smokeClouds[]`, `conquer`, `extraction`, `supportMissions[]` (tylko własne), `ownPatients[]` (tylko własne).

### 6.2. Rozkazy: `submitOrders(side, orders)`
Każdy rozkaz zwraca `{ ok: true }` lub `{ ok: false, reason }` bez częściowej mutacji stanu:

| `type` | Wymagane pola JSON | Opis domenowy |
|---|---|---|
| `call` | `unitId`, opcjonalnie `destination` | Wezwanie rezerwy przez aktywne C2 (pobór RP, rezerwacja kitu) |
| `move` | `unitId`, `targetSite` | Ruch lądowy po grafie tras lub lot śmigłowca na `landingEligible` |
| `board` | `carrierId`, `passengerId` | Załadunek stacjonarnej drużyny piechoty do śmigłowca/wozu |
| `leave` | `carrierId`, `passengerId` | Wyładunek pasażera na bieżącym `site` nośnika |
| `capture` | `unitId`, `sectorId` | Przejęcie sektora Conquer przez piechotę z akcją `capture` |
| `extract_pickup` | `carrierId`, `objectiveId` | Podjęcie celu Extraction przez uprawniony pojazd naziemny (`2` miejsca) |
| `extract_deliver` | `carrierId`, `objectiveId` | Dostarczenie celu do własnego `dropZone` |
| `smoke` | `callerId`, `targetSite` | Wezwanie zasłony dymnej AW-14 (`externalIndirect`, blokada LOS 40s) |
| `airdrop` | `callerId`, `targetSite`, `payload` | Zrzut zaopatrzenia AW-14 pobierany atomowo z `SIDE:HOME` |
| `repair` | `actorId`, `targetId`, `channel` | Naprawa kanału `mobility`/`operation`/`communication` za kredyty `B` |
| `resupply_home` | `unitId` | Uzupełnienie zapasów jednostki ze współlokowanego magazynu bazowego |

### 6.3. Weryfikacja zgodności portu w Godot
Niezależnie od tego, czy zespół uruchomi rdzeń JS jako lokalny proces/host (JSON/HTTP jak `viewer-server.js`), czy przeportuje logikę do C#/GDScript, **zestaw 29 testów (`npm test`) oraz `npm run sim:lab -- --cmd verify-replay` (hash SHA-256 klatek replayu)** stanowią oficjalne wektory zgodności v0.9.

