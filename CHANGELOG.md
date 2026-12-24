# Changelog ALPENFRONT

## Waldpass od nowa — 2026-12-22
- Stara mapa zastąpiona układem z generatora krajobrazu Kuźni (te same identyfikatory sektorów, nowe położenia, trasy, osłony i siatka widoczności). Źródła: `godot/waldpass/source/landscape.json` i `map.json`.
- Wieś ma chodniki (jednostki stoją na nich, nie w nich), przejścia ze znakami, latarnie, kosze, ławki i słupki. Las za granicą mapy to te same drzewa co wewnątrz.
- Jezdnie asfaltowe są siatką z ostrą krawędzią zamiast rozmytej tekstury, chodniki łączą się na rogach. Mapa gruntu była przesunięta względem dróg do 0,8 m; leży teraz dokładnie pod nimi.
- Drogi gruntowe, ścieżki, pobocza i dojazdy też są siatką: koleiny z trawą pośrodku, postrzępiony brzeg. Najbardziej strome ścieżki grzbietowe są wcięte w stok.
- Każda droga dokądś prowadzi: plac z ogrodzeniem i bramą w bazach, ogrodzone zagrody z pastwiskiem dla zwierząt, parkingi z zatokami i autami przy gospodzie, sklepie, domu gminnym, szkole, kościele i składzie, zawrotki na końcach uliczek, zamknięte ogrody za domami. Droga bazy kończy się na placu w jej środku, tam jest też punkt bazy.
- Dalekie gospodarstwa za granicą mapy to prawdziwe budynki zamiast brył.
- Wydajność: rekwizyty i drzewa w pulach idących za kamerą (`prop_field.gd`), tekstury domu na wspólnych kartach, okna domu w jednej siatce.
- Krawężniki nie falują, a domy na pochyłej ulicy mają podmurówkę do samego gruntu.
- Lądowiska śmigłowców są wyrównane.
- Krok od krajobrazu do gry (woda, maski, mosty, drogi, budynki, osłony i rekwizyty) liczy Kuźnia z reguł w `dressing.json`; gra ma o ok. 680 linii mniej kodu wypieku.
- Potoki leżą w korytach (wcześniej lustro wisiało do 0,7 m nad brzegiem, a przy lądowisku woda ginęła pod nasypem do 8 m), drzwi są przy gruncie, dojazdy do stodół omijają rogi domów, a ścieżki kończą się przy szałasach. Kilka domów i stodół stoi przez to w innym miejscu.
- Mosty obejmują całe koryto, a gra sadza płoty i mury według ich prawdziwej długości: skrócone kawałki nie mają już kolizji pełnej długości i nie wiszą na skarpach.
- Dolina jest podzielona jak prawdziwa: niwy i zagony ze wspólnymi miedzami, zboże, kukurydza, ziemniaki, rżysko, orka, łąki koszone, siano i pastwiska; na miedzach żywopłoty, rzędy drzew, murki i płoty. Rośliny stoją do 300 m od kamery, dalej barwa łanu jest w gruncie.
- Przy drogach rosną kępy krzewów, jeżyn i wysokich traw, w których kryje się piechota; siatka widoczności liczy je i wysokie uprawy jako ukrycie.
- Teren i układ policzone od nowa po poprawkach Kuźni: znikła dziura w polach i tarka na stokach, gospodarstwa, wieś i punkty stoją częściowo w innych miejscach. Strefy wschodniej polany, składu i polany na zachodnim stoku są tak ustawione, że obie strony mają równe drogi do swoich skrzyń i do wsi (`landscape.json`).
- Lądowisko szuka najrówniejszego miejsca przy drogach w promieniu punktu, a wieże obserwacyjne stają na gruncie, który je utrzyma.
- Test `i2_bridge` porównuje trasę najkrótszą i najszybszą dla piechoty, bo to jej wydaje rozkaz.
- Brama bazy jest dwuskrzydłowa i szeroka na 7 m: korytarz pojazdów (5 m) mieści się w niej cały.
- Nowy wygląd krajobrazu: niebo z chmurami, błękitna głębia dali, wrześniowe barwy, gęsta darń, cienie lasu do 320 m i pola ciągnące się za granicą mapy. Drzewa z bliska nie zmieniają już koloru.
- Efekty walki od nowa: smugacze, rakiety ze śladem dymu, wybuchy zależne od broni, zasłony dymne, płonące wraki i kurz za pojazdami. Dym lekko znosi wiatr; na zasady gry to nie wpływa.
- OH-58A Kiowa ma przebudowany kadłub, oszklenie i zużycie z gałęzi `graphics/visual-quality-performance`.
- Pociski haubic zostawiają leje: prawdziwe zagłębienia, w których i za których wałem kryje się piechota. Leje po ostrzale wsi działają tak samo. Moździerze zostawiają tylko osmalenie.
- Wybuch haubicy rozrywa płoty i murki, wyrywa chodnik, przewraca słupy i drzewa, odrzuca auta i niszczy rośliny. Zniszczony płot nie jest już osłoną oddziału.
- Żołnierze, których model nie ma animacji klękania lub kładzenia się, kładą się za osłoną zamiast stać.
- Ściany skalne mają ławice, spękania i darń zamiast pionowych smug, a korony drzew liście zamiast gładkich płatów.
- Cienie żywopłotów i łanów są prostsze: w zbliżeniu na pola 12,8 → 1,7 mln trójkątów.
- Po dolinie suną cienie chmur, a mapa Waldpass wczytuje się o około 40% szybciej.
- Drzewa i krzewy w Waldpass mają gałązki zamiast brył liści, w lesie rosną gęste zarośla i drzewa w każdym wieku. Murki są z polnych kamieni i sięgają klęczącemu do piersi. To sam obraz, ukrycie się nie zmienia. Kadr lasu kosztuje o połowę mniej trójkątów.
- Uprawy w Waldpass wyglądają jak zboże, kukurydza i ziemniaki, a razem z krzewami kosztują kilka razy mniej trójkątów. Skałki mają nową bryłę.
- `--selftest` prowadzi drugi odcinek trasy do bazy: po nowym wypieku dawny punkt leżał w zasięgu wroga i test zawisał.
- Łąki w Waldpass mają osiem gatunków roślin zamiast jednakowych źdźbeł.
- Woda w Waldpass płynie, pieni się na spadkach i odbija niebo, a głazy wyglądają jak skała.
- Wiatr porusza drzewami i uprawami, z dróg podnosi się kurz, nad wodą leży mgła, a trafione domy jeszcze dymią. Zasady gry bez zmian.
- Wieś w Waldpass wygląda na opuszczoną w pośpiechu po nawale artyleryjskiej: uszkodzone domy i drogi, leje, gruz, porzucone rzeczy. Zasady gry bez zmian.
- Nowy interfejs meczu: minimapa z rozkazami, panel rozkazów w kolumnach, czytelniejsze symbole jednostek, które się nie zasłaniają, i komunikaty o stratach. Lista skrótów rozwija się pod F1.
- AI nie zleca już zasłony dymnej, gdy jednostka przeładowuje dym (6–7 odrzuconych rozkazów na mecz → 0).

