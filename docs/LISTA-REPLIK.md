# Lista replik do zrobienia

Kontrolna lista całej wymiany modeli z [etapu 14](PLAN-GRAFIKI-WALDPASS.md). Wzór jakości: strzelec WDW. Kolejność rozdziałów to kolejność pracy.

`[x]` w grze · `[~]` zbudowane, czeka na wypiek, test lub wstawienie · `[ ]` do zrobienia

**Zasada:** każda rzecz widoczna na modelu (także buty, czapki, torby) jest budowana w Kuźni Replik ze zdjęć i wymiarów. Gotowe kształty z zestawu postaci służą najwyżej jako manekin.

**Zrobione znaczy:** źródła zapisane w przepisie, obejrzane z bliska i z kamery gry, klipy bez nieopisanych odrzuceń, import bez błędów, testy przechodzą, obraz pokazany.

## 1. Buchanka

- [x] `su_uaz_med` UAZ-452A z rysunku fabrycznego (39,6 tys. trójkątów; obrys boku i przodu pokrywa się z rysunkiem)

## 2. Ubiór i wyposażenie żołnierzy

Nakrycia głowy
- [~] boonie USA (miękkie, falujące rondo, taśma z pętelkami)
- [~] czapka polowa BDU
- [~] czapka z daszkiem starszego wzoru (OG-107)
- [ ] hełm M1 w pokrowcu (starsze wyposażenie)
- [~] panama polowa ZSRR, wymiana także w przyjętym `vdv_rifle_v2`
- [~] beret WDW
- [~] pilotka i czapka „afganka"
- [ ] hełmofon czołgisty dla załóg, jeśli będą widoczne
- [x] SSz-68
- [~] hełm PASGT

Buty
- [~] adidasy: jeden wzór zachodni, jeden radziecki lub czechosłowacki z epoki
- [~] trampki
- [~] buty skórzane USA (dziś kształt z zestawu, z malowanymi sznurówkami)
- [~] buty wysokie WDW (sprawdzić, czy też z zestawu)

Ubranie
- [~] BDU M81, kamizelka PASGT, oporządzenie ALICE
- [~] starszy mundur OG-107 (próba)
- [~] kurtka M65 (próba)
- [ ] bluza dresowa i sweter, z prawdziwym ściągaczem i kapturem lub kołnierzem
- [~] spodnie luźno na bucie zamiast w cholewie
- [~] KZS i starszy mundur ZSRR
- [~] tielniaszka jako sama koszulka pod rozpiętą bluzą
- [ ] kurtka zimowa lub waciak ZSRR

Dodatki ról
- [~] radio PRC-77, plecak, torby medyka, bandoliery, skrzynki amunicji, kamizelka granatów, pocisk Dragon, granaty moździerzowe, torba z ładunkiem, lornetka, mapnik, kabura; gotowe drobiazgi postoju: papierosy, konserwy, łyżka, mapa
- [~] radio R-159 lub R-148, torba medyka ZSRR, RD-54, zasobniki RPG i Fagota, torba sapera, wykrywacz min
- [ ] okulary, zegarek, rękawice

## 3. Drużyny bez klonów

- [~] USA: skład bez powtórzeń zapisany w `assets/squad-compositions.json`
- [~] ZSRR: usunąć powtórzenia (`vdv_rifle` ×2, `vdv_assault` ×2, `vdv_engineer` ×2)
- [ ] sceny drużyn przebudowane i obejrzane, każda osobno

W każdej drużynie: ktoś w starszym mundurze albo bluzie, ktoś w butach sportowych i spodniach na bucie, ktoś w czapce zamiast hełmu, różne twarze i wzrost.

## 4. Żołnierze USA

- [x] w hełmach: `us_rifle`, `us_rifle_v2`, `us_rifle_v5`, `us_rifle_v6`, `us_cmd`, `us_medic`, `us_engineer`, `us_mg`, `us_assault_mg`, `us_mg_asst`, `us_grenadier`, `us_assault`, `us_mortar`, `us_mortar_loader`, `us_tow`, `us_dragon`, `us_aa`
- [x] z własnymi nakryciami i butami: `us_rifle_v3`, `us_rifle_v4`, `us_sl`, `us_spotter`, `us_scout`, `us_sniper`, `us_medic_v2`, `us_engineer_v2`, `us_at_loader`

Broń: [x] M16A1, M203, M60, M21, Dragon, Stinger, TOW, M224 (z obsługą w `CrewWeapon.gd`) · [ ] pistolet M1911A1, granaty

## 5. Żołnierze WDW

- [x] `vdv_rifle`, `vdv_rifle_v2`, `vdv_rifle_v3`
- [x] `vdv_sl`, `vdv_cmd`, `vdv_assault`, `vdv_mg`, `vdv_mg_asst`, `vdv_sniper`, `vdv_spotter`, `vdv_scout`, `vdv_medic`, `vdv_engineer`, `vdv_fagot`, `vdv_at_loader`, `vdv_aa`, `vdv_mortar`, dodatkowe odmiany do drużyn

