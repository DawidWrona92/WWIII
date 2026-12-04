# AW-06 — szczegółowe karty jednostek ALPENFRONT: 1985

Data: 2026-12-04. Baza 802eee9d68953469ac0529114be02512a27a45bd. **Projekt kart i wykonywalne, czyste testy kontraktu domenowego; nie zintegrowane jednostki bojowe.** Zakres USA/ZSRR; ČSLA i ALPINE pozostają odłożone. Zamrożony katalog AW-05 nie jest rozszerzany. 24 rekordy pojazdów/śmigłowców, 26 pieszych/holowanych, 50 kart. Nie przywrócono hold/exclude. Karty pojazdów używają kanonicznych ID AW-05.3; legacyCardIds umożliwia przyszłą migrację bez duplikatów.

## Reguły
- Każda karta ma imienną obsadę (stanowiska do generatora AW-03.1), rodzinę wyposażenia, warunki akcji według faktycznie zdolnych i kwalifikowanych osób, skończone lokalne zasoby, role, ograniczenia i co najmniej jednego partnera. Nie zatwierdza historycznych etatów ani profili uzbrojenia. Wyposażenie indywidualne specjalistów pozostaje jawnie niepotwierdzone, a rodziny broni nie są profilami wykonawczymi.
- Liczebności i pojemności są **parametrami projektowymi gry**, nie danymi fizycznymi. Pasażerowie nie są załogą. BMD-1: 3 stanowiska i 4 dodatkowe miejsca w tej projekcji; pełna 6-osobowa drużyna nie mieści się bez jawnego podziału, nie liczymy tej samej osoby dwukrotnie. Źródła różnie liczą dowódcę/demontujących; wymaga rozstrzygnięcia przed certyfikacją. BTR-D: 3 stanowiska, 8 miejsc gry. UH-60A: 3 stanowiska, 11 miejsc gry (CRS opisuje 3+11); medyczna i C2 konfiguracja mają własne stanowiska i zajmują tę samą pulę kadłubów. Mi-24D: bez przewozu pasażerów w tej roli gry, nie twierdzenie o historycznej kabinie. D-30/M102/ZU są holowane, nie samobieżne.
- A/X/F/B/M to abstrakcyjne kredyty akcji zwykłej/specjalnej/ruchu/inżynierii/medycznej. Nie są nabojami, pociskami, litrami ani fizycznymi danymi. F kosztuje przy zatwierdzonej akcji ruchu, nie co tick. Brak automatycznego uzupełniania. Cargo jest odrębnym skończonym magazynem; nie zamienia się w stock bez transakcji logistycznej AW-09. Budowa, naprawa, wsparcie, stabilizacja nie generują ludzi i sprzętu. Koszty są próbkami do testu bramki, nie kalibracją balansu.
- P/W/C/O = maksima pasażerów/rannych/ładunku/celów. S = wspólny limit przestrzeni gry. Jeden pasażer=1, ranny=2, jednostka ładunku=1, cel=2. Wszystkie maksima nie sumują się niezależnie. Extraction tylko jawnie uprawniony pojazd naziemny i faktyczne dostarczenie celu; żaden śmigłowiec nie punktuje. Medycyna, dowodzenie, ładunek i przewóz nie dają dodatkowych egzemplarzy.
- `evaluateAction` sprawdza wyłącznie warunki konieczne lokalnego kontraktu, zwraca deltę zasobu jako propozycję, niczego nie wykonuje. `checkLoad` sprawdza wyłącznie ilości i wspólną przestrzeń. Nie sprawdza odległości, unikatowych ID pasażerów, rzeczywistej obecności, blokady dwóch równoczesnych akcji, celów, LOS, trasy, obrażeń i czasu. To zadania adapterów AW-07–27 i autorytatywnego VersionedStore. Nie stosować wyniku jako samodzielnej autoryzacji walki.
- Wszystkie rekordy pozostają combatReady=false i callable=false. Nie zmieniono cen, przydziałów ani liczebności manifestów AW-05.1, nawet gdy proponowana obsada się różni. Wdrożenie wymaga jawnego przeliczenia manifestu i kwalifikacji w AW-08/AW-13 oraz wspólnej puli pojazdów. Nie ma mechanizmu automatycznej zmiany konfiguracji. Nie przeprowadzano meczów balansu.