## v0.9 (AW-33 – AW-39: Finalizacja, narzędzia i playtesty) — 2026-12-07
- **AW-33 (Modularność i determinizm):** kanoniczny hash SHA-256 replayu i telemetrii (`hashCanonical`, `verifyReplayDeterminism`), automatyczna weryfikacja braku `Math.random()` i czystej separacji warstw (`core` ← `engine` ← `ai` ← `lab`/`tools`).
- **AW-34 (Skonsolidowany GDD):** `docs/ALPENFRONT_v0.9_GDD.md` zsynchronizowany z 50 kartami, 4 mapami, ekonomią `500/500 RP` i numerowanymi regułami R-01..R-16.
- **AW-35 (Simulation Lab v0.9):** rozszerzenie `simulation/lab/runner.js` (`npm run sim:lab`) o `--cmd verify-replay`, `--format md|json` (`formatMarkdownReport`) oraz `--out <plik>`.
- **AW-36 (Weryfikacja historyczna i prawna):** `docs/audits/AW-36_Historical_Legal_Audit.md` + automatyczna kontrola wszystkich 50 kart.
- **AW-37 (Greybox 3D):** interaktywny prototyp 3D bez zewnętrznych zależności (`simulation/tools/greybox3d.html`, serwowany na `/greybox3d`) z obrotową kamerą 3D, słupkami wysokości `elevationM`, liniami LOS, siatką 500 m i wydawaniem rozkazów na żywo.
- **AW-38 (Playtesty ludzi):** protokół `docs/playtests/AW-38_Human_Playtest_Protocol.md` oraz endpoint eksportu sesji `POST /api/sandbox/export` (`alpenfront-playtest-v0.9`).
- **AW-39 (Przegląd gotowości v0.9):** `docs/audits/AW-39_Readiness_Review.md`, `package.json` w wersji `0.9.0`, zestaw testów `aw33_39_finalization.test.js` (8/8) oraz pełna regresja Node 22 (`npm test` 29/29, `test:smoke` 3/3, `build` 10/10).

