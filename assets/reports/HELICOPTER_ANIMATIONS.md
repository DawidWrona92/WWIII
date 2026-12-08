# Alpenfront 1985 — Animacje i efekty FX śmigłowców (Kuźnia Pojazdów)

**Zakres:** wszystkie **9 śmigłowców** (6 USA + 3 ZSRR/WDW): `us_uh60`, `us_uh60_c2`, `us_uh60_med`, `us_ch47c`, `us_ah1s`, `us_oh58a`, `su_mi8`, `su_mi8_med`, `su_mi24`.  
**Standard:** glTF 2.0 `animations[]` wbudowane bezpośrednio w `<id>.glb` + zsynchronizowane `events`, `fx.flight_dynamics` oraz `fx.weapon_ballistics` w plikach `<id>.vehicle.json`.

---

## 1. Zestaw animacji (17–18 klipów na śmigłowiec)

| Klip | Pętla | Fizyka lotu i detale w zbliżeniu RTS |
|---|---|---|
| `takeoff` | nie | Rozruch wirników (płynne narastanie obrotów RPM), wejście w efekt ziemi z lekkim kołysaniem i kopnięciem momentu obrotowego, oderwanie od ziemi, pierścień kurzu (`rotor_downwash_dust_ring`) i przejście do wznoszenia z opuszczonym nosem. |
| `landing` | nie | Hamowanie zadarciem nosa (*flare*), zniżanie, poduszka efektu ziemi, ugięcie podwozia/płóz przy przyziemieniu (`touchdown_dust_burst`), wyhamowanie wirników. |
| `fly_forward` | tak | Pochylenie nosa w dół od cyklicznego skoku łopat (`8°` w tandemie CH-47C, `9.5–10.5°` w Mi-8/UH-60, `14–14.5°` w AH-1S/Mi-24), szybki obrót wirników (w CH-47C przeciwbieżne `rotor_front`/`rotor_rear`), subtelne wibracje płatowca. |
| `fly_sideways` | tak | Boczny przechył płatowca w kierunku lotu (`11.5°–19°`), korekta sterem kierunku i ciągły obrót wirników. |
| `fly_backward` | tak | Zadarcie nosa (`-8.5°..-12.5°`), opuszczony ogon, lot wsteczny w zawisie. |
| `climb` | tak | Skok ogólny (*collective pull*) — wznoszenie pionowe z chwilowym odchyleniem od momentu obrotowego i kontrą wirnika ogonowego. |
| `descend` | tak | Zmniejszenie skoku ogólnego, delikatne zadarcie nosa i subtelne drgania w obszarze pierścienia wirowego (*vortex-ring buffeting*). |
| `turn` | tak | Skoordynowany zakręt z głębokim przechyleniem (`18°–34°`) i obrotem wokół osi pionowej. |
| `turret_track` | tak | **Niezależne śledzenie celu przez działko podnosowe / pokładowe** (`chin_turret` `yaw` + `chin_gun` `pitch`) przy niezmiennym kursie kadłuba. |
| `fire_cannon` | nie | **Niezależny obrót działka obrotowego na cel poza osią lotu** (`+45°` w azymucie, `+16°` depresji), szybki obrót wielolufowego bloku Gatlinga (`gun_barrels`, 3-lufowy M197 20 mm w AH-1S / 4-lufowy JakB-12.7 w Mi-24), stroboskopowy błysk wylotowy (`muzzle_flash`) i wysokoczęstotliwościowe drżenie płatowca od odrzutu. |
| `fire_rocket` | nie | **Dwufazowa fizyka rakiet niekierowanych** (Hydra 70 mm w AH-1S, S-5/S-8 w Mi-24 i Mi-8): **Faza 1** — lot dokładnie po prostej do przodu z przyspieszeniem i płomieniem boostera (`rocket_flame_l/r`); **Faza 2** — po wypaleniu silnika płomień gaśnie i rakieta przechodzi w **czysty lot balistyczny pod wpływem grawitacji** ($g = 9.81\text{ m/s}^2$) z pochylaniem nosa wzdłuż stycznej toru. |
| `fire_atgm` *(AH-1S, Mi-24)* | nie | **Dwufazowa fizyka PPK kierowanych** (BGM-71 TOW w AH-1S, 9M17/9M114 w Mi-24): **Faza 1** — start prosto wzdłuż prowadnicy podczas pracy silnika startowego; **Faza 2** — aktywne naprowadzanie marszowe płynnie zakręcające w osiach X i Y na cel poza osią lotu z ciągłym wyrównaniem nosa rakiety do wektora prędkości. |
| `hit` | nie | Asymetryczne szarpnięcie płatowcem po trafieniu OPL (przechył + odchylenie), drgnięcie wirnika, iskry i odłamki. |
| `damage` | tak | Drgania uszkodzonej turbiny w locie/zawisie i pulsujący czarny dym z wydechu (`damage_smoke_puff`). |
| `damaged_flight` | tak | **Krzywy lot przy uszkodzeniu** (*crabbing*): stałe odchylenie bokiem (`+16°`), asymetryczny przechył na skrzydło (`-11°`), niestabilne kołysanie góra-dół i gęsta smuga ciemnego dymu. |
| `falling` | tak | **Spadanie po utracie wirnika ogonowego / napędu**: przyspieszająca spirala autorotacyjna (`0°→720°` w osi Y), nurkowanie nosem w dół (`+35°`), zwalniający wirnik i smuga ognia z dymem. |
| `destroy` | nie | Katastrofalna eksplozja w powietrzu, podrzut i wyłamanie wirnika głównego, kula ognia i słup czarnego dymu. |
| `crash` | nie | **Rozbicie o ziemię**: uderzenie nosem w grunt, załamanie podwozia/płóz, gwałtowne odbicie i przewrócenie na bok (`-40°`), wyłamanie łopat wirnika, chmura pyłu i płonący wrak. |

