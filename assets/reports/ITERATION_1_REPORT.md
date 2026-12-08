# Alpenfront 1985 — Raport z Iteracji I (Geometria, proporcje, krzywizny i konstrukcja)

**Data:** 2026-12-07  
**Gałąź:** `assets/alpenfront-1985`  
**Stan wyjściowy (BEFORE):** commit `4ded442` (archiwum: [`assets/reports/iter1_before/`](file:///home/antigravity/DawidWrona92/WWIII/assets/reports/iter1_before))  
**Wynik audytu QC (`qc_audit.py`):** **50 / 50 PASS (0 błędów)**

---

## 1. Podsumowanie audytu stanu wyjściowego i przyczyn pierwotnych

Analiza wszystkich 50 istniejących modeli oraz narzędzi **Kuźni Assetów (`mpx`)** ujawniła cztery główne przyczyny kanciastości i uproszczeń z pierwszego przejścia:

1. **Nadużywanie prymitywów `box` i niskosegmentowych `cyl` (`seg=10–14`) w przepisach pojazdów i śmigłowców** — mimo że `mpx.gen.solids` natywnie wspiera wielosekcyjne bryły `loft` (z interpolacją Catmull-Rom `subdiv`), profile boczne `prism` + `with_arches` (wycięcia nadkoli), `frustum` (pancerz pochyły) oraz prawdziwe profile lotnicze **NACA (`wing`)**.
2. **Brak fazowania (bevel) brył prostopadłościennych** — surowe `box` miały ostre krawędzie 90° bez przejść świetlnych.
3. **Niskorozdzielczy, piksel-artowy styl renderowania QC (`"neutral"`) oraz brak widoku bez tekstur (CLAY)** — rendery kontrolne maskowały drobne błędy siatki przez pikselizację i brak weryfikacji czystej bryły.
4. **Jednorodna budowa postaci (`detail=1`, jednakowe `weight`/`muscle`) i uproszczone prymitywy 10 broni niestandardowych** (`seg=10–14`, kanciaste obudowy celowników i płyt oporowych).

---

## 2. Zmiany w narzędziach produkcyjnych (naprawa przyczyn u źródła)

- **[`assets/tools/alpen_geometry.py`](file:///home/antigravity/DawidWrona92/WWIII/assets/tools/alpen_geometry.py)** *(nowy moduł)*:
  - `beveled_box_part()` — zastępuje ostre pudełka 90° fazowanymi bryłami `loft` (superelipsa `p=4.0–5.5`, `n=16–20`).
  - `rounded_tube_lathe()` — generator gładkich, zaokrąglonych zbiorników, wyrzutni rakiet, reflektorów i gondoli (`seg=18–22`).
  - `HIGHRES_REALISM_STYLE` oraz `CLAY_STYLE` (`pixel_size=1`, `shading="smooth"`, `smooth_angle=42°`, 64 tony, AO, brak konturów piksel-art).
  - `clay_scene()` / `clay_mesh()` — podmiana materiałów na neutralną szarą glinę ([`alpen_clay.json`](file:///home/antigravity/DawidWrona92/WWIII/assets/materials/alpen_clay.json)) do kontroli geometrii bez tekstur.
  - `export_vehicle_lods()` — kontrolowana generacja **LOD1 (~50%)** i **LOD2 (~22%)** przez decymację QEM (`mpx.lod.decimate`) bez obniżania jakości modelu źródłowego LOD0.
- **[`assets/tools/forge_env.py`](file:///home/antigravity/DawidWrona92/WWIII/assets/tools/forge_env.py)** — zmodernizowane `render_vehicle_qc()` i `render_character_qc()`: 6-widokowe rendery wysokiej rozdzielczości ze wbudowanym panelem **CLAY ISO** dla każdego z 50 assetów.
- **[`assets/tools/gen_ground_vehicles.py`](file:///home/antigravity/DawidWrona92/WWIII/assets/tools/gen_ground_vehicles.py)** i **[`assets/tools/gen_helicopters.py`](file:///home/antigravity/DawidWrona92/WWIII/assets/tools/gen_helicopters.py)** — pełna przebudowa wszystkich 27 pojazdów, dział i śmigłowców + rozdzielenie wariantów `extends` na węzły podrzędne (`cargo_top`, `variant_kit`), co wyeliminowało nadpisywanie kadłubów bazowych.
- **[`assets/tools/build_lods.py`](file:///home/antigravity/DawidWrona92/WWIII/assets/tools/build_lods.py)** — automatyczny eksport 27 par LOD1/LOD2 do [`assets/out/lod/`](file:///home/antigravity/DawidWrona92/WWIII/assets/out/lod) (`lod_report.json`).
- **[`assets/tools/generate_weapons.py`](file:///home/antigravity/DawidWrona92/WWIII/assets/tools/generate_weapons.py)** i **[`assets/tools/generate_characters.py`](file:///home/antigravity/DawidWrona92/WWIII/assets/tools/generate_characters.py)** — przebudowa 10 broni (`segments=18–20`, rozszerzane kołnierze, profile fazowane) + zróżnicowanie anatomiczne 23 postaci (`weight`, `muscle`, `height`, `age`, zarost) + eksport postaci w `detail=2`.

---

## 3. Przebudowane modele — zakres 50 / 50

### A. Pojazdy naziemne i artyleria holowana (18 / 18 przebudowane)
- **USA (7):** `us_m151` (wyprofilowana maska `loft`, nadkola `with_arches`, wycieraczki, lusterka, klatka ROPS, resory piórowe), `us_m35` + `us_m35_service` + `us_m35_c2` (zaokrąglona maska motylkowa, wywinięte błotniki, łukowa plandeka / fazowany kontener S-280, wyciągarka, resory), `us_art` (M102 — okrągła płyta oporowa `lathe`, zbieżne ogony, kołyska `loft`, wielostopniowa lufa 105 mm).
- **ZSRR (11):** `su_uaz` + `su_uaz_recon` + `su_uaz_c2` (UAZ-469 + moduły rozpoznania/C2), `su_uaz_med` (**kompletna przebudowa UAZ-452 „Buchanka”** — pełny zaokrąglony kadłub `loft` z łukowym przodem, szybami, reflektorami i kogutem), `su_gaz` + `su_gaz_service` + `su_gaz_c2` (**przebudowa GAZ-66 „Szyszyga”** — zaokrąglona kabina wagonowa `loft`, koło zapasowe za kabiną, nadwozie K-66 Kung), `su_bmd1` + `su_bmd1k` (**przebudowa BMD-1** — ostry kadłub pływający `prism`, falochron, stożkowa wieża odlewana `lathe seg=26`, armata 73 mm 2A28 Grom + szyna 9M14 Malutka, pędniki wodne), `su_btrd` + `su_btrd_supply` (wydłużony kadłub 6-kołowy `prism`), `vdv_zu` (ZU-23-2 — podwójne lufy ze stożkowymi tłumikami płomienia `lathe`, celownik ZAP-23), `vdv_d30` (D-30 — trójramienne ogony, pochylona tarcza, górny oporopowrotnik, wielokomorowy hamulec wylotowy `lathe`).

### B. Śmigłowce (9 / 9 przebudowane)
Wszystkie 9 śmigłowców (`us_uh60`, `us_uh60_c2`, `us_uh60_med`, `us_ch47c`, `us_ah1s`, `us_oh58a`, `su_mi8`, `su_mi8_med`, `su_mi24`) otrzymały wielosekcyjne kadłuby `loft` (`n=22–26`, `subdiv=2`), łopaty wirników i usterzenia o przekroju lotniczym **NACA 0012 / 2412 (`wing`)**, opadające skrzydła `-12°` w Mi-24D, bliźniacze kroplowe osłony kabiny Mi-24D, bananowy kadłub i wielkie sponsony CH-47C, wąski kadłub AH-1S oraz zewnętrzne cylindryczne zbiorniki Mi-8T.

### C. Piechota, zespoły wsparcia i uzbrojenie (23 / 23 przebudowane)
Wszystkie 23 postacie (12 USA 101st Airborne + 11 ZSRR WDW) zostały przebudowane z `detail=2`, zróżnicowanymi proporcjami anatomicznymi (`height`, `age`, `weight`, `muscle`, zarost) oraz przebudowanymi 10 przepisami broni (`m16a1_m203`, `m60`, `m21`, `m47_dragon`, `bgm71_tow`, `fim92_stinger`, `m224_mortar`, `fagot_9k111`, `strela3_9k34`, `podnos_2b14`).

---

## 4. Statystyki geometrii BEFORE vs AFTER

| Kategoria | Liczba kart | Trójkąty BEFORE (suma) | Trójkąty AFTER LOD0 (suma) | Przyrost detalu | LOD1 / LOD2 | Audyt QC |
|---|---:|---:|---:|---:|---|---|
| Pojazdy naziemne i artyleria (`vehicle`) | 18 | 36 284 | **79 736** | **2.20×** | 18/18 par w `out/lod/` | **18/18 PASS** |
| Śmigłowce (`air`) | 9 | 38 052 | **77 488** | **2.04×** | 9/9 par w `out/lod/` | **9/9 PASS** |
| Piechota i zespoły wsparcia (`character`) | 23 | 367 522 | **373 366** | **1.02×** (`detail=2` + bronie) | szkielet + anim `walk` | **23/23 PASS** |
| **RAZEM** | **50** | **441 858** | **530 590** | **1.20×** | **27 par LOD1/LOD2** | **50/50 PASS** |

---

## 5. Porównania BEFORE / AFTER i rendery kontrolne CLAY

- **Pojazdy naziemne (BEFORE vs AFTER):** [`iter1_before_after_vehicles.png`](file:///home/antigravity/DawidWrona92/WWIII/assets/reports/iter1_before_after_vehicles.png)
- **Śmigłowce (BEFORE vs AFTER):** [`iter1_before_after_air.png`](file:///home/antigravity/DawidWrona92/WWIII/assets/reports/iter1_before_after_air.png)
- **Piechota 23/23 (BEFORE vs AFTER):** [`iter1_before_after_characters.png`](file:///home/antigravity/DawidWrona92/WWIII/assets/reports/iter1_before_after_characters.png)
- **Przegląd czystej geometrii bez tekstur (CLAY):** [`iter1_clay_overview.png`](file:///home/antigravity/DawidWrona92/WWIII/assets/reports/iter1_clay_overview.png)
- **Wszystkie 23 postacie w glinie (CLAY):** [`iter1_characters_clay_sheet.png`](file:///home/antigravity/DawidWrona92/WWIII/assets/reports/iter1_characters_clay_sheet.png)

---

## 6. Wykorzystane źródła referencyjne (wymiary 1:1 i konstrukcja)
- US Army TM 9-2320-218-10 (M151A2), TM 9-2320-209-10 (M35A2), FM 6-70 (M102 105 mm), Sikorsky Archives (UH-60A), Boeing/Vertipedia (CH-47C, AH-1S, OH-58A).
- ODIN WEG & Army Recognition (BMD-1, BTR-D, GAZ-66, UAZ-469, UAZ-452), Weaponsystems.net (D-30 2A18, ZU-23-2, Mi-24D, Mi-8T).

---

## 7. Wykryte niedoskonałości przekazane do Iteracji II (Materiały, detale i realizm)
1. **Albedo tkaniny `alpen_vdv_afghanka`:** w nowym płynnym stylu renderowania 64-tonowym ciemne tony Afghanki są zbyt ciemne (zlewają się w ciemny brąz) — do skalibrowania w Iteracji II.
2. **Brak kontekstowych śladów eksploatacji i mikrotaktur PBR:** pojazdy mają czysty, jednolity lakier bazowy (brak błota na dolnych partiach kadłuba i oponach, przetarć farby na krawędziach włazów, nitów/spawów, oznaczeń taktycznych i brudu polowego).
3. **Brak malowania maskującego twarzy i zużycia tkanin/butów** u zwiadowców i snajperów — do wdrożenia w Iteracji II.