## AW-31 / AW-32 (Iteracja 2b kalibracji balansu) — 2026-12-07
- **H3 (`economy-aw08.json`):** wyrównano startowe RP dla USA i VDV we wszystkich trzech skalach (`500/500`, `750/750`, `1000/1000` — usunięto odziedziczoną premię `+175 RP` dla VDV).
- **H4 (`match_engine.js`, `combat_profiles.js`, `ai_core.js`):** dodano obsługę rozkazów `board` / `leave` (`TransportDomain`), telemetrię `airliftsDone` oraz symetryczną orkiestrację załadunku/desantu śmigłowców (`us_uh60`, `us_ch47c`, `su_mi8`) i wozów opancerzonych (`su_bmd1`, `su_btrd`), a także aktywną relokację eskorty w trybie Extraction.
- **H5 (`economy-aw08.json`, `compile-aw08.js`):** dodano jawny `startingActiveSwaps` przenoszący `1× us_dragon` do składu startowego USA w miejsce `us_mg` (rezerwa `0s`), zachowując 8 vs 8 i pełną zgodność AW-09..AW-14; złagodzono symetryczne skalowanie liczebności piechoty do `75 + 25 × assigned / 6` (H2b).
- Walidacja holdout (łącznie 256 pełnych meczów, w tym 64 nieoglądane mecze Iteracji 2b `9910`/`9920`) oraz pełna regresja Node 22 (`npm test` 28/28, `test:smoke` 3/3, `build` 10/10) zaliczone.

## AW-24 – AW-32 — 2026-12-07
- **Testy integracyjne (AW-24 – AW-27):** dodano 4 zestawy testów w `MatchEngine`: `aw24_unit_scenarios.test.js` (50/50 kart, role, koszty, kontrmechaniki ATGM/AA/teren/dym), `aw25_neutrality.test.js` (neutralność pozycyjna i determinizm na `lab-conquer`/`lab-extraction`), `aw26_economy_logistics.test.js` (zerowy overflow RP, ścisłe zachowanie `A/X/F/B/M`, `company`/`reinforced`) oraz `aw27_mechanics.test.js` (C2, loty śmigłowców na LZ, dym i zrzuty AW-14, naprawy `B`, XP, Conquer i Extraction).
- **Poprawki wykryte przez AW-25:** synchronizacja bazowego magazynu `home` z `map.spawns[side].homeSite` w `bindMapToManifest` oraz kanoniczne sortowanie sektorów/LZ (z wykluczeniem bazy wroga) w `SharedAI` — redukcja biasu pozycyjnego na symetrycznym `lab-conquer` z `-47.35%` do `+6.0%` (95% CI obejmuje 0).
- **Simulation Lab i walidacja balansu (AW-28 – AW-32):** dodano `simulation/lab/stats.js` (95% Wilson CI, deterministyczny sparowany bootstrap 95% CI), `simulation/lab/runner.js` (`npm run sim:lab`), per-kartową telemetrię `unitStats` i cache manifestów w `MatchEngine`, kalibrację AW-31 (H1: planowe oszczędzanie RP w `SharedAI`; H2: symetryczne skalowanie siły ognia piechoty względem aktywnej liczebności) oraz test potoku `aw28_32_balance_validation.test.js`. Przeprowadzono 128 pełnych meczów (64 baseline + 64 nieoglądany holdout) z pełnym raportem w `docs/audits/AW-24_32_Integration_And_Balance_Validation.md`.
- Pełna regresja Node 22 (`npm test` 28/28, `test:smoke` 3/3, `build` 10/10) zaliczona. Następny krok: AW-33 (Modularność i determinizm).