Broń: [x] AK-74 · [x] RPKS-74, PKM, SWD, Strzała-3, Fagot 9K111, Podnos 2B14 · [x] RPG-16 (strzelec `vdv_rpg` w drużynie desantników; ciężki strzał oddaje on, a nie przypadkowy strzelec) · [ ] AKS-74, GP-25, RPG-18, PM

## 6. Działa

- [~] `vdv_d30` D-30 na trzech ogonach (z rysunku bocznego, 14,4 tys. trójkątów)
- [~] `vdv_zu` ZU-23-2 na podporach (14,1 tys.)
- [~] `us_art` M102 na podstawie ogniowej (13,1 tys.)

## 7. Pojazdy wojskowe

- [~] `su_uaz`, `su_uaz_c2`, `su_uaz_recon` UAZ-469B z plandeką (z rysunku wymiarowego i zdjęć, 27–28 tys.)
- [~] `su_gaz` GAZ-66 z plandeką, `su_gaz_c2` i `su_gaz_service` z budą KUNG (z rysunku fabrycznego, 33 tys.)
- [~] `su_bmd1`, `su_bmd1k` (z rysunku czterech rzutów, 50 tys.), `su_btrd`, `su_btrd_supply` (kadłub BMD wydłużony, nadbudówka ze zdjęć, 52 tys.)
- [~] `us_m151` M151A2 z budą bez drzwi (ze zdjęcia z boku, 24 tys.)
- [~] `us_m35` M35A2, `us_m35_c2` i `us_m35_service` z budą M109 (z rysunku czterech rzutów, 46 tys.)

## 8. Śmigłowce

- [x] `us_uh60`, `us_uh60_c2`, `us_uh60_med`: UH-60A z rysunku 1:72
- [x] `us_ah1s`: AH-1S z rysunku AH-1F, 8 TOW i dwa zasobniki 70 mm
- [x] `us_oh58a`: OH-58A z przekrojów OH-58D i zdjęć
- [x] `us_ch47c`: CH-47C z rysunku fabrycznego Boeing 145X1001, opuszczana rampa
- [x] `su_mi24`: Mi-24D z rysunków z przekrojami, UB-32, 9M17P
- [x] `su_mi8`, `su_mi8_med`: Mi-8T, śmigło ogonowe po prawej, wersja sanitarna z rampą (rampa umowna, prawdziwy ma drzwi muszlowe)

## 9. Cywile i budynki w Waldpass

- [x] Golf I, Golf II, Mercedes W123, Volkswagen T3 osobowy i furgon, auto w naprawie: z rysunków, 14 odmian koloru rozdzielanych po miejscu (9,5–12 tys. trójkątów, z daleka 3,5–4,5 tys.)
- [x] ciągnik Ferguson TE20 z rysunku w czterech rzutach (12 tys.)
- [x] przyczepa rolnicza jednoosiowa, z drewnem albo ze słomą (`props/trailer.py`)
- [x] wystrój wszystkich 28 typów budynków (`props/village.py`): rynny z rurami, płatwie i rama szczytu, gąsiory, śniegołapy, szprosy i opaski okien, kwiaty, anteny; kościół z zegarami, łukami i kulą pod krzyżem, szkoła i świetlica z gzymsami, zegarem i okiennicami strychu, gospoda z narożnikami, stodoły z wrotami
- [x] drobiazgi przy ścianach: rowery, ławki, drewno pod okapem, skrzynka i budka Bundespost
- [x] tynk bez powtarzających się plam (`house_finish.gdshader`)

Budynki zmieniają tylko wygląd. Obrys, wysokość i siatka widoczności zostają bez zmian.

## 10. Na koniec

- [x] ikony pojazdów i śmigłowców (`godot/tools/bake_unit_icons.gd`)
- [x] ikony drużyn z nowymi żołnierzami
- [x] kamuflaż MERDC na pojazdach USA i wspólny kurz, zacieki i spłowienie wszystkich pojazdów (`ReplicaFinish.gd`)
- [x] błoto, kurz i spłowienie mundurów, u każdego w innym stopniu (`SoldierWear.gd`)
- [ ] pomiar klatek na prawdziwej karcie graficznej i ewentualne lżejsze wersje

## Obsługa dział (prośba użytkownika)

- [x] ludzie przy M102, D-30 i ZU-23-2: celowniczy, ładowniczy, dowódca działa, amunicyjny
- [x] ruchy ładowania i celowania zgrane z szybkostrzelnością działa i chwilą strzału
- [x] marsz: obsługa pcha działo za koła i ogony; w transporcie działo znika razem z ludźmi
- [x] straty: trafiony pada przy dziale, a jego robotę przejmuje amunicyjny albo dowódca
- [x] Stinger, Strzała-3 i Dragon leżą na barku, nie pod pachą; na leżąco wchodzą jeszcze w mundur do 5 cm, przy upadku poległego przez moment do 16 cm (odstępstwa w przepisach)
- [x] celowniczowie TOW, Fagota i moździerzy klęczą lub leżą przy rozstawionej broni z dłońmi na uchwytach (`CrewWeapon.gd`, test `crew_weapon_test.gd`); po śmierci broń przejmuje następca
- [x] uchwyty rąk i pochylenie przy pchaniu działa
