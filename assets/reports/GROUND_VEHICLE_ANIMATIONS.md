# Alpenfront 1985 — Animacje i efekty FX pojazdów naziemnych (Kuźnia Pojazdów)

**Zakres:** wszystkie **18 pojazdów naziemnych i dział holowanych** (5 USA + 13 ZSRR/WDW). Śmigłowce celowo wyłączone z tego etapu.  
**Standard:** glTF 2.0 `animations[]` wbudowane bezpośrednio w `<id>.glb` + zsynchronizowane zdarzenia `events`, specyfikacja emiterów cząsteczek `fx` oraz profil dynamiki zakrętów `cornering_dynamics` w plikach `<id>.vehicle.json`.

---

## 1. Zestaw animacji (9–12 klipów na pojazd)

Każdy z 18 pojazdów naziemnych otrzymał komplet fizycznie dostrojonych animacji czytelnych w dużym zbliżeniu RTS:

| Klip | Pętla | Zachowanie fizyczne i detale w zbliżeniu |
|---|---|---|
| `drive` | tak | Obrót wszystkich kół (`wheel_*_l/r`, 0→360°) lub płynny ruch gąsienic (`track_loop` L/P), przysiad tyłu przy ruszaniu, drgania zawieszenia na wybojach, **czarny kłąb dymu diesla przy ruszaniu** (`exhaust_puff` `[24,24,28]`) / szaro-niebieski dym benzynowy, zdarzenia kurzu spod kół/gąsienic (`wheel_dust_start`, `wheel_dust_pulse`). |
| `turn` | tak | **Obowiązkowe wyhamowanie przed zakrętem** (zanurkowanie przodu + zdarzenie `corner_slowdown` z `target_kmh`), skręt przednich kół (`hub_f_l`/`hub_f_r` do 26°/23° wg geometrii Ackermanna), różnicowa prędkość kół (zewnętrzne szybciej niż wewnętrzne), przechył nadwozia na zewnątrz łuku (`roll_deg`), wychylenie anteny batowej, kurz boczny (`wheel_dust_turn_skid`). |
| `brake` | nie | Głębokie zanurkowanie przodu (`brake_dive_deg`), płynne wyhamowanie obrotu kół do zablokowania, odbicie sprężyn zawieszenia, **gwałtowne wychylenie i tłumione drgania anteny batowej**, chmura kurzu hamowania (`brake_dust_burst`). |
| `fire` | nie | Odrzut lufy (`recoil` do 0.78 m w D-30, 0.68 m w M102, 0.24 m w 2A28 BMD-1; 4-strzałowa seria w ZU-23-2), **tłumione bujanie kadłuba po strzale** (`_damped_wave` + `_damped_heave`), **silne wahanie anteny batowej po wystrzale**, błysk wylotowy (`muzzle_flash`), zdarzenia dymu prochowego (`muzzle_smoke_plume`) i fali kurzu pod lufą (`blast_ground_dust`). |
| `turret_rotate` | tak | Obrót wieży / łoża działa w azymucie (`±45°`, joint `yaw`) oraz płynna elewacja kołyski działa (`gun_cradle`, joint `pitch`, do `52°` w ZU-23-2 i `28°` w haubicach). |
| `smoke_grenade` | nie | **Balistyczny wystrzał granatów dymnych 3D** (`smoke_can_l`, `smoke_can_r` po paraboli), mikro-odrzut kadłuba i anteny, zsynchronizowane zdarzenia rozwinięcia zasłony dymnej (`smoke_screen_bloom_l/r`). |
| `hit` | nie | Ostry boczny wstrząs po trafieniu kinetycznym, tłumione drgania zawieszenia i gwałtowne bujnięcie anteny batowej, zdarzenia iskier i chmury kurzu (`hit_sparks`, `hit_dust_cloud`). |
| `damage` | tak | Trwałe przekrzywienie uszkodzonego zawieszenia (przechył + obniżenie), drżenie przerywającego silnika, pulsowanie ciemnego dymu z wydechu (`engine_damage_dark_smoke`, `damage_electrical_sparks`). |
| `destroy` | nie | Gwałtowny podrzut kadłuba od eksplozji, zapadnięcie zawieszenia, **podrzut i przekrzywienie wieży** (`turret` na BMD-1/BMD-1K/ZU-23-2), złamanie/odgięcie anteny, zapłon ognia i słupa czarnego dymu (`destruction_explosion`, `wreck_fire_ignite`, `wreck_black_smoke_column`). |
| `fire_atgm` *(bonus)* | nie | **BMD-1 / BMD-1K:** odpalenie kierowanego PPK 9M14 Malutka z przyspieszającym torem lotu (`flight`), kołysaniem kadłuba i zdarzeniem dymu wylotowego (`atgm_backblast_smoke`). |

---

