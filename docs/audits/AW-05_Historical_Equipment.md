# AW-05 — audyt historyczny wyposażenia (1985)

2026-12-03. AW-04 zaakceptowany przez użytkownika; baza 583bab8. Status: przesiew kart zakończony, pełny historyczny etat i warianty niepotwierdzone. Nie zatwierdza balansu ani gotowości do implementacji wszystkich kandydatów.

## Zasady
Fikcyjna bitwa w 1985 r.; brak ustalonego miesiąca. Rozróżniamy istnienie sprzętu, jego przydział do formacji i abstrakcję projektu. Wczesne wyposażenie z 1985 pozostaje warunkowe. Nie zmieniono cen, obsad, składów manifestów, danych walki ani generatora personelu. Wersje opisowe w tym audycie są wymaganiami dla AW-06, a nie zmianą kart w kodzie. Źródła nie są licencjami na assety.

## Kluczowe decyzje
- 101: UH-60A w jednostce od 1979; reorganizacja AOE zaczęła się w 1986, więc późniejszy etat nie jest etatem z 1985. Lotnictwo przydzielane z zasobów dywizji. C2 i zaplecze pozostają fikcyjną konfiguracją gry, nie produkcją jednostek.
- VDV: BMD-2 warunkowo jako wczesny przydział; nie kopiować struktury FM 100-2-3 z 1991 wstecz. BMD-1P i BTR-D pozostają podstawowymi rodzinami pojazdów w projekcie. Mi-8/Mi-24 przydzielone z zewnątrz.
- BREM-D odrzucony (1989); zachować rolę techniczną jako GAZ-66 z ekipą techniczną (projektowa konfiguracja, nie specjalny historyczny model). Nie dodawać zdolności ciężkiej ewakuacji na podstawie tej karty.
- BTR-ZD wyłącznie kandydat na transporter zespołów OPL; nie zakładać montażu ZU-23-2. UAZ-452A jako kandydat medyczny. UH-60A z konfiguracją C2 lub medyczną, nie nowoczesne oznaczenia; CH-47C bazowo, CH-47D warunkowo. Nie dodawać nowego sprzętu do wykonawczego manifestu przed AW-06.
- Nazwy stopni z AW-03.1 wymagają dopasowania do daty scenariusza; rozważyć dodatkowe radzieckie stopnie i zróżnicowaną pulę fikcyjnych nazwisk. Żadnych bonusów za stopień.
- Obie frakcje zachowują transport naziemny i wspólne warunki Extraction. Nie zmieniono reguł gry.

## Rejestr decyzji

