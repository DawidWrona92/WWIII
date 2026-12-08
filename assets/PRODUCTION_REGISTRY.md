# Alpenfront 1985 — Rejestr Produkcji Assetów 3D

**Pipeline:** Kuźnia Assetów ([`DawidWrona92/Skills`](https://github.com/DawidWrona92/Skills)) → GLB 2.0 + sidecar `.vehicle.json` / manifesty → Godot 4.x  
**Zakres kanoniczny:** 50 kart jednostek z [`simulation/design/unit-catalog-aw06.json`](../simulation/design/unit-catalog-aw06.json) (23 USA 101st Airborne + 27 ZSRR WDW 106. Gwardyjska Dywizja Powietrznodesantowa)  
**Okres i teatr:** Koniec września 1985, jesienne Alpy (Austria)  
**Skala:** 1 jednostka = 1 metr, `+Y` w górę, `+Z` przód, ziemia `y = 0`

---

## 1. Standard artystyczny i techniczny

### 1.1. Paleta historyczna (wrzesień 1985)
- **USA — 101st Airborne Division (Air Assault):**
  - Mundur polowy: **M81 Woodland BDU** (wprowadzony 1981; oliwkowa zieleń, ciemny brąz, piaskowy khaki, czarny) — materiał `alpen_us_m81_woodland`.
  - Hełm: **PASGT** (wprowadzony 1983, pierwszeństwo dywizji powietrznodesantowych 82nd/101st) z pokrowcem M81 Woodland i opaską cat-eyes; załogi śmigłowców w hełmach **SPH-4** (oliwkowy kompozyt + ciemny wizjer).
  - Oporządzenie: pas i szelki **ALICE LC-2** (oliwkowy nylon OD-7), ładownice 3-magazynkowe M16, manierka, plecak/buttpack; buty skórzane czarne bojowe.
  - Pojazdy i śmigłowce: **US Army CARC Forest Green 383** (`[64, 77, 56]`, matowy `roughness: 0.72`) z ciemnymi elementami gumowymi/stalowymi i subtelnym zużyciem eksploatacyjnym.
- **ZSRR — WDW (106. Gwardyjska Dywizja Powietrznodesantowa):**
  - Mundur polowy: **Afghanka / M81 khaki** (`[126, 114, 78]`) lub dwuczęściowy maskał **KZS / Berezka** (`alpen_vdv_kzs_berezka`) dla zwiadu i desantu, pod kołnierzem charakterystyczna **telniaszka WDW** (jasnoniebiesko-białe pasy, `alpen_vdv_telnyashka`).
  - Nakrycia głowy: stalowy hełm **SSz-68** (`[78, 88, 56]`) dla piechoty liniowej i zespołów broni; **błękitny beret WDW** z czerwoną gwiazdą dla dowództwa/łączności i zwiadu; hełmofon **SzSz-4** (czarny) dla załóg BMD/BTR-D; hełm lotniczy **ZSz-5** dla pilotów.
  - Oporządzenie: kamizelka **6B2** (oliwkowo-szara), pas z klamrą, oporządzenie desantowe **RD-54** (szelki + 2-komorowa ładownica AK-74 + plecak desantowy), wysokie buty kirzowe / desantowe.
  - Pojazdy i śmigłowce: **Radziecka zieleń ochronna 4BO** (`[72, 82, 54]`, matowa `roughness: 0.70`) dla pojazdów lądowych i **oliwkowo-szary kamuflaż WWS** dla Mi-8T / Mi-24D (z czerwonymi gwiazdami bez oznaczeń współczesnych).

### 1.2. Standard techniczny (Godot 4.x RTS)
- **Postacie:** szkielet humanoida Kuźni (80 kości, MakeHuman + LBS + korekty), budżet `rts` (`lod: 2`, limit `< 20 000` trójkątów, `merge: true` → 1 wywołanie rysowania / jednostkę, tekstury wypiekane w GLB), klipy: `idle` / `low_ready`, `walk`, `aim`, `shoot`.
- **Pojazdy, śmigłowce, artyleria holowana:** hierarchia węzłów sztywnych (`hull`, `turret`, `gun`, `rotor_main`, `rotor_tail`, `hub_*`, `wheel_*`, `road_*`, `link_*`), gniazda (`sockets`: `seat_*`, `camera`, `cargo`, `hitch`, `muzzle`, `exhaust`), klipy (`fire_cannon`, `fire_atgm`, `rotor_spin`, `track_loop_*`), sidecar `.vehicle.json` z fizyką i datasheetem.
- **Materiały PBR:** zróżnicowane wartości `roughness` / `metallic` (tkanina 0.90/0.0, skóra 0.60/0.0, guma 0.85/0.0, farba wojskowa matowa 0.68–0.75/0.0, stal oksydowana 0.45/1.0, szkło 0.08/0.0).

---

## 2. Komponenty wspólne i ponowne użycie

1. **Broń z `DawidWrona92/Skills` (gotowa, zweryfikowana w 1:1):** `aks74`, `rpk74`, `pkm`, `svd`.
2. **Nowe przepisy broni (Alpenfront 1985):** `m16a1`, `m16a1_m203`, `m60`, `m21`, `m47_dragon`, `bgm71_tow`, `fim92_stinger`, `m224_mortar`, `fagot_9k111`, `strela3_9k34`, `podnos_2b14`, `radio_prc77`, `radio_r107`, `medkit_us`, `medkit_vdv`, `mine_detector`.
3. **Podwozia bazowe z wariantami przez `extends`:**
   - USA kołowe: `us_m151` (1), `us_m35` → `us_m35_service`, `us_m35_c2` (3 karty na 1 podwoziu).
   - USA śmigłowce: `us_uh60` → `us_uh60_c2`, `us_uh60_med` (3 karty na 1 płatowcu), `us_ch47c`, `us_ah1s`, `us_oh58a`.
   - USA holowane: `us_art` (M102 105 mm).
   - ZSRR kołowe: `su_uaz` (rozszerzenie `uaz` z Kuźni) → `su_uaz_recon`, `su_uaz_c2` (3), `su_uaz_med` (UAZ-452A), `su_gaz` (GAZ-66) → `su_gaz_service`, `su_gaz_c2` (3).
   - ZSRR gąsienicowe: `su_bmd1` → `su_bmd1k` (2), `su_btrd` → `su_btrd_supply` (2).
   - ZSRR śmigłowce: `su_mi8` → `su_mi8_med` (2), `su_mi24` (Mi-24D).
   - ZSRR holowane: `vdv_zu` (ZU-23-2), `vdv_d30` (D-30 122 mm).

---

## 3. Zweryfikowane wymiary rzeczywiste (1 jednostka = 1 m)

| Model | Długość [m] | Szerokość [m] | Wysokość [m] | Rozstaw osi / Wirnik [m] | Źródła referencyjne |
|---|---:|---:|---:|---:|---|
| M151A2 MUTT | 3.37 | 1.60 | 1.80 | 2.16 (osie) | TM 9-2320-218-10, American GI Museum |
| M35A2 6×6 | 6.98 | 2.36 | 2.82 | 3.91 (środek wózka) | US Army TM 9-2320-209-10, Wikipedia |
| UH-60A Black Hawk | 15.26 (kadłub) | 2.36 (kadłub) | 5.13 | 16.36 (wirnik 4-ł.) | Sikorsky Archives, Vertipedia |
| CH-47C Chinook | 15.54 (kadłub) | 3.78 | 5.68 | 2 × 18.29 (tandem) | Boeing/Combat Air Museum, Helis.com |
| AH-1S Cobra | 13.60 (kadłub) | 3.28 (skrzydła) | 4.12 | 13.40 (wirnik 2-ł.) | HARS Museum, Vertipedia |
| OH-58A Kiowa | 9.81 (kadłub) | 1.97 (płozy) | 2.92 | 10.77 (wirnik 2-ł.) | Bell OH-58A Specs, MAPS Air Museum |
| M102 105 mm | 5.18 (marsz) / 6.40 | 1.96 | 1.59 | lufa 3.36 (L/32) | FM 6-70, Wikipedia |
| UAZ-469 | 4.025 | 1.785 | 2.015 | 2.38 (osie) | Kuźnia Pojazdów `uaz.json`, ODIN |
| UAZ-452A | 4.36 | 1.94 | 2.09 | 2.30 (osie) | ODIN UAZ-452A, Wikipedia |
| GAZ-66 | 5.805 | 2.322 | 2.52 | 3.30 (osie) | ODIN GAZ-66, Weaponsystems.net |
| BMD-1 / BMD-1K | 5.41 | 2.53 | 1.97 | 5 kół nośnych | ODIN BMD-1, Inetres, Wikipedia |
| BTR-D | 5.88 | 2.63 | 1.67 | 6 kół nośnych | Army Recognition, ODIN BTR-D |
| Mi-8T | 18.40 (kadłub) | 2.50 (kadłub) | 5.50 | 21.29 (wirnik 5-ł.) | Culture.ru Mi-8T, Wikipedia |
| Mi-24D | 17.50 (kadłub) | 6.50 (skrzydła) | 6.50 | 17.30 (wirnik 5-ł.) | Weaponsystems.net, EPA Mi-24D |
| ZU-23-2 | 4.57 | 2.88 | 1.22 | lufy 2.01 (2×23 mm) | Wikipedia, RedStar |
| D-30 122 mm | 5.40 (marsz) | 1.90 | 1.60 | lufa 4.66 (L/38) | Weaponsystems.net, Wikipedia |

*Uwaga o BTR-D:* część źródeł podaje błędnie wymiary BMP-1 (6.74 × 2.94 m); zweryfikowany wymiar kadłuba BTR-D (wydłużony kadłub BMD-1 z 6 kołami nośnymi) to **5.88 × 2.63 × 1.67 m** (Army Recognition / ODIN).

---

## 4. Rozstrzygnięcia dokumentacyjne (zapisane zgodnie z sekcją 11)
- **Zakres:** wyłącznie 50 kanonicznych kart (`USA` 101st Airborne + `USSR` WDW); frakcje `CSLA` i `ALPINE` oraz pojazdy o statusie `hold`/`exclude` (w tym `su_nona`) są poza zakresem.
- **`vdv_aa`:** przyjęto **9K34 Strieła-3** zgodnie z `unit-catalog-aw06.json`.
- **`vdv_mortar`:** przyjęto **2B14 Podnos (82 mm)** zgodnie z audytem `AW-36` (wprowadzony 1983, zgodny z 1985 r.).

---

## 5. Rejestr licencji i pochodzenia zasobów
- **Generator i baza proceduralna:** `DawidWrona92/Skills` (Kuźnia Assetów — własny kod projektu; zależności: Python 3.12, NumPy 2.3.5 BSD-3, Pillow 11.3.0 HPND).
- **Tekstury i materiały:** w 100% proceduralne receptury JSON Kuźni Assetów (`mpx.material_library`, wypiekane do PNG w GLB) — brak zewnętrznych tekstur obciążonych licencjami NC/ND/copyleft, brak assetów wyciągniętych z innych gier.
- **Dane techniczne i historyczne:** publicznie dostępne specyfikacje wojskowe i muzealne (US Army TM/FM, ODIN, Sikorsky Archives, Wikipedia, Weaponsystems.net) — fakty i wymiary nie podlegają prawu autorskiemu.

---

## 6. Postęp produkcji i wyniki kontroli jakości (QC)

### Etap 6–7: Modele wzorcowe (Benchmarks) — 6/6 PASS
| Kategoria | ID | Status | Trójkąty / GLB | Wymiary OK | Clipping OK | Rendery QC |
|---|---|---|---|---|---|---|
| USA Piechota | `us_rifle` | ✅ PASS | 15 714 / 2 458 KiB | ✅ 1.79 m | ✅ 0 clippingu | `out/benchmarks/us_rifle_qc_views.png`, `us_rifle_qc_poses.png` |
| ZSRR Piechota | `vdv_rifle` | ✅ PASS | 17 128 / 2 478 KiB | ✅ 1.78 m | ✅ 0 clippingu | `out/benchmarks/vdv_rifle_qc_views.png` |
| USA Kołowy | `us_m151` | ✅ PASS | 2 028 / 257 KiB | ✅ 3.37×1.60×1.80 m | ✅ poprawiona szyba | `out/benchmarks/us_m151_qc_views.png` |
| ZSRR Gąsienicowy | `su_bmd1` | ✅ PASS | 1 736 / 435 KiB | ✅ 5.41×2.53×1.97 m | ✅ poprawiona prawa gąsienica | `out/benchmarks/su_bmd1_qc_views.png` |
| USA Śmigłowiec | `us_uh60` | ✅ PASS | 5 124 / 641 KiB | ✅ 15.26 m / wirnik 16.36 m | ✅ OK | `out/benchmarks/us_uh60_qc_views.png` |
| Holowany | `us_art` (M102) | ✅ PASS | 1 968 / 250 KiB | ✅ 1.96 m / lufa 3.36 m | ✅ OK | `out/benchmarks/us_art_qc_views.png` |

### Etap 8–10: Pełna produkcja + Dwuiteracyjne doskonalenie 50 kart — 50/50 PASS ✅
- **Iteracja I (Geometria, krzywizny `loft`/`prism`/`wing` NACA, LOD1/LOD2, kontrola CLAY):** commit `501ee71`, raport: [`reports/ITERATION_1_REPORT.md`](file:///home/antigravity/DawidWrona92/WWIII/assets/reports/ITERATION_1_REPORT.md).
- **Iteracja II (11 materiałów PBR, mikrodetale, ślady eksploatacji, zróżnicowanie, malowanie maskujące twarzy):** raport: [`reports/ITERATION_2_REPORT.md`](file:///home/antigravity/DawidWrona92/WWIII/assets/reports/ITERATION_2_REPORT.md).
- **Pojazdy naziemne i artyleria holowana (`vehicle`):** **18/18 PASS** (`80 840` tris łącznie, `10.4 MiB`, 18 par LOD1/LOD2 + `master_vehicles_sheet.png`).
- **Śmigłowce (`air`):** **9/9 PASS** (`80 208` tris łącznie, `9.7 MiB`, 9 par LOD1/LOD2 + `master_air_sheet.png`).
- **Piechota i zespoły wsparcia (`character`):** **23/23 PASS** (`373 366` tris łącznie, `52.1 MiB`, `detail=2`, animacja `walk`, 6-widokowe rendery PBR + CLAY + `master_characters_sheet.png`).
- **Audyt łączny (`qc_audit.py`):** **50/50 PASS (0 błędów)**, łączny rozmiar GLB: **72.2 MiB** (`assets/out/qc_audit_report.json`).
- **Regresja symulacji (`npm --prefix simulation test`):** **29/29 zestawów testów PASS**.