## AW-20 – AW-23 — 2026-12-07
- **Deterministyczny symulator terenowy (`simulation/engine/`):** `prng.js` (Mulberry32), `terrain_los.js` (LOS, `blocksLos`, wysokość, maskowanie, chmury dymne AW-14, prędkości nawierzchni, najkrótsze trasy), `combat_profiles.js` (jawne profile dla 50/50 kart AW-06), `match_engine.js` (`MatchEngine` bezpośrednio na `FormationLedger` + `VersionedStore` ze ścisłym Fog-of-War `observe(side)` i ujednoliconym `submitOrders`) oraz CLI `cli.js` (`npm run sim:match`).
- **AW-20 – AW-23 AI (`simulation/ai/`):** wspólny rdzeń `SharedAI` (`ai_core.js`) korzystający wyłącznie z `observe(side)` i `readyActions` (zero cheatów), 4 profile USA 101st (`profiles_usa.js`), 4 profile VDV (`profiles_vdv.js`) oraz 3 osobowości i 3 kompetencje (`personalities.js`).
- **Interaktywny Viewer & Sandbox (`simulation/tools/`):** lokalny serwer HTTP bez zależności `viewer-server.js` (`npm run sim:view`) + aplikacja taktyczna HTML5 Canvas `viewer.html` (odtwarzacz replayów AI-vs-AI z Fog-of-War + tryb Sandbox Człowiek-vs-AI z wydawaniem rozkazów i inspektorem składu osobowego).
- Testy `aw20_23.test.js` (8/8) i pełna regresja Node 22 (`npm test` 23/23, `test:smoke` 3/3, `build` 10/10) zaliczone. Następny krok: AW-24 (Testy scenariuszowe jednostek).

## AW-16 – AW-19 — 2026-12-06
- **AW-16 (Conquer):** opcjonalny `ConquerDomain` w `VersionedStore` (włączany dla `conquer`, opt-out dla `extraction`), sektory o zróżnicowanym terenie i jawnych funkcjach (`vp`, `supply`, `service`, `recon`, `air_infra`, `reserves`), wymóg akcji `capture` piechoty, pauza VP przy `contested`, identyczne naliczanie VP dla obu stron, `finalize` przy końcu meczu i `batch()`. Kompilator `compile-aw16.js`, 7/7 testów `aw16.test.js`.
- **AW-17 (Waldpass), AW-18 (Eisenbrück), AW-19 (LAB):** wspólny kontrakt map terenowych `map_contract.js` (całkowitoliczbowa geometria w metrach, wysokości `elevationM`, osłona/maskowanie/LOS, przejezdność pojazdów, kwalifikacja LZ/FOB, weryfikator grafu tras, `swapMapPositions`, `bindMapToManifest`) oraz cztery mapy: `waldpass.json`, `eisenbruck.json`, `lab-conquer.json` i `lab-extraction.json` (z twardą kontrolą 180° symetrii lustrzanej). Testy `aw17.test.js` (4/4), `aw18.test.js` (4/4), `aw19.test.js` (4/4).
- Pełna regresja Node 22 (`npm test` 22/22, `test:smoke` 3/3, `build` 10/10) zaliczona. Następny krok: symulator terenowy i AW-20 (Wspólny rdzeń AI).