## Zestawienie kart
| ID | Nazwa | Obsada | Stanowiska | P/W/C/O | Zasoby | Akcje |
|---|---|---:|---|---|---|---|
| us_rifle | Rifle Squad (M16A1) | 9 | SL ×1, TL ×2, Automatic Rifleman ×2, Grenadier ×2, Rifle ×2 | 0/0/0/0 (S 0) | A8 X4 | capture, engage, special |
| us_scout | Scout Team | 4 | Lead ×1, Observer ×1, Scout ×2 | 0/0/0/0 (S 0) | A8 | observe, capture, engage |
| us_assault | Reinforced Rifle Detachment | 8 | SL ×1, Rifle ×4, Grenadier ×2, MG ×1 | 0/0/0/0 (S 0) | A8 X4 | capture, engage, special, support_fire |
| us_mg | M60 Team | 3 | Gunner ×1, Assistant ×1, Ammo ×1 | 0/0/0/0 (S 0) | A6 | support_fire, engage |
| us_sniper | M21 Marksman Team | 2 | Marksman ×1, Observer ×1 | 0/0/0/0 (S 0) | A6 | observe, engage |
| us_dragon | Dragon Team | 3 | Gunner ×1, Assistant ×1, Security ×1 | 0/0/0/0 (S 0) | A6 X4 | special, engage |
| us_tow | TOW Team | 3 | Gunner ×1, Assistant ×1, Lead ×1 | 0/0/0/0 (S 0) | X4 | special |
| us_aa | Stinger Basic Team | 2 | Gunner ×1, Assistant ×1 | 0/0/0/0 (S 0) | X4 | air_defense |
| us_mortar | M224 Team | 4 | Lead ×1, Gunner ×1, Loader ×1, Ammo ×1 | 0/0/0/0 (S 0) | X4 | indirect, smoke |
| us_engineer | Engineer Detachment | 5 | Lead ×1, Engineer ×3, Rifle ×1 | 0/0/0/0 (S 0) | A8 B6 | build, repair, engage |
| us_medic | Aid Team | 3 | Medic ×2, Escort ×1 | 0/0/0/0 (S 0) | A8 M4 | stabilize, engage |
| us_cmd | Command Group | 4 | Officer ×1, Radio ×1, NCO ×1, Escort ×1 | 0/0/0/0 (S 0) | A8 | command, engage |
| us_art | M102 Battery Element | 6 | Lead ×1, Gunner ×1, Loader ×2, Ammo ×2 | 0/0/0/0 (S 0) | X4 | indirect, smoke |
| us_m151 | M151A2 MUTT | 2 | Driver ×1, Assistant ×1 | 2/0/2/0 (S 2) | F12 | drive, load, unload |
| us_m35 | M35A2 cargo truck | 2 | Driver ×1, Assistant ×1 | 12/2/12/2 (S 12) | F12 | drive, load, unload, deliver, extract, tow |
| us_m35_service | M35A2 — maintenance / service load | 3 | Driver ×1, Technician ×2 | 2/0/8/0 (S 8) | F12 B6 | drive, load, unload, repair, service |
| us_m35_c2 | M35A2 — command transport | 4 | Driver ×1, Officer ×1, Radio ×1, NCO ×1 | 2/0/3/0 (S 3) | F12 | drive, load, unload, command |
| us_uh60 | UH-60A Black Hawk | 3 | Pilot ×1, Copilot ×1, Crew chief ×1 | 11/2/6/0 (S 11) | F8 | fly, load, unload |
| us_uh60_c2 | UH-60A — C2 mission | 5 | Pilot ×1, Copilot ×1, Crew chief ×1, Officer ×1, Radio ×1 | 2/0/2/0 (S 2) | F8 | fly, command, load, unload |
| us_uh60_med | UH-60A — MEDEVAC mission | 4 | Pilot ×1, Copilot ×1, Crew chief ×1, Medic ×1 | 0/4/0/0 (S 8) | F8 M4 | fly, load, unload, stabilize, evacuate |
| us_ch47c | CH-47C Chinook | 4 | Pilot ×1, Copilot ×1, Crew chief ×1, Loadmaster ×1 | 24/4/24/0 (S 24) | F8 | fly, load, unload, deliver |
| us_ah1s | AH-1S Cobra | 2 | Pilot ×1, Gunner ×1 | 0/0/0/0 (S 0) | A6 X4 F8 | fly, engage, special |
| us_oh58a | OH-58A Kiowa | 2 | Pilot ×1, Observer ×1 | 0/0/0/0 (S 0) | F8 | fly, observe |
| vdv_rifle | Desantniki | 6 | SL ×1, Rifle ×3, Grenadier ×1, MG ×1 | 0/0/0/0 (S 0) | A8 X4 | capture, engage, special |
| vdv_scout | Razvedka | 4 | Lead ×1, Observer ×1, Scout ×2 | 0/0/0/0 (S 0) | A8 | observe, capture, engage |
| vdv_assault | Reinforced Desantniki Detachment | 7 | SL ×1, Rifle ×3, Grenadier ×2, MG ×1 | 0/0/0/0 (S 0) | A8 X4 | capture, engage, special, support_fire |
| vdv_mg | PKM Team | 3 | Gunner ×1, Assistant ×1, Ammo ×1 | 0/0/0/0 (S 0) | A6 | support_fire, engage |
| vdv_sniper | SVD Team | 2 | Marksman ×1, Observer ×1 | 0/0/0/0 (S 0) | A6 | observe, engage |
| vdv_fagot | Fagot Team | 3 | Gunner ×1, Assistant ×1, Security ×1 | 0/0/0/0 (S 0) | A6 X4 | special, engage |
| vdv_aa | Strela-3 Team | 2 | Gunner ×1, Assistant ×1 | 0/0/0/0 (S 0) | X4 | air_defense |
| vdv_mortar | 82 mm Mortar Team | 4 | Lead ×1, Gunner ×1, Loader ×1, Ammo ×1 | 0/0/0/0 (S 0) | X4 | indirect, smoke |
| vdv_engineer | Sapper Detachment | 5 | Lead ×1, Sapper ×3, Rifle ×1 | 0/0/0/0 (S 0) | A8 B6 | build, repair, engage |
| vdv_medic | Medical Team | 3 | Medic ×2, Escort ×1 | 0/0/0/0 (S 0) | A8 M4 | stabilize, engage |
| vdv_cmd | Command Group | 4 | Officer ×1, Radio ×1, NCO ×1, Escort ×1 | 0/0/0/0 (S 0) | A8 | command, engage |
| vdv_zu | ZU-23-2 Team | 4 | Gunner ×1, Assistant ×1, Ammo ×2 | 0/0/0/0 (S 0) | A6 | air_defense, support_fire |
| vdv_d30 | D-30 | 6 | Lead ×1, Gunner ×1, Loader ×2, Ammo ×2 | 0/0/0/0 (S 0) | X4 | indirect, smoke |
| su_uaz | UAZ-469 | 2 | Driver ×1, Assistant ×1 | 2/0/2/0 (S 2) | F12 | drive, load, unload |
| su_uaz_recon | UAZ-469 — reconnaissance transport | 3 | Driver ×1, Observer ×1, Scout ×1 | 1/0/1/0 (S 1) | F12 | drive, observe, load, unload |
| su_uaz_c2 | UAZ-469 — command transport | 3 | Driver ×1, Officer ×1, Radio ×1 | 0/0/0/0 (S 0) | F12 | drive, command |
| su_uaz_med | UAZ-452A ambulance | 2 | Driver ×1, Medic ×1 | 0/2/0/0 (S 4) | F12 M4 | drive, load, unload, stabilize, evacuate |
| su_gaz | GAZ-66 (older family; reference -01) | 2 | Driver ×1, Assistant ×1 | 12/2/12/2 (S 12) | F12 | drive, load, unload, deliver, extract, tow |
| su_gaz_service | GAZ-66 — technical support load | 3 | Driver ×1, Technician ×2 | 2/0/8/0 (S 8) | F12 B6 | drive, load, unload, repair, service |
| su_gaz_c2 | GAZ-66 — command / service transport | 4 | Driver ×1, Officer ×1, Radio ×1, NCO ×1 | 2/0/3/0 (S 3) | F12 | drive, command, load, unload |
| su_bmd1 | BMD-1 | 3 | Driver ×1, Gunner ×1, Commander ×1 | 4/0/0/0 (S 4) | A6 X4 F12 | drive, engage, special, load, unload, observe |
| su_bmd1k | BMD-1K | 6 | Driver ×1, Gunner ×1, Commander ×1, Radio ×1, Officer ×1, Assistant ×1 | 0/0/0/0 (S 0) | F12 | drive, command, observe |
| su_btrd | BTR-D | 3 | Driver ×1, Commander ×1, Gunner ×1 | 8/2/2/0 (S 8) | A6 F12 | drive, load, unload, engage |
| su_btrd_supply | BTR-D — supply load | 3 | Driver ×1, Commander ×1, Assistant ×1 | 0/0/10/2 (S 10) | F12 | drive, load, unload, deliver, extract |
| su_mi8 | Mi-8T | 3 | Pilot ×1, Copilot ×1, Crew chief ×1 | 16/2/12/0 (S 16) | F8 | fly, load, unload, deliver |
| su_mi8_med | Mi-8T — medical transport mission | 4 | Pilot ×1, Copilot ×1, Crew chief ×1, Medic ×1 | 0/4/0/0 (S 8) | F8 M4 | fly, load, unload, stabilize, evacuate |
| su_mi24 | Mi-24D | 3 | Pilot ×1, Gunner ×1, Technician ×1 | 0/0/0/0 (S 0) | A6 X4 F8 | fly, engage, special |