---

## 2. Profile aerodynamiczne i uzbrojenia (9 śmigłowców)

| ID | Klasa | Prędkość przelotowa | Pochylenie przód | Przechył bok | Przechył zakręt | Działko niezależne | Rakiety / PPK | Klipy GLB |
|---|---|---:|---:|---:|---:|---|---|---:|
| `us_uh60` | `utility_assault` | 280 km/h | 10.5° | 15.0° | 24.0° | Pokładowe (±65°) | — | 17 |
| `us_uh60_c2` | `utility_c2` | 270 km/h | 10.0° | 14.0° | 22.0° | Pokładowe (±65°) | — | 17 |
| `us_uh60_med` | `utility_medevac` | 270 km/h | 9.5° | 13.5° | 20.0° | Pokładowe (±65°) | — | 17 |
| `us_ch47c` | `heavy_tandem` | 290 km/h | 8.0° | 11.5° | 18.0° | Pokładowe (±60°), wirniki przeciwbieżne | — | 17 |
| `us_ah1s` | `attack_gunship` | 275 km/h | 14.0° | 18.5° | 32.0° | **M197 20 mm 3-luf. Gatling (±110°)** | **Hydra 70 mm + BGM-71 TOW** | 18 |
| `us_oh58a` | `light_scout` | 222 km/h | 12.5° | 19.0° | 34.0° | Boczne (±55°) | — | 17 |
| `su_mi8` | `assault_transport` | 250 km/h | 9.5° | 13.5° | 22.0° | Nosowe (±45°) | **UB-32 S-5 57 mm** | 17 |
| `su_mi8_med` | `utility_medevac` | 245 km/h | 9.0° | 12.5° | 20.0° | Nosowe (±45°) | *(odziedziczone)* | 17 |
| `su_mi24` | `heavy_gunship` | 310 km/h | 14.5° | 17.5° | 30.0° | **JakB-12.7 4-luf. Gatling (±60°)** | **UB-32/B-8 + 9M17/9M114 PPK** | 18 |

---

## 3. Weryfikacja wizualna (paski kontrolne QC)

Wygenerowano i zweryfikowano wizualnie 8 pasków klatek w `assets/out/vehicles/anim_qc_heli/`:
- `us_ah1s_fire_cannon_strip.png` — niezależny obrót wieżyczki M197 20 mm na bok (+45°), obrót luf i błysk wylotowy.
- `us_ah1s_fire_rocket_strip.png` — start rakiety Hydra 70 mm prosto z płomieniem boostera i przejście w balistykę po wypaleniu.
- `us_ah1s_fire_atgm_strip.png` — start PPK TOW z płomieniem boostera i aktywne kierowanie na cel poza osią.
- `su_mi24_fire_cannon_strip.png` — niezależny obrót wieżyczki JakB-12.7 w Mi-24D + błysk.
- `su_mi24_damaged_flight_strip.png` — krzywy lot (*crabbing*) + ciemny dym turbiny.
- `su_mi24_crash_strip.png` — uderzenie nosem w ziemię, odbicie, przewrócenie na bok i wyłamanie wirnika.
- `us_uh60_takeoff_strip.png` — rozruch wirników, oderwanie od ziemi i wznoszenie z pochylonym nosem.
- `us_ch47c_fly_sideways_strip.png` — przeciwbieżne wirniki tandemu i przechył w locie bokiem.