## AW-15 — 2026-12-06
- Opcjonalny `ExtractionDomain` w tym samym `VersionedStore` (włączany dla manifestów trybu `extraction`, opt-out dla `conquer`): obowiązkowy sprawny pojazd naziemny z akcją `extract` (`us_m35`, `su_gaz`, `su_btrd_supply`), ścisła blokada śmigłowców i piechoty (`INELIGIBLE_CARRIER`), brak minimalnej godziny wygranej i brak mnożników frakcyjnych.
- Integracja `objectives` (2 jednostki przestrzeni/cel) ze współdzieloną ładownią w `TransportDomain` i `LogisticsDomain`, blokada `withdraw` z celem (`OBJECTIVES_ABOARD`), upuszczenie celu na ziemię przy `loss`, atomowe rozstrzyganie konfliktów `pickup` w `batch()` oraz jednolita reguła obustronnej blokady (`resolveStalemate`).
- Kompilator `compile-aw15.js`, 12/12 grup testów `aw15.test.js`, pełna regresja Node 22 (`npm test` 18/18, `test:smoke` 3/3, `build` 9/9). AW-16 następny.

## AW-14 — 2026-12-06
- Opcjonalny `SupportDomain` w tym samym `VersionedStore`: skończone pule wsparcia spoza mapy z budżetów planistycznych (`airSupply` i `externalIndirect`), zrzuty `us_drop`/`vdv_drop` pobierane atomowo z `SIDE:HOME` z pełnym zachowaniem zasobów w locie (`inTransitStock` w `LogisticsDomain.valid()`), trwałe rozliczanie straty zrzutu na koncie `lost` oraz wymóg gotowego stacjonarnego obserwatora/dowództwa.
- Zachowano twarde bramki historyczne `scenario-1985.json`: profile `us_air`, `vdv_air`, `us_heavy_art`, `vdv_heavy_art` pozostają jawnie zablokowane (`SUPPORT_HELD`).
- 6 manifestów `compile-aw14.js`, 12/12 grup testów `aw14.test.js`, obsługa `supportEvent` w `batch()`, pełna regresja Node 22 (`npm test` 17/17, `test:smoke` 3/3, `build` 8/8). Bez zmian katalogu, cen i balansu. AW-15 następny.

## AW-13 — 2026-12-06
- Opcjonalny `ExperienceDomain` w tym samym `VersionedStore`: indywidualne XP z progami `green`/`trained`/`veteran`/`elite`, limit `maxXp = 1000`, jawne źródła `award`, blokada niepotwierdzonego `personEvent('xp')` oraz blokada zdobywania XP przez jednostki `unplaced`.
- Utrata XP wraz ze stratą człowieka (`deadXp`), zachowanie XP/progów przy pełnym cyklu medycznym AW-12, projekcja braków ról (`missingRoles`), skończone rezerwy per kwalifikacja/poziom oraz wymóg współlokacji (`NOT_COLOCATED`) przy polowym `transfer` załogi.
- 6 manifestów `compile-aw13.js`, 11/11 grup testów `aw13.test.js`, obsługa `experienceEvent` w `batch()`, pełna regresja Node 22 (`npm test` 16/16, `test:smoke` 3/3, `build` 7/7). Bez zmian katalogu, cen i balansu. AW-14 następny.