## Szczegółowe role, zależności i wyposażenie

### Rifle Squad (M16A1) (us_rifle)
- Pochodzenie: US101, historical; pula: nie dotyczy.
- Rola: Podstawowa piechota: zajmowanie i utrzymanie celów, liczna obsada.
- Ograniczenia: Brak samodzielnej zdolności ciężkiego transportu i obsługi technicznej.
- Wyposażenie: M16A1; M203 (Grenadier). 9-osobowa obsada projektowa według struktury okresu przejściowego
- Partnerzy w grze: us_m151, us_uh60, us_m35, us_mg, us_dragon.
- Warunki akcji: capture (1×SL lub 1×TL lub 1×Rifle) → AW-15/16; engage (1×Rifle lub 1×Automatic Rifleman lub 1×TL lub 1×SL, A1) → AW-24/27; special (1×Grenadier, X1) → AW-24/27.

### Scout Team (us_scout)
- Pochodzenie: US101, design; pula: nie dotyczy.
- Rola: Dostarcza kontakt rozpoznawczy bez automatycznego wykrycia wszystkiego.
- Ograniczenia: Mała obsada; nie zastępuje piechoty liniowej.
- Wyposażenie: M16A1; wyposażenie obserwacyjne (abstrakcja). rola gry, nie odrębny etat
- Partnerzy w grze: us_rifle, us_mortar, us_oh58a.
- Warunki akcji: observe (1×Observer lub 1×Scout) → AW-19/20; capture (1×Lead lub 1×Scout) → AW-15/16; engage (1×Scout lub 1×Lead, A1) → AW-24/27.

### Reinforced Rifle Detachment (us_assault)
- Pochodzenie: US101, design; pula: nie dotyczy.
- Rola: Wzmocniony oddział do zadań piechoty, większa różnorodność wyposażenia.
- Ograniczenia: Wymaga więcej zasobów i przewozu; bez premii do wyniku.
- Wyposażenie: M16A1; M203; M60 (przydział projektowy). rola gry, nie odrębny etat
- Partnerzy w grze: us_mg, us_engineer, us_m35.
- Warunki akcji: capture (1×SL lub 1×Rifle) → AW-15/16; engage (1×Rifle lub 1×MG, A1) → AW-24/27; special (1×Grenadier, X1) → AW-24/27; support_fire (1×MG, A2) → AW-24/27.

### M60 Team (us_mg)
- Pochodzenie: US101, historical; pula: nie dotyczy.
- Rola: Długotrwałe wsparcie piechoty w modelu gry.
- Ograniczenia: Bez operatora nie działa; bez pomocnika traci akcję zespołową.
- Wyposażenie: M60; broń osobista załogi: do weryfikacji. sprzęt epoki
- Partnerzy w grze: us_rifle, us_m35.
- Warunki akcji: support_fire (1×Gunner + 1×Assistant, A2) → AW-24/27; engage (1×Gunner, A1) → AW-24/27.

### M21 Marksman Team (us_sniper)
- Pochodzenie: US101, historical; pula: nie dotyczy.
- Rola: Precyzyjne wsparcie i obserwacja w modelu gry.
- Ograniczenia: Mały zespół, mały zapas, nie zastępuje drużyny liniowej.
- Wyposażenie: M21; broń obserwatora do weryfikacji. nie M24
- Partnerzy w grze: us_scout, us_rifle.
- Warunki akcji: observe (1×Observer) → AW-19/20; engage (1×Marksman, A1) → AW-24/27.

### Dragon Team (us_dragon)
- Pochodzenie: US101, historical; pula: nie dotyczy.
- Rola: Wyspecjalizowane wsparcie przeciwpancerne w grze.
- Ograniczenia: Skończone X; bez obsługi lub zaopatrzenia traci główną funkcję.
- Wyposażenie: Dragon; M16A1 (Security, projekt). sprzęt epoki
- Partnerzy w grze: us_rifle, us_m35.
- Warunki akcji: special (1×Gunner + 1×Assistant, X1) → AW-24/27; engage (1×Security, A1) → AW-24/27.

### TOW Team (us_tow)
- Pochodzenie: US101, historical; pula: nie dotyczy.
- Rola: Odrębne specjalistyczne wsparcie, przenoszone jako zespół.
- Ograniczenia: Potrzebuje transportu i zaopatrzenia; brak automatycznego montażu na MUTT.
- Wyposażenie: TOW (wariant otwarty); osobista broń do weryfikacji. sprzęt epoki; podwariant otwarty
- Partnerzy w grze: us_m35, us_rifle, us_scout.
- Warunki akcji: special (1×Gunner + 1×Assistant, X1) → AW-24/27.

### Stinger Basic Team (us_aa)
- Pochodzenie: US101, historical; pula: nie dotyczy.
- Rola: Wspiera własne lotnictwo i wojska naziemne w mechanice OPL.
- Ograniczenia: Brak trwałej strefy nietykalności; zapas skończony.
- Wyposażenie: Stinger Basic; broń osobista do weryfikacji. sprzęt epoki
- Partnerzy w grze: us_rifle, us_m35.
- Warunki akcji: air_defense (1×Gunner + 1×Assistant, X1) → AW-11/27.

