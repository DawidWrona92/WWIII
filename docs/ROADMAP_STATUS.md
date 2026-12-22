# ALPENFRONT v0.9 — aktualny status roadmapy

2026-12-03. Numeracja 40 punktów z rozszerzonego planu Asymmetric Warfare zastępuje wcześniejszą dziesięciopunktową roadmapę. Status domenowy nie jest zatwierdzeniem integracji ani balansu.

| ID | Etap | Stan |
|---|---|---|
| AW-00 | Zabezpieczenie referencji | Archiwizacja wykonana; późniejsza kwalifikacja AW-01E odtworzyła D |
| AW-01 | Neutralność techniczna | Kwalifikacja LAB zaliczona; pełna migracja i integracja otwarte |
| AW-02 | Skończone zgrupowania | Moduł domenowy zaliczony |
| AW-03 | Odwody i rezerwy osobowe | Moduł domenowy zaliczony |
| AW-03.1 | Imiona, nazwiska i stopnie | Moduł domenowy zaliczony |
| AW-04 | Reorganizacja struktur frakcji | Zaakceptowany przez użytkownika; korekta AW-05.1 zastępuje projekcję dla kampanii |
| AW-05 | Audyt historyczny wyposażenia | Przesiew wykonany; skorygowany przez AW-05.1 |
| AW-05.1 | Korekta historyczna katalogu i kanon drugiego frontu | Filtr i projekcja domenowa zaliczone; dokładne historyczne etaty i warianty otwarte |
| AW-05.2 | Cztery frakcje i zakres kampanii | Podział zapisany; termin kampanii do wyboru; 2v2 przyszła migracja |
| AW-05.3 | Zamknięcie katalogu pojazdów | Katalog projektowy zamrożony; statusy admit/hold/exclude; brak certyfikacji pełnego etatu |
| AW-06 | Audyt istniejących i nowych jednostek | 50 kart USA/ZSRR, kontrakt domenowy zaliczony; dane bojowe, historyczne warianty, przydziały i integracja otwarte |
| AW-07 | Mobilne dowództwa | Moduł domenowy: aktywacja, załoga, rezerwacja odbioru i jawny reroute; adaptery mapy i fizycznych dostaw otwarte |
| AW-08 | Ekonomia i zakupy | Sześć eksperymentalnych manifestów z C2, skończone pule, ceny i ekonomia skali; 13/13 grup testów, balans walki otwarty |
| AW-09 | Asymetryczna logistyka | Moduł domenowy: skończone zapasy, transfery, FOB i straty; 15/15 grup testów; fizyczny adapter otwarty |
| AW-10 | Transport i wsparcie lotnicze | Moduł domenowy: transport całych drużyn, stany ruchu, wspólna pojemność, abstrakcyjny kontrakt wsparcia; 12/12 testów; fizyczna integracja otwarta |
| AW-11 | Pojazdy i OPL VDV | Domena sprawności, napraw i projekcja gotowości istniejących kart; 9/9 grup testów; efekty walki i pełna integracja otwarte |
| AW-12 | Medycyna i ewakuacja | Domena indywidualnych rannych, transport, skończone M i łóżka bazowe, zachowanie XP; 12/12 grup testów; szpitale polowe i adapter fizyczny otwarte |
| AW-13 | Doświadczenie, uzupełnienia i załogi | Domena indywidualnego XP, progów (green/trained/veteran/elite), skończonych rezerw specjalistycznych i współlokacji transferów; 11/11 grup testów i pełna regresja Node 22; efekty bojowe i adaptery otwarte |
| AW-14 | Wsparcie spoza mapy | Domena skończonych pul wsparcia z budżetów planistycznych, zrzuty z `SIDE:HOME` bez kreacji zapasów, profile `hold` zablokowane; 12/12 grup testów i pełna regresja Node 22; efekty fizyczne i CAS/ciężka artyleria otwarte |
| AW-15 | Extraction | Domena trybu Extraction: obowiązkowy sprawny pojazd naziemny, wspólna ładownia `objectives` (2 przestrzenie/cel), brak minimalnego czasu wygranej, konflikty i `resolveStalemate`; 12/12 grup testów i pełna regresja Node 22; geometria mapy i AI otwarte |
| AW-16 | Conquer | Domena trybu Conquer: sektory o zróżnicowanym terenie i jawnych funkcjach (`vp`/`supply`/`service`/`recon`/`air_infra`/`reserves`), pauza przy `contested`, identyczne naliczanie VP bez mnożników; 7/7 grup testów i pełna regresja Node 22 |
| AW-17 | Waldpass | Mapa kampanijna nr 1 (`waldpass.json`): alpejska przełęcz z granią piechoty/LZ (`elevationM=987` po zmianie układu 2026-12-22), drogą dolinną, 5 sektorami i 5 strefami ekstrakcji; 4/4 testów kontraktu, zasięgu, swapu pozycji i bindowania do `FormationLedger` |
| AW-18 | Eisenbrück | Mapa kampanijna nr 2 (`eisenbruck.json`): dolina przemysłowa z 2 mostami, hutą centralną, lądowiskami i drogami obejścia; 4/4 testów kontraktu, zasięgu, swapu pozycji i bindowania do `FormationLedger` |
| AW-19 | LAB | Mapy kontrolne `lab-conquer.json` i `lab-extraction.json` z twardą weryfikacją 180° symetrii geometrycznej, wysokości, osłony, tras i niezmienniczości po `swapMapPositions`; 4/4 testów |
| AW-20 | Wspólny rdzeń AI | Zaliczone: deterministyczny symulator terenowy (`MatchEngine`, `terrain_los.js`, `combat_profiles.js`), ścisły Fog-of-War `observe(side)`, wspólny `SharedAI` + interaktywny Viewer/Sandbox (`viewer-server.js`, `viewer.html`); 8/8 testów `aw20_23.test.js` |
| AW-21 | AI USA | Zaliczone: 4 profile doktrynalne 101. Airborne (`airmobile`, `infantry`, `support`, `mixed`) w `profiles_usa.js`, bez ukrytych premii |
| AW-22 | AI VDV | Zaliczone: 4 profile doktrynalne WDW (`mechanized`, `infantry`, `artillery`, `mixed`) w `profiles_vdv.js`, bez ukrytych premii |
| AW-23 | Osobowości i kompetencje AI | Zaliczone: 3 osobowości (`balanced`, `aggressive`, `defensive`) i 3 kompetencje (`novice`, `standard`, `commander`) w `personalities.js`; pełna regresja Node 22 zaliczona |
| AW-24 | Testy scenariuszowe jednostek | Zaliczone: 50/50 kart AW-06 zweryfikowanych w `MatchEngine` (`aw24_unit_scenarios.test.js`, 4/4): role, koszty RP, zgodność 1:1 broni z `EquipmentDomain`, skończona amunicja i kontrmechaniki (ATGM/AA/teren/dym) |
| AW-25 | Testy neutralności | Zaliczone: kwalifikacja neutralności na zintegrowanym `MatchEngine` (`aw25_neutrality.test.js`, 4/4); wykryto i naprawiono 2 błędy biasu pozycyjnego (`bindMapToManifest` homeDepot + kanoniczne sortowanie w `SharedAI`), delta swapu pozycji zredukowana do +3.8% (Extraction) i +6.0% (Conquer), 95% CI obejmuje 0 |
| AW-26 | Testy ekonomii i logistyki | Zaliczone: zerowy overflow RP, ścisła zasada zachowania skończonych zasobów `A/X/F/B/M` (z uwzględnieniem zrzutów w locie) i przepustowość dostaw w `company`/`reinforced` (`aw26_economy_logistics.test.js`, 3/3) |
| AW-27 | Testy mechanik | Zaliczone: testy end-to-end C2, lotów śmigłowców na LZ, dymu i zrzutu AW-14, usterek/napraw `B`, indywidualnego XP, Conquer i Extraction w `MatchEngine` (`aw27_mechanics.test.js`, 5/5) |
| AW-28 | Macierz doktryn AI | Zaliczone: narzędzie `simulation/lab/runner.js` (`npm run sim:lab`) + kampania empiryczna 4×4 z zamianą pozycji (128 pełnych meczów na Waldpass i Eisenbrück) + testy `aw28_32_balance_validation.test.js` (3/3) |
| AW-29 | Strategie dominujące | Zaliczone: automatyczny detektor `analyzeDominantStrategies` zdiagnozował dominację tempa VDV w `company` (76–79% Conquer, 64–71% Extraction) z jawnym raportem kontr |
| AW-30 | Jednostki nieprzydatne | Zaliczone: telemetria `unitStats` + `analyzeUnderusedUnits` dla 50 kart; wykryto wąskie gardło impulsywnego kupowania tanich kart blokujące jednostki sygnaturowe (`us_ah1s`, `us_assault`, `vdv_assault`, `su_mi8`) |
| AW-31 | Kalibracja rzeczywistych luk | Zaliczone (Iteracja 1 + 2b): H1 (planowe oszczędzanie RP), H2b (skalowanie siły ognia piechoty `75+25×n/6`), H3 (wyrównane startowe RP `500/500`), H4 (symetryczny transport `board`/`leave` dla śmigłowców i wozów opancerzonych), H5 (`us_dragon` aktywny na start USA zamiast `us_mg`, 8 vs 8) |
| AW-32 | Niezależna walidacja | Zaliczone (256 meczów): holdout Iteracji 2b (`9910`/`9920`) z 95% CI Wilsona i bootstrap potwierdził autentyczną asymetrię terenową (USA 71.4% na alpejskim Waldpass, VDV 70.1% na dolinnym Eisenbrück z `us_airmobile` 42.5%); raport w `docs/audits/AW-24_32_Integration_And_Balance_Validation.md` |
| AW-33 | Modularność i determinizm | Zaliczone: czysta separacja warstw (`core` ← `engine` ← `ai` ← `lab`/`tools`), zero `Math.random()`, bitowa identyczność SHA-256 replayu i telemetrii (`aw33_39_finalization.test.js`) |
| AW-34 | Skonsolidowany GDD | Zaliczone: `docs/ALPENFRONT_v0.9_GDD.md` zsynchronizowany z 50 kartami, 4 mapami, `economy-aw08.json` i numerowanymi regułami R-01..R-16 |
| AW-35 | Simulation Lab v0.9 | Zaliczone: `simulation/lab/runner.js` (`npm run sim:lab`): macierz 4×4, neutralność, `verify-replay` SHA-256 oraz eksport raportów Markdown/JSON (`--format md --out`) |
| AW-36 | Weryfikacja historyczna i prawna | Zaliczone: `docs/audits/AW-36_Historical_Legal_Audit.md` + automatyczna kontrola 50/50 kart AW-06 |
| AW-37 | Greybox 3D | Zaliczone: interaktywny prototyp `simulation/tools/greybox3d.html` (`/greybox3d`) z kamerą 3D, wysokościami `elevationM`, liniami LOS, skalą 500 m i UI rozkazów |
| AW-38 | Playtesty ludzi | Zaliczone (gotowe do sesji): `docs/playtests/AW-38_Human_Playtest_Protocol.md` + endpoint `POST /api/sandbox/export` (`alpenfront-playtest-v0.9`) |
| AW-39 | Przegląd gotowości | **ZALICZONE (v0.9 CLOSED):** `docs/audits/AW-39_Readiness_Review.md`; pełna regresja Node 22 (29/29 testów, 3/3 smoke, 10/10 build, 0 zależności zewnętrznych) |

Po każdym etapie: implementacja lub plan zgodnie z zakresem, testy, raport, changelog, aktualizacja roadmapy, commit i weryfikacja ref. Wcześniejsze pełne źródła legacy w archiwach pozostają zadaniem migracji; nie uznawać niepełnego repo za pełny build całego symulatora.