## Audyt i poprawki rdzenia (po AW-12) — 2026-12-06
- Wydajność `VersionedStore` i walidacji domen: usunięto wielokrotne głębokie `Object.freeze` i kopiowanie całych map na transakcję, dodano cache migawki O(1), zoptymalizowano pętle O(U×P) w `TransportDomain.valid`, `CommandDomain.valid`, `LogisticsDomain.valid` i `checkLoad`, oraz pominięto zbędne przeliczanie `economyReport` w kaskadzie kompilatorów AW-09..AW-12.
- Poprawki logiczne domen: minimalne deklarowane `reads` w `FormationLedger` (zamiast wszystkich kluczy store'a), rozszerzenie `FormationLedger.batch()` o wszystkie zdarzenia domenowe z przemiennością stron, obsługa indywidualnych strat (`wound`/`death`) pasażerów `aboard` z atomową rekoncyliacją zajętości nośnika, avalanche finalizer i poszerzone pule imion/nazwisk w `person_identity_v2.js`.
- CI, higiena i dokumentacja: dodano `.gitignore`, GitHub Actions CI (`.github/workflows/ci.yml`), zaktualizowano `simulation/README.md`, usunięto `Help.txt`, zsynchronizowano `docs/ALPENFRONT_v0.9_Asymmetric_Warfare_Plan.md` z 40-punktową roadmapą i 50 kartami AW-06.
- Pełna regresja Node 22 (`npm test` 15/15 zestawów w tym `audit_fixes.test.js`, `npm run test:smoke` 3/3, `npm run build` 6/6) zaliczona. Gotowość do AW-13.

## AW-12 — 2026-12-05
- Opcjonalny MedicalDomain w tym samym VersionedStore: indywidualni ranni, identyfikatory nośników, wspólna pojemność i skończone zapasy M, leczenie bazowe oraz powrót tych samych osób do rezerw.
- Blokada starej ścieżki darmowego leczenia; jawne dyspozycje pacjentów przy stracie nośnika; zachowanie tożsamości i XP. Bez zmian katalogu, przydziałów i cen.
- 6 manifestów, 12/12 grup AW-12, regresja AW-10 12/12 i AW-11 9/9 w izolowanym JS. Pełny Node, fizyczna integracja i szpitale polowe otwarte. AW-13 następny.

## AW-11 — 2026-12-05
- Opcjonalny EquipmentDomain: trzy abstrakcyjne flagi sprawności, niezależne od utraty kitu, w tym samym VersionedStore. Naprawa rozlicza istniejące kredyty B; gotowość uwzględnia obsadę, zasoby i stan transportu.
- Weryfikacja dopuszczonych platform AW-05, bez nowych egzemplarzy ani zmian cen, parametrów bojowych i balansu. OPL pozostaje kontraktem gotowości istniejących kart, bez modelu efektów.
- 6 manifestów, 9/9 grup AW-11; ponowna regresja AW-06 (1137), AW-07 (24/24), AW-10 (12/12) w izolowanym JS. Pełny Node i pozostałe zestawy regresji nieukończone. AW-12 następny.

## AW-10 — 2026-12-05
- Opcjonalna domena transportu w tym samym VersionedStore: abstrakcyjne miejsca gry, stany ruchu i lotu, identyfikatory całych przewożonych drużyn, pojemność współdzielona z cargo AW-09.
- Atomowy koszt ruchu, dezaktywacja C2, walidacja współlokacji transferów, rozliczenie strat przewożonych jednostek z jawnymi dyspozycjami osób. Abstrakcyjna akceptacja akcji wsparcia lotniczego, bez symulacji efektów bojowych.
- 6 manifestów, 12/12 grup testów JS; regresja AW-06 (1137), AW-07 (24/24), AW-08 (13/13), AW-09 (15/15). Nie uruchomiono pełnej regresji Node w checkout ani fizycznej symulacji.
- Bez zmian katalogu, przydziałów i balansu. AW-11 następny.

## AW-09 — 2026-12-04
- Opcjonalna domena logistyki w tym samym VersionedStore: skończone zapasy organiczne, magazyny bazowe, ładunek, puste FOB, rozliczenie zużycia i strat.
- Transfer begin/complete/cancel z rewizją obu końców, kontrolą obsady, czasu i wspólnej przestrzeni. Utrata lub wycofanie kitu rozliczane atomowo.
- 6 manifestów AW-09, 15/15 grup testów JS; regresja AW-06 (1137), AW-07 (24/24), AW-08 (13/13). Nie uruchomiono pełnego Node ani fizycznej symulacji walki.
- AW-10 następny. Bez zmian katalogu, ekonomii i sztucznego wyrównywania.

## AW-08 — 2026-12-04
- Dodano jawne eksperymentalne parametry RP i czasu dla trzech skal i dwóch trybów, zachowując istniejące ceny bazowe.
- Wygenerowano w testach sześć manifestów kampanii domenowej z C2, wszystkimi 50 kartami w skali batalionowej, skończonymi wspólnymi pulami oraz ponownie obliczonymi obsadami.
- 13/13 grup testów JS, w tym 50/50 cykli dostawy i trwałej straty, zachowanie RP i brak duplikacji pojazdów. Bez zmian parametrów bojowych i bez strojenia zwycięstw.
- Włączenie do npm build/test; pełna regresja Node nieuruchomiona w tej sesji. AW-09 następny.

## AW-07 — 2026-12-04
- Opcjonalna domena C2 we wspólnym VersionedStore: 7 typów z AW-06, aktywacja, kwalifikowana załoga, epoki punktów odbioru, jawne przeadresowanie dostaw i stałe wejście referencyjne.
- Rezerwacja konkretnego kitu, RP i trasy atomowa. Utrata C2 nie usuwa przydzielonych sił; potwierdzenia hosta związane z ID, rewizją kitu, typem zdarzenia i rewizją trasy blokują nieaktualne zdarzenia. Bez produkcji, nowych cen i zmian balansu.
- 24 grupy testów AW-07 oraz ponowne próby AW-06 w JS. Adaptery i pełna regresja Node otwarte. AW-08 następny.

## AW-06 — 2026-12-04
- 50 kart USA/ZSRR (24 pojazdy/śmigłowce, 26 pieszych/holowanych), role, wyposażenie, zależności, jawne stanowiska, wspólna pojemność i skończone kredyty akcji.
- Czysty kontrakt gotowości i ładunku: 157 akcji, 1137 prób JS. Brak zmian manifestów, statystyk walki, cen i liczebności; pełna integracja pozostaje otwarta.
- AW-07 następny. Pozostałe dwie frakcje odłożone.

## AW-05.3 — 2026-12-03
- Zamrożono 66 rekordów katalogu pojazdów i śmigłowców czterech frakcji, 33/33 wymaganych powiązań kart, odrębne aktywa holowane i wsparcie.
- Zachowano twarde bramki, wykluczono wczesny HMMWV i AH-64A z kampanii, odrębne konfiguracje misji współdzielą pulę sprzętu. Nie nadano nowych liczb, cen ani parametrów.
- Walidacja JS: pełny katalog i 9 negatywnych prób. Zapisano test reprodukcyjny. Brak zmian runtime, brak uruchomienia meczów.

## AW-05.2 — 2026-12-03
- Cztery frakcje, dwie strony; USA/ZSRR priorytet. ČSLA i Bundesheer + Alpini zachowane do późniejszego rozwinięcia.
- Dodano kontrakt własności per gracz i zgrupowanie oraz docelowe presety 2v2; brak implementacji multiplayer. Dwa proponowane okna kampanii, bez wyboru konkretnej daty.
- Zachowano bramki historyczne, manifesty i runtime AW-05.1.

## AW-05.1 — 2026-12-03
- Ustalono kanon austriackiego drugiego frontu, pięć narodowości i siedem źródeł przydziałów.
- Odzyskano dokładne game-data.json v0.8; 69 kart w rejestrze, 31 profili uzbrojenia i 8 przydziałów sklasyfikowanych.
- Dodano kompilator scenariusza, bramki historyczne, osobny BMD-1, blokadę BMD-2 i rejestr komponentów AUT/ITA/CSK. Poprawiono metadane i dwa składy obsad, generator v2; brak zmian balansu.
- 14/14 nowych testów, 82/82 poprzednich, trzy smoke PASS. Pełny historyczny etat, nowe karty i integracja walki nadal otwarte.

## AW-05 — 2026-12-03
- Zaakceptowano AW-04; historyczny przesiew 43 kart i 9 kandydatów. Commit 7b4f7f9.

## AW-04 — 2026-12-03
- Dodano kanoniczny plan trzech skal zgrupowań oraz rozłączne kandydatury nowych kart i budżety przydziałów.
- Dodano deterministyczny kompilator sześciu manifestów, odrębne pule kwalifikacji i jawne reguły dostępności od początku meczu.
- 11/11 nowych testów, 41 cykli kart, 71/71 wcześniejszych testów domenowych. Bez zmian rdzenia AW-03.1, statystyk walki, cen i dochodów.
- Wykryto niewystarczającą skalę dochodów dla batalionu; rozwiązanie w AW-08. Nowe karty zablokowane do AW-05/06. Integracja i balans niezatwierdzone.

## Wcześniejsze etapy
- AW-03.1: imiona, nazwiska, stopnie; commit 1905f0f.
- AW-03: skończony personel; commit e41fb97.
- AW-02: rejestr skończonych zgrupowań; commit 6d6d552.
- AW-01E: transakcje i kwalifikacja LAB; commit 4e7806f; migracja otwarta.
- AW-00: archiwum referencyjne v0.8; commit a09c77d.