### M224 Team (us_mortar)
- Pochodzenie: US101, historical; pula: nie dotyczy.
- Rola: Wsparcie pośrednie i dym jako osobna akcja gry.
- Ograniczenia: Potrzebuje obserwacji i dostaw; nie generuje darmowej amunicji.
- Wyposażenie: M224; osobista broń do weryfikacji. sprzęt epoki
- Partnerzy w grze: us_scout, us_m35.
- Warunki akcji: indirect (1×Gunner + 1×Loader, X1) → AW-14/27; smoke (1×Gunner + 1×Loader, X1) → AW-14/27.

### Engineer Detachment (us_engineer)
- Pochodzenie: US101, design; pula: nie dotyczy.
- Rola: Budowa i obsługa infrastruktury dzięki skończonym materiałom.
- Ograniczenia: Nie wytwarza materiałów, nie przywraca zniszczonego sprzętu.
- Wyposażenie: M16A1; zestaw inżynieryjny (abstrakcja). rola gry
- Partnerzy w grze: us_m35, us_m35_service, us_rifle.
- Warunki akcji: build (2×Engineer, B2) → AW-07/09; repair (1×Engineer, B1) → AW-09/13; engage (1×Rifle lub 1×Lead, A1) → AW-24/27.

### Aid Team (us_medic)
- Pochodzenie: US101, design; pula: nie dotyczy.
- Rola: Zachowuje ograniczony personel poprzez medyczną akcję gry.
- Ograniczenia: Nie przywraca poległych; potrzebuje transportu i dalszego leczenia.
- Wyposażenie: Wyposażenie medyczne; M16A1 (Escort, projekt). rola gry
- Partnerzy w grze: us_uh60_med, us_m35, us_cmd.
- Warunki akcji: stabilize (1×Medic, M1) → AW-12; engage (1×Escort, A1) → AW-24/27.

### Command Group (us_cmd)
- Pochodzenie: US101, design; pula: nie dotyczy.
- Rola: Warunek organizowania dowodzenia i przyjęcia rozkazów/dostaw.
- Ograniczenia: Nie produkuje RP, ludzi ani sprzętu; utrata obsady ogranicza funkcję.
- Wyposażenie: Łączność epoki; M16A1 (Escort, projekt). rola gry
- Partnerzy w grze: us_m35_c2, us_uh60_c2, us_rifle.
- Warunki akcji: command (1×Officer + 1×Radio) → AW-07; engage (1×Escort, A1) → AW-24/27.

### M102 Battery Element (us_art)
- Pochodzenie: US101, historical; pula: nie dotyczy.
- Rola: Cięższe wsparcie pośrednie w skończonej puli.
- Ograniczenia: Potrzebuje osobnego transportu; nie przemieszcza się jak pojazd samobieżny.
- Wyposażenie: M102; sprzęt holowany, nie pojazd. przydział dywizyjny, nie pełna bateria
- Partnerzy w grze: us_m35, us_scout.
- Warunki akcji: indirect (1×Gunner + 2×Loader, X2) → AW-14/27; smoke (1×Gunner + 2×Loader, X2) → AW-14/27.

### M151A2 MUTT (us_m151)
- Pochodzenie: US101, historical; pula: us_m151.
- Rola: Lekki transport małego zespołu lub zaopatrzenia.
- Ograniczenia: Nie przewozi całej drużyny; nie zastępuje ciężarówki.
- Wyposażenie: M151A2 bez automatycznego uzbrojenia specjalnego; broń załogi do weryfikacji. Basic light utility/liaison transport. No automatically mounted special weapons.
- Partnerzy w grze: us_rifle, us_scout, us_m35.
- Warunki akcji: drive (1×Driver, F1) → AW-09/11; load (1×Driver) → AW-09/10; unload (1×Driver) → AW-09/10.

### M35A2 cargo truck (us_m35)
- Pochodzenie: US101, historical; pula: us_m35.
- Rola: Uniwersalny transport i podstawowy nośnik zasobów oraz celów Extraction.
- Ograniczenia: Ładunek konkuruje z miejscami; nie tworzy zapasów, bez obsługi traci dostawy.
- Wyposażenie: M35A2 cargo; brak automatycznej broni pokładowej. Common ground transport, cargo and Extraction carrier. Existing M35 card refined to A2 for design.
- Partnerzy w grze: us_engineer, us_rifle, us_art.
- Warunki akcji: drive (1×Driver, F1) → AW-09/11; load (1×Driver) → AW-09/10; unload (1×Driver) → AW-09/10; deliver (1×Driver + 1×Assistant) → AW-09; extract (1×Driver + 1×Assistant) → AW-15; tow (1×Driver + 1×Assistant) → AW-09/11.

### M35A2 — maintenance / service load (us_m35_service)
- Pochodzenie: US101, design; pula: us_m35.
- Rola: Mobilna obsługa i naprawa sprawnych, uszkodzonych egzemplarzy.
- Ograniczenia: Nie odzyskuje bezpowrotnie utraconych; zabiera kadłub z puli M35.
- Wyposażenie: M35A2; zestaw techniczny i materiały (abstrakcja). Mission configuration of the same cargo chassis, not a dedicated factory workshop. Cargo and personnel consume finite allocation.
- Partnerzy w grze: us_m35, us_engineer, us_m35_c2.
- Warunki akcji: drive (1×Driver, F1) → AW-09/11; load (1×Driver) → AW-09/10; unload (1×Driver) → AW-09/10; repair (1×Technician, B1) → AW-09/13; service (2×Technician, B2) → AW-09/13.

### M35A2 — command transport (us_m35_c2)
- Pochodzenie: US101, design; pula: us_m35.
- Rola: Naziemna alternatywa dla mobilnego dowództwa lotniczego.
- Ograniczenia: Nie stanowi nowej puli ciężarówek; wymaga rzeczywistej obsady i zaplecza.
- Wyposażenie: M35A2; konfiguracja łączności (projekt). Ground command transport configuration; no invented electronics model. Shares finite M35 pool.
- Partnerzy w grze: us_cmd, us_m35, us_rifle.
- Warunki akcji: drive (1×Driver, F1) → AW-09/11; load (1×Driver) → AW-09/10; unload (1×Driver) → AW-09/10; command (1×Officer + 1×Radio) → AW-07.

### UH-60A Black Hawk (us_uh60)
- Pochodzenie: US101, historical; pula: us_uh60.
- Rola: Przewozi pełną drużynę gry, zachowuje osoby i ich wyposażenie.
- Ograniczenia: Nie punktuje Extraction; lot i ładunek ograniczone, brak darmowych dostaw.
- Wyposażenie: UH-60A; pokładowy wariant uzbrojenia otwarty, brak zatwierdzonego profilu. Core divisional platform documented from 1979.
- Partnerzy w grze: us_rifle, us_ch47c, us_aa.
- Warunki akcji: fly (1×Pilot + 1×Copilot, F1) → AW-10; load (1×Crew chief) → AW-09/10; unload (1×Crew chief) → AW-09/10.

