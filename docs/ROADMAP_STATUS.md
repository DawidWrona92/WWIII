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
| AW-17 | Waldpass | Mapa kampanijna nr 1 (`waldpass.json`): alpejska przełęcz z granią piechoty/LZ (`elevationM=960`), drogą dolinną, 5 sektorami i 5 strefami ekstrakcji; 4/4 testów kontraktu, zasięgu, swapu pozycji i bindowania do `FormationLedger` |
| AW-18 | Eisenbrück | Mapa kampanijna nr 2 (`eisenbruck.json`): dolina przemysłowa z 2 mostami, hutą centralną, lądowiskami i drogami obejścia; 4/4 testów kontraktu, zasięgu, swapu pozycji i bindowania do `FormationLedger` |
| AW-19 | LAB | Mapy kontrolne `lab-conquer.json` i `lab-extraction.json` z twardą weryfikacją 180° symetrii geometrycznej, wysokości, osłony, tras i niezmienniczości po `swapMapPositions`; 4/4 testów |
| AW-20 | Wspólny rdzeń AI | Zaliczone: deterministyczny symulator terenowy (`MatchEngine`, `terrain_los.js`, `combat_profiles.js`), ścisły Fog-of-War `observe(side)`, wspólny `SharedAI` + interaktywny Viewer/Sandbox (`viewer-server.js`, `viewer.html`); 8/8 testów `aw20_23.test.js` |
| AW-21 | AI USA | Zaliczone: 4 profile doktrynalne 101. Airborne (`airmobile`, `infantry`, `support`, `mixed`) w `profiles_usa.js`, bez ukrytych premii |
| AW-22 | AI VDV | Zaliczone: 4 profile doktrynalne WDW (`mechanized`, `infantry`, `artillery`, `mixed`) w `profiles_vdv.js`, bez ukrytych premii |
| AW-23 | Osobowości i kompetencje AI | Zaliczone: 3 osobowości (`balanced`, `aggressive`, `defensive`) i 3 kompetencje (`novice`, `standard`, `commander`) w `personalities.js`; pełna regresja Node 22 zaliczona |
| AW-24 | Testy scenariuszowe jednostek | Następny: automatyczne testy scenariuszowe 50 kart jednostek w symulatorze terenowym |
| AW-25 | Testy neutralności | Otwarte |
| AW-26 | Testy ekonomii i logistyki | Otwarte |
| AW-27 | Testy mechanik | Otwarte |
| AW-28 | Macierz doktryn AI | Otwarte |
| AW-29 | Strategie dominujące | Otwarte |
| AW-30 | Jednostki nieprzydatne | Otwarte |
| AW-31 | Kalibracja rzeczywistych luk | Otwarte |
| AW-32 | Niezależna walidacja | Otwarte |
| AW-33 | Modularność i determinizm | Otwarte |
| AW-34 | Skonsolidowany GDD | Otwarte |
| AW-35 | Simulation Lab v0.9 | Otwarte |
| AW-36 | Weryfikacja historyczna i prawna | Otwarte |
| AW-37 | Greybox 3D | Otwarte |
| AW-38 | Playtesty ludzi | Otwarte |
| AW-39 | Przegląd gotowości | Otwarte |

Po każdym etapie: implementacja lub plan zgodnie z zakresem, testy, raport, changelog, aktualizacja roadmapy, commit i weryfikacja ref. Wcześniejsze pełne źródła legacy w archiwach pozostają zadaniem migracji; nie uznawać niepełnego repo za pełny build całego symulatora.