| ID | Decyzja | Nazwa docelowa/kandydat | Dowód | Pochodzenie projektowe | Uwagi | Źródła |
|---|---|---|---|---|---|---|
| us_rifle | retain | M16A1 rifle squad | period_platform | formation_composite | Drużyna gry, nie zatwierdzony etat; skontrolować rozdział ról w AW-06. | [rifle](https://djvu.online/file/scMHzYRR7mQMv), [squad](https://www.battleorder.org/post/u-s-army-rifle-squad-1918-2020) |
| us_scout | retain | Scout Team | role_only | formation_composite | Rola zbiorcza; skład do audytu. | [armyStructure](https://history.army.mil/portals/143/Images/Publications/catalog/69-4-1.pdf), [rifle](https://djvu.online/file/scMHzYRR7mQMv) |
| us_assault | rename | Reinforced Rifle Detachment | role_only | formation_composite | Nie odrębna historyczna jednostka szturmowa; konfiguracja projektowa. | [rifle](https://djvu.online/file/scMHzYRR7mQMv), [squad](https://www.battleorder.org/post/u-s-army-rifle-squad-1918-2020) |
| us_mg | retain | M60 Team | period_platform | support_allocation | Obsada i przydział szczegółowy otwarte. | [m60](https://goordnance.army.mil/history/M60Development.html) |
| us_sniper | rename | M21 Marksman Team | period_platform | support_allocation | M21 zamiast późniejszego M24; szczegółowy przydział niepotwierdzony. | [sniper](https://man.fas.org/dod-101/sys/land/docs/m14.htm) |
| us_dragon | retain | Dragon Team | period_platform | support_allocation | Podstawowa wersja epoki; nie późniejsze modernizacje. | [dragon](https://history.redstone.army.mil/miss-dragon.html) |
| us_tow | retain | TOW Team | period_platform | support_allocation | Wariant i sposób transportu do AW-06. | [tow](https://history.redstone.army.mil/miss-tow.html) |
| us_aa | rename | Stinger Basic Team | period_platform | support_allocation | Podstawowy model z epoki; nie późniejsze modernizacje. | [stinger](https://history.redstone.army.mil/miss-stingeravenger.html) |
| us_mortar | retain | M224 Team | period_platform | support_allocation | Chronologia potwierdzona źródłem wtórnym. | [mortar](https://weaponsystems.net/system/171-60mm%20M224) |
| us_engineer | retain | Engineer Detachment | role_only | support_allocation | Konfiguracja rozgrywki. | [armyStructure](https://history.army.mil/portals/143/Images/Publications/catalog/69-4-1.pdf) |
| us_medic | retain | Aid Team | role_only | support_allocation | Obsada i wyposażenie niezatwierdzone. | [medevac](https://achh.army.mil/history/book-historyofusarmymsc-chapter12/) |
| us_cmd | retain | Command Group | role_only | formation_composite | Abstrakcja dowództwa gry. | [armyStructure](https://history.army.mil/portals/143/Images/Publications/catalog/69-4-1.pdf) |
| us_jeep | rename | M151A2 MUTT | period_platform | support_allocation | Wariant produkowany w epoce. | [m151](https://transportation.army.mil/museum/AOTM/2020/jul_2020.html) |
| us_supply | retain | M35 Supply Truck | period_platform | support_allocation | Wspólny fundament logistyczny, nie dowód konkretnego przydziału. | [usVehicles](https://www.defensemedianetwork.com/stories/u-s-army-materiel-command-50-years-of-ammo-and-weapons-systems/3/) |
| us_m113 | retain | M113A2 (attached) | period_platform | external_attachment | Wyłącznie jawny przydział zewnętrzny; nie organiczny pojazd piechoty 101. | [usVehicles](https://www.defensemedianetwork.com/stories/u-s-army-materiel-command-50-years-of-ammo-and-weapons-systems/3/) |
| us_towcar | rename | M151A2 TOW (attached) | configuration_unverified | external_attachment | Platforma i uzbrojenie istniały; konkretne połączenie/przydział do dalszego potwierdzenia. | [m151](https://transportation.army.mil/museum/AOTM/2020/jul_2020.html), [tow](https://history.redstone.army.mil/miss-tow.html) |
| us_art | retain | M102 Battery Element | period_platform | division_attachment | Nie utożsamiać karty z pełną baterią. | [m102](https://www.army.mil/article/282367/supporting_fire_stabilizing_firepower_in_a_swamp) |
| us_transport | retain | UH-60A Black Hawk | formation_confirmed | division_attachment | Potwierdzony typ w 101; liczby i przypisanie do zgrupowania fikcyjne. | [blackhawk](https://www.army.mil/article/213155/40_years_of_aviation_service_the_black_hawk_helicopter) |
| us_cobra | retain | AH-1S Cobra | period_platform | division_attachment | Oznaczenie zgodne z epoką; dokładny podwariant i wyposażenie do AW-06. | [tow](https://history.redstone.army.mil/miss-tow.html), [aviation](https://home.army.mil/rucker/history) |
| us_kiowa | retain | OH-58A Kiowa | period_platform | division_attachment | Nie OH-58D Kiowa Warrior. | [kiowa](https://www.army.mil/article/197102/fort_ruckers_last_kiowa_a_model_flies_to_new_mission_in_indiana) |
| vdv_rifle | retain | Desantniki | role_only | formation_composite | Późniejsze źródło organizacyjne nie potwierdza etatu 1985. | [sovietOrg](https://pdfcoffee.com/fm-100-2-3-the-soviet-army-troops-organization-and-equipment-6-june-1991-pdf-free.html), [sovietSmall](https://armoryatlas.org/en/countries/soviet-union) |
| vdv_scout | retain | Razvedka | role_only | formation_composite | Rola rozgrywki; obsada otwarta. | [sovietOrg](https://pdfcoffee.com/fm-100-2-3-the-soviet-army-troops-organization-and-equipment-6-june-1991-pdf-free.html) |
| vdv_assault | rename | Reinforced Desantniki Detachment | role_only | formation_composite | Nie odrębny historyczny etat. | [sovietOrg](https://pdfcoffee.com/fm-100-2-3-the-soviet-army-troops-organization-and-equipment-6-june-1991-pdf-free.html) |
| vdv_mg | retain | PKM Team | period_platform | support_allocation | Dokładny przydział niepotwierdzony; źródło wtórne. | [sovietSmall](https://armoryatlas.org/en/countries/soviet-union) |
| vdv_sniper | retain | SVD Team | period_platform | support_allocation | Zespół jako abstrakcja gry. | [sovietSmall](https://armoryatlas.org/en/countries/soviet-union) |
| vdv_fagot | retain | Fagot Team | period_platform | support_allocation | Przydział pieszy i konkretny wariant pozostają otwarte. | [bmd1](https://odin.t2com.army.mil/WEG/Asset/7f2e9dd3ec2de0cad0ee5dd1d9574b8f), [btrVariants](https://odin.t2com.army.mil/WEG/Asset/5a4e67ad671fa301635079b756477607), [robot](https://weaponsystems.net/system/1017-BTR-RD%20Robot) |
| vdv_aa | retain | Strela-3 Team | period_platform | support_allocation | Nie mylić z pojazdem Strela-10; źródło chronologii wtórne. | [strela](https://weaponsystems.net/system/763-9K34%2BStrela-3) |
| vdv_mortar | retain | 82 mm Mortar Team | role_only | support_allocation | Model i przydział z 1985 wymagają dalszego źródła. | [sovietOrg](https://pdfcoffee.com/fm-100-2-3-the-soviet-army-troops-organization-and-equipment-6-june-1991-pdf-free.html) |
| vdv_engineer | retain | Sapper Detachment | role_only | support_allocation | Konfiguracja gry. | [sovietOrg](https://pdfcoffee.com/fm-100-2-3-the-soviet-army-troops-organization-and-equipment-6-june-1991-pdf-free.html) |
| vdv_medic | retain | Medical Team | role_only | support_allocation | Obsada i dokładne wyposażenie otwarte. | [sovietOrg](https://pdfcoffee.com/fm-100-2-3-the-soviet-army-troops-organization-and-equipment-6-june-1991-pdf-free.html), [uaz](https://odin.t2com.army.mil/WEG/Asset/UAZ-452A_Russian_4x4_Ambulance) |
| vdv_cmd | retain | Command Group | role_only | formation_composite | Konfiguracja gry. | [sovietOrg](https://pdfcoffee.com/fm-100-2-3-the-soviet-army-troops-organization-and-equipment-6-june-1991-pdf-free.html) |
| vdv_uaz | retain | UAZ-469 | period_platform | support_allocation | Źródło wtórne; konfiguracja do AW-06. | [uaz469](https://www.gaz69.org/gaz/HistoryEN.html) |
| vdv_supply | retain | GAZ-66 Supply Truck | period_platform | support_allocation | Wspólny fundament logistyczny. | [gaz](https://odin.t2com.army.mil/WEG/Asset/GAZ-66_Russian_4x4_Light_Utility_Truck) |
| vdv_bmd1 | retain | BMD-1P | period_platform | formation_composite | Chronologia przed 1985; dokładny wariant i przydział otwarte. | [bmd1](https://odin.t2com.army.mil/WEG/Asset/7f2e9dd3ec2de0cad0ee5dd1d9574b8f) |
| vdv_bmd2 | restricted | BMD-2 (early, 1985) | early_1985 | limited_attachment | Rok wprowadzenia, brak dowodu konkretnego egzemplarza w fikcyjnej formacji; dostępność zależna od daty scenariusza. | [bmd2](https://odin.t2com.army.mil/WEG/Asset/ffe2837b4c03ff3bb6860fdd342bf0fc) |
| vdv_btrd | retain | BTR-D | period_platform | formation_composite | Obsada w fixture wymaga weryfikacji. | [btr](https://odin.t2com.army.mil/WEG/Asset/4c664f7c3b53fc81f1af53bbeedd4e1f) |
| vdv_btrrd | retain | BTR-RD Robot | period_platform | support_allocation | Daty 1981/1983 różnią się między źródłami; oba przed 1985. | [btrVariants](https://odin.t2com.army.mil/WEG/Asset/5a4e67ad671fa301635079b756477607), [robot](https://weaponsystems.net/system/1017-BTR-RD%20Robot) |
| vdv_zu | retain | ZU-23-2 Team | period_platform | support_allocation | Karta holowana; źródło wtórne. | [zu](https://dtd-pfsbo-slc-ppl-dsp-eu-west-1.prod.bo.tim.aws.europoltech.magnum-x.pl/artykul/radzieckie-dziala-holowane-19451990-czesc-3-armaty-przeciwlotnicze) |
| vdv_nona | retain | 2S9 Nona-S | period_platform | support_allocation | Wersja podstawowa, nie późniejsze 2S9-1M; przydział do gry nie jest etatem. | [nona](https://odin.t2com.army.mil/WEG/Asset/b1447072e14ed6b9d1ebd84a63a19845) |
| vdv_mi8 | retain | Mi-8T (attached) | period_platform | external_attachment | Lotnictwo przydzielone, nie własność batalionu VDV. | [mi8](https://ar.culture.ru/en/subject/voenno-transportnyy-vertolyot-mi-8t) |
| vdv_mi24 | retain | Mi-24D (attached) | period_platform | external_attachment | Lotnictwo przydzielone; historyczny egzemplarz źródłowy, nie dowód przydziału. | [mi24](https://www.helicopter-database.de/data-aircraft-history.php?MainType=MIL24ED&cn=B4001) |
| us_fieldgun | exclude | Fictional field gun | fictional_unidentified | excluded | Pozostaje w starej referencji, nie w katalogu v0.9. | — |
| vdv_fieldgun | exclude | Fictional field gun | fictional_unidentified | excluded | Pozostaje w starej referencji, nie w katalogu v0.9. | — |
| us_c2_air | candidate | UH-60A — command mission configuration | configuration_unverified | division_attachment | Fikcyjna konfiguracja misji na platformie epoki; nie późniejszy dedykowany wariant. Mechanika mobilnego HQ to reguła gry. | [blackhawk](https://www.army.mil/article/213155/40_years_of_aviation_service_the_black_hawk_helicopter), [c2](https://odin.t2com.army.mil/WEG/Asset/55b3c2f25e937237b37628305ba31f9c) |
| us_heavy_lift | candidate | CH-47C Chinook (baseline); CH-47D conditional | period_platform | division_attachment | Trwała konwersja C/D; C jako konserwatywny wybór, D po potwierdzeniu daty i przydziału. | [chinook](https://www.globalsecurity.orgwww.globalsecurity.org/military/agency/army/7-101avn.htm), [chinookMuseum](https://combatairmuseum.org/aircraft/boeingchinook.html) |
| us_medevac_air | candidate | UH-60A — aeromedical configuration | period_platform | division_attachment | Konfiguracja medyczna UH-60A, nie UH-60Q/HH-60L/M; dokładny przydział do 101 niepotwierdzony. | [blackhawk](https://www.army.mil/article/213155/40_years_of_aviation_service_the_black_hawk_helicopter), [medevac](https://achh.army.mil/history/book-historyofusarmymsc-chapter12/) |
| vdv_c2_vehicle | candidate | BMD-1K command variant | period_platform | support_allocation | Rodzina dowódcza istnieje; konkretny wariant i dostępność 1985 do potwierdzenia. | [bmd1](https://odin.t2com.army.mil/WEG/Asset/7f2e9dd3ec2de0cad0ee5dd1d9574b8f) |
| vdv_armored_supply | candidate | BTR-D — cargo mission configuration | configuration_unverified | support_allocation | Fikcyjna konfiguracja transportowa na platformie epoki; nie twierdzić, że konkretny BTR-DG był w tej jednostce. | [btr](https://odin.t2com.army.mil/WEG/Asset/4c664f7c3b53fc81f1af53bbeedd4e1f), [brem](https://odin.t2com.army.mil/WEG/Asset/BREM-D_Russian_Armored_Maintenance-Recovery_Vehicle/1000) |
| vdv_recovery | candidate | GAZ-66 — technical support team | configuration_unverified | support_allocation | Zastępuje propozycję BREM-D z 1989; robocza konfiguracja gry, nie dedykowany historyczny wóz ewakuacji. | [gaz](https://odin.t2com.army.mil/WEG/Asset/GAZ-66_Russian_4x4_Light_Utility_Truck), [brem](https://odin.t2com.army.mil/WEG/Asset/BREM-D_Russian_Armored_Maintenance-Recovery_Vehicle/1000) |
| vdv_uaz_medic | candidate | UAZ-452A ambulance | period_platform | support_allocation | Zamiast hipotetycznej sanitarki UAZ-469. Starszy wariant epoki. | [uaz](https://odin.t2com.army.mil/WEG/Asset/UAZ-452A_Russian_4x4_Ambulance) |
| vdv_uaz_recon | candidate | UAZ-469 — reconnaissance transport | configuration_unverified | support_allocation | Konfiguracja rozgrywki, nie oddzielny fabryczny wariant. | [uaz469](https://www.gaz69.org/gaz/HistoryEN.html) |
| vdv_mobile_aa | candidate | BTR-ZD — air-defense team carrier | early_1985 | support_allocation | Transport zespołów OPL, nie automatycznie działko na dachu; dostępność lokalna i konfiguracja 1985 do potwierdzenia. | [btrVariants](https://odin.t2com.army.mil/WEG/Asset/5a4e67ad671fa301635079b756477607), [btrzd](https://weaponsystems.net/system/64-BTR-ZD%20%22Skrezhet%22) |

## Źródła i ograniczenia
- [armyStructure] US Army CMH, The Army of Excellence, pp.77–78 (primary): https://history.army.mil/portals/143/Images/Publications/catalog/69-4-1.pdf
- [blackhawk] US Army, 40 years of aviation service: The Black Hawk helicopter (official): https://www.army.mil/article/213155/40_years_of_aviation_service_the_black_hawk_helicopter
- [aviation] US Army Aviation history (official): https://home.army.mil/rucker/history
- [chinook] 159th Aviation Battalion lineage, CH-47D conversion 1983–86 (secondary): https://www.globalsecurity.orgwww.globalsecurity.org/military/agency/army/7-101avn.htm
- [chinookMuseum] Combat Air Museum, Boeing CH-47D (museum): https://combatairmuseum.org/aircraft/boeingchinook.html
- [medevac] AMEDD Center of History and Heritage, MSC history chapter 12 (official): https://achh.army.mil/history/book-historyofusarmymsc-chapter12/
- [c2] US Army ODIN, Black Hawk variant family; not proof of 1985 C2 equipment (official): https://odin.t2com.army.mil/WEG/Asset/55b3c2f25e937237b37628305ba31f9c
- [rifle] TM 9-1005-249-10, February 1985, historical manual (primary_mirror): https://djvu.online/file/scMHzYRR7mQMv
- [squad] Battle Order, US Army rifle squad historical overview (secondary): https://www.battleorder.org/post/u-s-army-rifle-squad-1918-2020
- [m60] US Army Ordnance Corps, M60 history (official): https://goordnance.army.mil/history/M60Development.html
- [sniper] FAS, M21/M24 chronology (secondary): https://man.fas.org/dod-101/sys/land/docs/m14.htm
- [dragon] Redstone Arsenal, DRAGON history (official): https://history.redstone.army.mil/miss-dragon.html
- [tow] Redstone Arsenal, TOW history (official): https://history.redstone.army.mil/miss-tow.html
- [stinger] Redstone Arsenal, STINGER history (official): https://history.redstone.army.mil/miss-stingeravenger.html
- [mortar] M224 chronology (secondary): https://weaponsystems.net/system/171-60mm%20M224
- [m151] US Army Transportation Museum, M151A2 (museum): https://transportation.army.mil/museum/AOTM/2020/jul_2020.html
- [usVehicles] Army Materiel Command equipment retrospective (secondary): https://www.defensemedianetwork.com/stories/u-s-army-materiel-command-50-years-of-ammo-and-weapons-systems/3/
- [m102] US Army, M102 development history (official): https://www.army.mil/article/282367/supporting_fire_stabilizing_firepower_in_a_swamp
- [kiowa] US Army, last Kiowa A model (official): https://www.army.mil/article/197102/fort_ruckers_last_kiowa_a_model_flies_to_new_mission_in_indiana
- [sovietOrg] FM 100-2-3, 1991; retrospective organizational comparison ONLY (retrospective_primary_mirror): https://pdfcoffee.com/fm-100-2-3-the-soviet-army-troops-organization-and-equipment-6-june-1991-pdf-free.html
- [sovietSmall] Armory Atlas, Soviet catalogue chronology, lower confidence (secondary): https://armoryatlas.org/en/countries/soviet-union
- [bmd1] US Army ODIN, BMD family (official): https://odin.t2com.army.mil/WEG/Asset/7f2e9dd3ec2de0cad0ee5dd1d9574b8f
- [bmd2] US Army ODIN, BMD-2 introduced 1985 (official): https://odin.t2com.army.mil/WEG/Asset/ffe2837b4c03ff3bb6860fdd342bf0fc
- [btr] US Army ODIN, BTR-D introduced 1974 (official): https://odin.t2com.army.mil/WEG/Asset/4c664f7c3b53fc81f1af53bbeedd4e1f
- [btrVariants] US Army ODIN, BTR-D family variants (official): https://odin.t2com.army.mil/WEG/Asset/5a4e67ad671fa301635079b756477607
- [robot] BTR-RD chronology; sources disagree on precise year (secondary): https://weaponsystems.net/system/1017-BTR-RD%20Robot
- [btrzd] BTR-ZD chronology (secondary): https://weaponsystems.net/system/64-BTR-ZD%20%22Skrezhet%22
- [brem] US Army ODIN, BREM-D (1989) (official): https://odin.t2com.army.mil/WEG/Asset/BREM-D_Russian_Armored_Maintenance-Recovery_Vehicle/1000
- [nona] US Army ODIN, BMD/2S9 family; public appearance May 1985 (official): https://odin.t2com.army.mil/WEG/Asset/b1447072e14ed6b9d1ebd84a63a19845
- [uaz] US Army ODIN, UAZ-452A family (official): https://odin.t2com.army.mil/WEG/Asset/UAZ-452A_Russian_4x4_Ambulance
- [uaz469] GAZ/UAZ historical account (secondary): https://www.gaz69.org/gaz/HistoryEN.html
- [gaz] US Army ODIN, GAZ-66 (official): https://odin.t2com.army.mil/WEG/Asset/GAZ-66_Russian_4x4_Light_Utility_Truck
- [zu] Magnum-X, radzieckie działa przeciwlotnicze (secondary): https://dtd-pfsbo-slc-ppl-dsp-eu-west-1.prod.bo.tim.aws.europoltech.magnum-x.pl/artykul/radzieckie-dziala-holowane-19451990-czesc-3-armaty-przeciwlotnicze
- [strela] 9K34 Strela-3 chronology (secondary): https://weaponsystems.net/system/763-9K34%2BStrela-3
- [mi8] Russian museum collection, Mi-8T (museum): https://ar.culture.ru/en/subject/voenno-transportnyy-vertolyot-mi-8t
- [mi24] Historical airframe record, Mi-24D delivered 1978 (secondary): https://www.helicopter-database.de/data-aircraft-history.php?MainType=MIL24ED&cn=B4001
- [a10] USAF fact sheet, A-10A operational 1977 (official): https://www.holloman.af.mil/About/Fact-Sheets/Display/Article/164232/a-10-thunderbolt-ii/
- [ranksUS] US enlisted titles of grade, chronology (secondary): https://www.ncohistory.com/documents/Enlisted_rank_1958-2011.pdf
- [ranksVDV] Soviet ranks historical overview (secondary): https://en.wikipedia.org/wiki/Military_ranks_of_the_Soviet_Union_%281955%E2%80%931991%29

Źródła wtórne i późniejsze retrospekcje nie stanowią dowodu rzeczywistego przydziału 1985; w szczególności FM 100-2-3 z 1991 służy wyłącznie jako kontekst. Wiele pozycji to abstrakcyjne role i nie ma potwierdzonego etatu. PDF CMH odczytano tekstowo, próba screenshotu nie powiodła się. Nie pobierano grafik ani modeli.

## Weryfikacja
Sprawdzono programowo kompletność zbioru ID: 43 legacy + 9 pending = 52, unikalność i odwołania do źródeł. Decyzje: {"retain":34,"rename":6,"restricted":1,"exclude":2,"candidate":9}. Walidator repozytorium: node simulation/tests/aw05.test.js. Nie przeprowadzano nowych meczów ani regresji runtime (brak zmian kodu wykonawczego). W tej sesji walidacja danych wykonana w JS; zapisany test Node nie był uruchomiony osobno.

## Otwarte
- exact 1985 battalion TOE
- all 31 legacy weapon profile variants (canonical full game-data not in repository)
- all eight legacy support allocations (full source not in repository)
- historical exact crew sizes and specialist qualifications
- full aviation availability month
- historical camouflage and insignia
- multiethnic fictional Soviet names; no automatic rank change
- AW-06 functional and pricing validation

AW-06: uzupełnić źródła brakujących wariantów i obsad, zastosować nazwy i decyzje z audytu w osobnej wersji katalogu, sprawdzić pełny plik game-data.json z archiwum AW-00, przygotować karty kandydatów dopiero po dopuszczeniu. Nie deklarować pełnego audytu 31 profili uzbrojenia lub 8 przydziałów bez ich źródłowych danych. Nie rozszerzać legacy o równoległy zapis zasobów. AW-01/AW-33 pozostają bramkami integracyjnymi.