### UH-60A — C2 mission (us_uh60_c2)
- Pochodzenie: US101, design; pula: us_uh60.
- Rola: Mobilne dowództwo i punkt przyjęcia istniejących przydziałów po spełnieniu reguł AW-07.
- Ograniczenia: Nie produkuje posiłków, nie wykonuje dowodzenia w locie bez zatwierdzenia adaptera.
- Wyposażenie: UH-60A; łączność zadaniowa (projekt). Fictional command role using period airframe. No later dedicated variant. Same physical family as transport.
- Partnerzy w grze: us_cmd, us_ch47c, us_m35.
- Warunki akcji: fly (1×Pilot + 1×Copilot, F1) → AW-10; command (1×Officer + 1×Radio) → AW-07; load (1×Crew chief) → AW-09/10; unload (1×Crew chief) → AW-09/10.

### UH-60A — MEDEVAC mission (us_uh60_med)
- Pochodzenie: US101, design; pula: us_uh60.
- Rola: Transport rannych z zachowaniem tożsamości i XP.
- Ograniczenia: Nie leczy automatycznie; nie jest transportem celów Extraction.
- Wyposażenie: UH-60A; wyposażenie medyczne (projekt). Medical mission configuration; not UH-60Q or HH-60M; actual 101st mission allocation fictional.
- Partnerzy w grze: us_medic, us_cmd, us_ch47c.
- Warunki akcji: fly (1×Pilot + 1×Copilot, F1) → AW-10; load (1×Crew chief) → AW-09/10; unload (1×Crew chief) → AW-09/10; stabilize (1×Medic, M1) → AW-12; evacuate (1×Medic + 1×Crew chief) → AW-12.

### CH-47C Chinook (us_ch47c)
- Pochodzenie: US101, historical; pula: us_ch47c.
- Rola: Duża pojemność transportu i zaopatrzenia w skali gry.
- Ograniczenia: Paliwo i ładunek skończone; nie zastępuje naziemnej ekstrakcji.
- Wyposażenie: CH-47C; sprzęt przeładunkowy (projekt). Conservative heavy transport design; divisional allocation fictional.
- Partnerzy w grze: us_m35, us_uh60, us_aa.
- Warunki akcji: fly (1×Pilot + 1×Copilot, F2) → AW-10; load (1×Loadmaster) → AW-09/10; unload (1×Loadmaster) → AW-09/10; deliver (1×Loadmaster + 1×Crew chief) → AW-09.

### AH-1S Cobra (us_ah1s)
- Pochodzenie: US101, historical; pula: us_ah1s.
- Rola: Wyspecjalizowane wsparcie lotnicze, odrębne od transportu.
- Ograniczenia: Brak przewozu i zaopatrzenia, wymaga obsługi oraz paliwa.
- Wyposażenie: AH-1S; rodzina TOW; profil pozostałej broni otwarty. Prior approved family; detailed subvariant unresolved, no later AH-1F designation assumed.
- Partnerzy w grze: us_oh58a, us_ch47c, us_aa.
- Warunki akcji: fly (1×Pilot, F1) → AW-10; engage (1×Gunner, A1) → AW-24/27; special (1×Gunner, X1) → AW-24/27.

### OH-58A Kiowa (us_oh58a)
- Pochodzenie: US101, historical; pula: us_oh58a.
- Rola: Lotnicza obserwacja w granicach widoczności i reguł kontaktów.
- Ograniczenia: Nie zastępuje śmigłowca bojowego ani transportowego.
- Wyposażenie: OH-58A; obserwacja epoki, bez systemów OH-58D. Observation platform; no OH-58D features.
- Partnerzy w grze: us_scout, us_ah1s, us_ch47c.
- Warunki akcji: fly (1×Pilot, F1) → AW-10; observe (1×Observer) → AW-19/20.

### Desantniki (vdv_rifle)
- Pochodzenie: SU106, design; pula: nie dotyczy.
- Rola: Podstawowa piechota zgrupowania, oddzielona od załogi wozu.
- Ograniczenia: Nie jest bezpłatnym desantem każdego BMD; potrzebuje miejsca transportowego.
- Wyposażenie: AKS-74; RPKS-74 (MG); wyposażenie Grenadier do weryfikacji. piesza drużyna gry, oddzielona od załogi
- Partnerzy w grze: su_btrd, su_bmd1, su_gaz, vdv_mg.
- Warunki akcji: capture (1×SL lub 1×Rifle) → AW-15/16; engage (1×Rifle lub 1×MG lub 1×SL, A1) → AW-24/27; special (1×Grenadier, X1) → AW-24/27.

### Razvedka (vdv_scout)
- Pochodzenie: SU106, design; pula: nie dotyczy.
- Rola: Rozpoznanie dla piechoty i pojazdów w mechanice kontaktów.
- Ograniczenia: Mała obsada; bez automatycznego wykrywania ukrytych jednostek.
- Wyposażenie: AKS-74; obserwacja (abstrakcja). rola gry
- Partnerzy w grze: su_uaz_recon, vdv_rifle, vdv_mortar.
- Warunki akcji: observe (1×Observer lub 1×Scout) → AW-19/20; capture (1×Lead lub 1×Scout) → AW-15/16; engage (1×Scout lub 1×Lead, A1) → AW-24/27.

### Reinforced Desantniki Detachment (vdv_assault)
- Pochodzenie: SU106, design; pula: nie dotyczy.
- Rola: Wzmocniony oddział projektowy, uzupełnia podstawową piechotę.
- Ograniczenia: Potrzebuje dodatkowego miejsca i zaopatrzenia; nie odrębny historyczny etat.
- Wyposażenie: AKS-74; RPKS-74; wyposażenie Grenadier do weryfikacji. rola gry
- Partnerzy w grze: su_btrd, vdv_engineer, su_gaz.
- Warunki akcji: capture (1×SL lub 1×Rifle) → AW-15/16; engage (1×Rifle lub 1×MG, A1) → AW-24/27; special (1×Grenadier, X1) → AW-24/27; support_fire (1×MG, A2) → AW-24/27.