## 2. Profile dynamiki zakrętów i odrzutu (18 pojazdów)

| ID | Klasa | V max | V zakręt | Przechył (`roll`) | Nurkowanie (`brake`) | Bujanie po strzale (`rock`) | Klipy GLB |
|---|---|---:|---:|---:|---:|---:|---:|
| `us_m151` | `light_4x4` | 105 km/h | 32 km/h | 5.5° | 3.8° | 1.4° | 9 |
| `us_m35` | `heavy_6x6` | 90 km/h | 28 km/h | 4.8° | 4.5° | 1.2° | 9 |
| `us_m35_service` | `heavy_6x6` | 85 km/h | 25 km/h | 5.2° | 4.8° | 1.1° | 9 |
| `us_m35_c2` | `heavy_6x6` | 85 km/h | 25 km/h | 5.2° | 4.8° | 1.2° | 9 |
| `us_art` | `towed_howitzer` | 50 km/h | 18 km/h | 2.0° | 1.8° | 3.8° | 9 |
| `su_uaz` | `light_4x4` | 100 km/h | 30 km/h | 5.8° | 4.0° | 1.4° | 9 |
| `su_uaz_recon` | `light_4x4` | 100 km/h | 30 km/h | 5.8° | 4.0° | 1.4° | 9 |
| `su_uaz_c2` | `light_4x4` | 95 km/h | 28 km/h | 6.0° | 4.2° | 1.4° | 9 |
| `su_uaz_med` | `cabover_van` | 95 km/h | 26 km/h | 6.5° | 4.4° | 1.2° | 9 |
| `su_gaz` | `heavy_4x4` | 90 km/h | 28 km/h | 5.0° | 4.5° | 1.2° | 9 |
| `su_gaz_service` | `heavy_4x4` | 85 km/h | 26 km/h | 5.4° | 4.8° | 1.2° | 9 |
| `su_gaz_c2` | `heavy_4x4` | 85 km/h | 26 km/h | 5.4° | 4.8° | 1.2° | 9 |
| `su_bmd1` | `tracked_ifv` | 61 km/h | 22 km/h | 3.4° | 3.4° | 4.8° | 12 |
| `su_bmd1k` | `tracked_ifv` | 61 km/h | 22 km/h | 3.4° | 3.4° | 4.8° | 12 |
| `su_btrd` | `tracked_apc` | 60 km/h | 22 km/h | 3.0° | 3.2° | 1.4° | 11 |
| `su_btrd_supply` | `tracked_apc` | 58 km/h | 20 km/h | 3.2° | 3.4° | 1.2° | 11 |
| `vdv_zu` | `towed_aa` | 55 km/h | 20 km/h | 2.2° | 1.6° | 2.0° | 9 |
| `vdv_d30` | `towed_howitzer` | 50 km/h | 18 km/h | 2.0° | 1.8° | 4.2° | 9 |

---

## 3. Weryfikacja wizualna (paski kontrolne klatek QC)

Wygenerowano i zweryfikowano wizualnie 8 wieloklatkowych pasków kontrolnych w `assets/out/vehicles/anim_qc/`:
- `su_bmd1_fire_strip.png` — odrzut 73 mm, błysk wylotowy, tłumione bujanie kadłuba i wahanie anteny.
- `su_bmd1_smoke_grenade_strip.png` — balistyczny lot granatów dymnych L/P i mikro-odrzut.
- `su_bmd1_turret_rotate_strip.png` — obrót wieży ±45° i elewacja działa.
- `su_bmd1_destroy_strip.png` — podrzut od eksplozji, zapadnięcie zawieszenia i przekrzywienie wieży.
- `us_m35_drive_strip.png` — czarny kłąb dymu diesla przy ruszaniu z komina wydechowego + obrót kół.
- `us_m35_turn_strip.png` — zanurkowanie przed zakrętem, skręt przednich kół i przechył nadwozia.
- `us_m151_brake_strip.png` — nurkowanie przodu, odbicie zawieszenia i gwałtowne wahanie pojedynczej anteny batowej.
- `vdv_d30_fire_strip.png` — długi odrzut lufy 122 mm (0.78 m), błysk wylotowy i podrzut łoża.

Podczas kontroli wizualnej wykryto i natychmiast naprawiono 3 problemy:
1. Dodano natywną flagę Kuźni `"hidden": true` na węzłach FX (`muzzle_flash`, `exhaust_puff`, `smoke_can_l/r`), eliminując ich widoczność w spoczynku i innych klipach.
2. Usunięto statyczną antenę z kadłuba przy dodawaniu przegubowej `whip_antenna` (wyeliminowano podwójną antenę m.in. na `us_m151`).
3. Zmieniono kolor `exhaust_puff` w pojazdach z silnikami Diesla na głęboki czarny (`[24, 24, 28]`).