### PKM Team (vdv_mg)
- Pochodzenie: SU106, historical; pula: nie dotyczy.
- Rola: Zespołowe wsparcie piechoty.
- Ograniczenia: Bez operatora lub skończonego A nie działa; ograniczona mobilność bez transportu.
- Wyposażenie: PKM; broń osobista do weryfikacji. sprzęt epoki
- Partnerzy w grze: vdv_rifle, su_gaz.
- Warunki akcji: support_fire (1×Gunner + 1×Assistant, A2) → AW-24/27; engage (1×Gunner, A1) → AW-24/27.

### SVD Team (vdv_sniper)
- Pochodzenie: SU106, historical; pula: nie dotyczy.
- Rola: Precyzyjne wsparcie i obserwacja w grze.
- Ograniczenia: Mały zespół i zapas, nie jest samodzielnym oddziałem liniowym.
- Wyposażenie: SVD; broń obserwatora do weryfikacji. sprzęt epoki
- Partnerzy w grze: vdv_scout, vdv_rifle.
- Warunki akcji: observe (1×Observer) → AW-19/20; engage (1×Marksman, A1) → AW-24/27.

### Fagot Team (vdv_fagot)
- Pochodzenie: SU106, historical; pula: nie dotyczy.
- Rola: Specjalistyczne wsparcie przeciwpancerne piechoty.
- Ograniczenia: Skończone X; nie jest automatycznie uzbrojeniem podstawowego BMD-1.
- Wyposażenie: Fagot; AKS-74 (Security, projekt). sprzęt epoki
- Partnerzy w grze: vdv_rifle, su_gaz.
- Warunki akcji: special (1×Gunner + 1×Assistant, X1) → AW-24/27; engage (1×Security, A1) → AW-24/27.

### Strela-3 Team (vdv_aa)
- Pochodzenie: SU106, historical; pula: nie dotyczy.
- Rola: Przenośna OPL z odrębnym skończonym zapasem.
- Ograniczenia: Nie tworzy nieprzenikalnej strefy i wymaga ochrony oraz zaopatrzenia.
- Wyposażenie: Strela-3; broń osobista do weryfikacji. sprzęt epoki
- Partnerzy w grze: vdv_rifle, su_gaz, vdv_zu.
- Warunki akcji: air_defense (1×Gunner + 1×Assistant, X1) → AW-11/27.

### 82 mm Mortar Team (vdv_mortar)
- Pochodzenie: SU106, design; pula: nie dotyczy.
- Rola: Wsparcie pośrednie na poziomie abstrakcji gry.
- Ograniczenia: Model historyczny nadal wstrzymuje certyfikację walki; wymaga obserwacji.
- Wyposażenie: Moździerz 82 mm — dokładny model niezatwierdzony. model nieustalony; wyłącznie abstrakcja domenowa
- Partnerzy w grze: vdv_scout, su_gaz.
- Warunki akcji: indirect (1×Gunner + 1×Loader, X1) → AW-14/27; smoke (1×Gunner + 1×Loader, X1) → AW-14/27.

### Sapper Detachment (vdv_engineer)
- Pochodzenie: SU106, design; pula: nie dotyczy.
- Rola: Budowa i obsługa infrastruktury przy skończonych materiałach.
- Ograniczenia: Nie produkuje zapasów ani pojazdów.
- Wyposażenie: AKS-74; zestaw inżynieryjny (abstrakcja). rola gry
- Partnerzy w grze: su_gaz, su_gaz_service, vdv_rifle.
- Warunki akcji: build (2×Sapper, B2) → AW-07/09; repair (1×Sapper, B1) → AW-09/13; engage (1×Rifle lub 1×Lead, A1) → AW-24/27.

### Medical Team (vdv_medic)
- Pochodzenie: SU106, design; pula: nie dotyczy.
- Rola: Zabezpiecza rannych i ograniczone rezerwy.
- Ograniczenia: Nie wskrzesza; leczenie i powrót wymagają osobnego procesu.
- Wyposażenie: Wyposażenie medyczne; AKS-74 (Escort, projekt). rola gry
- Partnerzy w grze: su_uaz_med, su_mi8_med, vdv_cmd.
- Warunki akcji: stabilize (1×Medic, M1) → AW-12; engage (1×Escort, A1) → AW-24/27.

### Command Group (vdv_cmd)
- Pochodzenie: SU106, design; pula: nie dotyczy.
- Rola: Podstawowy zespół dowodzenia.
- Ograniczenia: Nie generuje sprzętu ani ludzi; potrzebuje transportu i obsługi.
- Wyposażenie: Łączność epoki; AKS-74 (Escort, projekt). rola gry
- Partnerzy w grze: su_uaz_c2, su_bmd1k, su_gaz.
- Warunki akcji: command (1×Officer + 1×Radio) → AW-07; engage (1×Escort, A1) → AW-24/27.

### ZU-23-2 Team (vdv_zu)
- Pochodzenie: SU106, historical; pula: nie dotyczy.
- Rola: Zespołowa OPL i wsparcie, osobny przydział holowany.
- Ograniczenia: Wymaga obsługi, materiałów i ciągnika; nie jest BTR-ZD.
- Wyposażenie: ZU-23-2 holowane; brak samobieżnego wariantu. holowana karta epoki
- Partnerzy w grze: su_gaz, vdv_rifle, vdv_aa.
- Warunki akcji: air_defense (1×Gunner + 1×Assistant, A2) → AW-11/27; support_fire (1×Gunner + 1×Assistant, A2) → AW-24/27.

### D-30 (vdv_d30)
- Pochodzenie: SU106, historical; pula: nie dotyczy.
- Rola: Odrębne wsparcie pośrednie zamiast niepotwierdzonej Nony.
- Ograniczenia: Potrzebuje ciągnika i skończonego przydziału; nie jest pojazdem.
- Wyposażenie: D-30 holowana; dokładna obsada historyczna do weryfikacji. potwierdzona rodzina w wykazie 106; karta wsparcia do projektu
- Partnerzy w grze: su_gaz, vdv_scout.
- Warunki akcji: indirect (1×Gunner + 2×Loader, X2) → AW-14/27; smoke (1×Gunner + 2×Loader, X2) → AW-14/27.

### UAZ-469 (su_uaz)
- Pochodzenie: SU106, historical; pula: su_uaz.
- Rola: Lekki transport i łączność.
- Ograniczenia: Nie zastępuje ciężarówki ani transportera pełnej drużyny.
- Wyposażenie: UAZ-469 bez domyślnie montowanej broni; broń osobista do weryfikacji. Conservative light utility family, exact production subvariant unresolved.
- Partnerzy w grze: vdv_scout, vdv_rifle, su_gaz.
- Warunki akcji: drive (1×Driver, F1) → AW-09/11; load (1×Driver) → AW-09/10; unload (1×Driver) → AW-09/10.

### UAZ-469 — reconnaissance transport (su_uaz_recon)
- Pochodzenie: SU106, design; pula: su_uaz.
- Rola: Przewozi własny zespół obserwacyjny, odrębna funkcja od zwykłego UAZ.
- Ograniczenia: Brak magicznej widoczności; zużywa egzemplarz puli UAZ.
- Wyposażenie: UAZ-469; obserwacja epoki (projekt). Mission configuration, not a unique factory variant; same physical UAZ pool.
- Partnerzy w grze: vdv_scout, su_bmd1, su_gaz.
- Warunki akcji: drive (1×Driver, F1) → AW-09/11; observe (1×Observer lub 1×Scout) → AW-19/20; load (1×Driver) → AW-09/10; unload (1×Driver) → AW-09/10.

### UAZ-469 — command transport (su_uaz_c2)
- Pochodzenie: SU106, design; pula: su_uaz.
- Rola: Lekki nośnik dowodzenia.
- Ograniczenia: Nie zastępuje opancerzonego dowództwa, współdzieli pulę UAZ.
- Wyposażenie: UAZ-469; konfiguracja dowodzenia (projekt). Ground command transport configuration; no assumed specialized electronics. Same physical UAZ pool.
- Partnerzy w grze: vdv_cmd, su_bmd1k, su_gaz.
- Warunki akcji: drive (1×Driver, F1) → AW-09/11; command (1×Officer + 1×Radio) → AW-07.

### UAZ-452A ambulance (su_uaz_med)
- Pochodzenie: SU106, historical; pula: su_uaz_med.
- Rola: Naziemny transport rannych i pomoc medyczna.
- Ograniczenia: Nie przywraca poległych ani nie punktuje Extraction.
- Wyposażenie: UAZ-452A; wyposażenie medyczne (projekt). Older ambulance retained, rather than assuming new 1985 nomenclature.
- Partnerzy w grze: vdv_medic, su_gaz, vdv_cmd.
- Warunki akcji: drive (1×Driver, F1) → AW-09/11; load (1×Driver) → AW-09/10; unload (1×Driver) → AW-09/10; stabilize (1×Medic, M1) → AW-12; evacuate (1×Driver + 1×Medic) → AW-12.

### GAZ-66 (older family; reference -01) (su_gaz)
- Pochodzenie: SU106, historical; pula: su_gaz.
- Rola: Podstawowy transport, dostawy, holowanie i nośnik celów Extraction.
- Ograniczenia: Nieopancerzony; jedna przestrzeń na ludzi i ładunek.
- Wyposażenie: GAZ-66; konfiguracja cargo. Common transport, cargo and Extraction carrier. No automatic allocation of newer -11.
- Partnerzy w grze: vdv_engineer, vdv_d30, vdv_zu.
- Warunki akcji: drive (1×Driver, F1) → AW-09/11; load (1×Driver) → AW-09/10; unload (1×Driver) → AW-09/10; deliver (1×Driver + 1×Assistant) → AW-09; extract (1×Driver + 1×Assistant) → AW-15; tow (1×Driver + 1×Assistant) → AW-09/11.

### GAZ-66 — technical support load (su_gaz_service)
- Pochodzenie: SU106, design; pula: su_gaz.
- Rola: Obsługa techniczna bez anachronicznego wozu odzysku.
- Ograniczenia: Nie odtwarza zniszczonych wozów; korzysta z puli GAZ i materiałów.
- Wyposażenie: GAZ-66; narzędzia warsztatowe (projekt). Mission configuration replaces BREM-D concept, not a heavy recovery vehicle. Same physical GAZ pool.
- Partnerzy w grze: su_gaz, su_bmd1, vdv_engineer.
- Warunki akcji: drive (1×Driver, F1) → AW-09/11; load (1×Driver) → AW-09/10; unload (1×Driver) → AW-09/10; repair (1×Technician, B1) → AW-09/13; service (2×Technician, B2) → AW-09/13.

### GAZ-66 — command / service transport (su_gaz_c2)
- Pochodzenie: SU106, design; pula: su_gaz.
- Rola: Alternatywny naziemny węzeł dowodzenia i obsługi.
- Ograniczenia: Nie jest specjalistycznym fabrycznym wozem łączności; współdzieli GAZ.
- Wyposażenie: GAZ-66; wyposażenie łączności (projekt). Mission configuration; no claim of dedicated factory radio shelter. Shares GAZ pool.
- Partnerzy w grze: vdv_cmd, su_gaz, su_bmd1k.
- Warunki akcji: drive (1×Driver, F1) → AW-09/11; command (1×Officer + 1×Radio) → AW-07; load (1×Driver) → AW-09/10; unload (1×Driver) → AW-09/10.

### BMD-1 (su_bmd1)
- Pochodzenie: SU106, historical; pula: su_bmd1.
- Rola: Opancerzona mobilność i wsparcie w modelu gry, odrębna załoga.
- Ograniczenia: Nie mieści całej 6-osobowej drużyny; utrata obsady ogranicza zdolność, nie niszczy kadłuba.
- Wyposażenie: Rodzina uzbrojenia BMD-1; Malyutka i PKT (profile do weryfikacji). Core model family; 1 December inventory retrospective, not proof of specific survivors.
- Partnerzy w grze: su_btrd, vdv_rifle, su_gaz_service.
- Warunki akcji: drive (1×Driver, F1) → AW-09/11; engage (1×Gunner, A1) → AW-24/27; special (1×Gunner, X1) → AW-24/27; load (1×Commander) → AW-09/10; unload (1×Commander) → AW-09/10; observe (1×Commander) → AW-19/20.

### BMD-1K (su_bmd1k)
- Pochodzenie: SU106, historical; pula: su_bmd1k.
- Rola: Opancerzony węzeł dowodzenia, nie dodatkowy BMD-1 za darmo.
- Ograniczenia: Wyspecjalizowana obsada; konkretny przydział jest fikcyjny, profil bojowy otwarty.
- Wyposażenie: BMD-1K; łączność, profil pokładowy wstrzymany. Retain AW-05.1 command variant admission for design; exact divisional assignment unverified and fictional. No combat readiness.
- Partnerzy w grze: vdv_cmd, su_bmd1, su_gaz.
- Warunki akcji: drive (1×Driver, F1) → AW-09/11; command (1×Officer + 1×Radio) → AW-07; observe (1×Commander) → AW-19/20.

### BTR-D (su_btrd)
- Pochodzenie: SU106, historical; pula: su_btrd.
- Rola: Przewóz całej drużyny VDV w grze z odrębną załogą.
- Ograniczenia: Mniejsza funkcja bojowa niż karta BMD; nie jest automatycznie BTR-RD ani BTR-ZD.
- Wyposażenie: BTR-D; rodzina PKB do potwierdzenia. Prior approved airborne family; 1985 quantity not established by incomplete equipment table.
- Partnerzy w grze: vdv_rifle, su_bmd1, su_btrd_supply.
- Warunki akcji: drive (1×Driver, F1) → AW-09/11; load (1×Commander) → AW-09/10; unload (1×Commander) → AW-09/10; engage (1×Gunner, A1) → AW-24/27.

### BTR-D — supply load (su_btrd_supply)
- Pochodzenie: SU106, design; pula: su_btrd.
- Rola: Opancerzony przewóz zasobów i celów gry.
- Ograniczenia: Nie przewozi jednocześnie drużyny, zajmuje kadłub z puli BTR-D.
- Wyposażenie: BTR-D; konfiguracja cargo, profil pokładowy otwarty. Mission configuration of existing family, not a fabricated factory variant; same BTR-D pool.
- Partnerzy w grze: su_btrd, su_gaz, su_bmd1.
- Warunki akcji: drive (1×Driver, F1) → AW-09/11; load (1×Commander) → AW-09/10; unload (1×Commander) → AW-09/10; deliver (1×Driver + 1×Assistant) → AW-09; extract (1×Driver + 1×Assistant) → AW-15.

### Mi-8T (su_mi8)
- Pochodzenie: SUATT, attached; pula: su_mi8.
- Rola: Transport ludzi lub zapasów; zachowuje dostęp VDV do aeromobilności.
- Ograniczenia: Skończony przydział zewnętrzny; nie punktuje Extraction.
- Wyposażenie: Mi-8T; pokładowy wariant uzbrojenia otwarty. Fictional limited external aviation allocation; not a confirmed brigade organic type.
- Partnerzy w grze: vdv_rifle, su_gaz, vdv_aa.
- Warunki akcji: fly (1×Pilot + 1×Copilot, F1) → AW-10; load (1×Crew chief) → AW-09/10; unload (1×Crew chief) → AW-09/10; deliver (1×Crew chief) → AW-09.

### Mi-8T — medical transport mission (su_mi8_med)
- Pochodzenie: SUATT, design; pula: su_mi8.
- Rola: Alternatywny transport rannych.
- Ograniczenia: Zabiera egzemplarz Mi-8 z tej samej puli, nie daje darmowego leczenia.
- Wyposażenie: Mi-8T; konfiguracja transportu medycznego (projekt). Mission configuration, shares Mi-8 allocation; no automatic dedicated ambulance capability.
- Partnerzy w grze: vdv_medic, su_uaz_med, vdv_cmd.
- Warunki akcji: fly (1×Pilot + 1×Copilot, F1) → AW-10; load (1×Crew chief) → AW-09/10; unload (1×Crew chief) → AW-09/10; stabilize (1×Medic, M1) → AW-12; evacuate (1×Medic + 1×Crew chief) → AW-12.

### Mi-24D (su_mi24)
- Pochodzenie: SUATT, attached; pula: su_mi24.
- Rola: Skończony przydział lotniczego wsparcia.
- Ograniczenia: Rola bojowa bez przewozu pasażerów w tej wersji gry; nie twierdzimy, że historyczny Mi-24D nie miał kabiny.
- Wyposażenie: Mi-24D; rodziny Falanga i YakB, konkretne profile niezatwierdzone. Prior approved fictional limited external aviation allocation.
- Partnerzy w grze: vdv_scout, su_mi8, vdv_aa.
- Warunki akcji: fly (1×Pilot, F1) → AW-10; engage (1×Gunner, A1) → AW-24/27; special (1×Gunner, X1) → AW-24/27.


## Źródła uzupełniające
- [uh60](https://www.everycrsreport.com/reports/RL32447.html): kontekst obsady/rodziny, nie certyfikat danych gry.
- [btrd](https://odin.t2com.army.mil/WEG/Asset/4c664f7c3b53fc81f1af53bbeedd4e1f): kontekst obsady/rodziny, nie certyfikat danych gry.
- [bmd1](https://weaponsystems.net/system/985-CC04%20-%20BMD-1): kontekst obsady/rodziny, nie certyfikat danych gry.
- [bmd1k](https://odin.t2com.army.mil/WEG/Asset/b1447072e14ed6b9d1ebd84a63a19845): kontekst obsady/rodziny, nie certyfikat danych gry.
Pozostała proweniencja z vehicle-catalog-1985.json i scenario-1985.json. Nie zmieniono klasyfikacji historycznej.

## Weryfikacja
Walidacja wykonana w JS: 50 kart, 157 deklaracji akcji, 1137 automatycznych prób kontraktu (w tym wszystkie akcje z pełną/pustą/niekwalifikowaną/ranną obsadą, utratą jednostki, brakiem zasobu, testy pojemności, duplikacji osoby, wspólnej przestrzeni i negatywne mutacje danych). Testy zapisane jako node simulation/tests/aw06.test.js. Jest to test bramek i danych, nie test zachowania jednostek na mapie ani dowód balansu. Standardowe npm test rozszerzono o AW-06; nie uruchomiono pełnego aktualnego zestawu w Node na tym etapie. Lokalnie wcześniej odtworzono zestaw regresji z archiwum AW-05.1, nie z bieżącego checkoutu.

## Bramka AW-07
Dopuszczone do projektowania jednostki dowodzenia: us_cmd, us_m35_c2, us_uh60_c2, vdv_cmd, su_uaz_c2, su_gaz_c2, su_bmd1k. AW-07 ma ustalić faktyczny stan aktywacji i uprawnienia do odbioru istniejących zasobów, bez produkcji. AW-08 ma ustalić przydziały i ekonomię; AW-09–14 implementują transport/medycynę/zaopatrzenie/wsparcie; AW-24/27 scenariusze i integrację walki. Wątpliwe profile historyczne pozostają wstrzymane do certyfikacji. Nie utożsamiać projektu karty z gotową jednostką.
