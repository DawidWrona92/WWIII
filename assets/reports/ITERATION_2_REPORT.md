# Alpenfront 1985 — Raport z Iteracji II (Mikrodetale, materiały PBR, zużycie i zróżnicowanie)

**Data:** 2026-12-07  
**Gałąź:** `assets/alpenfront-1985`  
**Stan wyjściowy (BEFORE):** commit `501ee71` (koniec Iteracji I, archiwum: [`assets/reports/iter2_before/`](file:///home/antigravity/DawidWrona92/WWIII/assets/reports/iter2_before))  
**Końcowy wynik audytu QC (`qc_audit.py`):** **50 / 50 PASS (0 błędów)**  
**Regresja symulacji (`npm --prefix simulation test`):** **29 / 29 zestawów testów PASS**

---

## 1. Niezależny audyt modeli po Iteracji I

Po zakończeniu Iteracji I przeprowadzono niezależny audyt wizualny wszystkich 50 modeli. Wykryto następujące braki:
1. **Zbyt jednolity, „fabryczny” lakier pojazdów i śmigłowców** — brak matowej faktury CARC/4BO, kurzu alpejskiego, błota na dolnych partiach kadłubów, przetarć farby, pasów taktycznych i żółtych końcówek ostrzegawczych na łopatach wirników.
2. **Błąd selektora dodatkowych ramp w materiałach PBR (`"ramp"` vs `"variant"`)** — w `mpx.material_library` dodatkowe warstwy kamuflażu i zabrudzeń wymagają klucza `"variant"`. Naprawienie tego błędu u źródła natychmiast aktywowało wielowarstwowe zakurzenie, zacieki i łaty kamuflażu we wszystkich 50 assetach.
3. **Zbyt ciemne albedo `alpen_vdv_afghanka` i jednorodność twarzy/mundurów** — brak zróżnicowania wypłowienia tkanin pomiędzy egzemplarzami oraz brak malowania maskującego twarzy u zwiadowców i snajperów.

---

## 2. Nowe i skalibrowane materiały PBR (11 receptur w `assets/materials/`)

Wygenerowane przez [`assets/tools/generate_materials.py`](file:///home/antigravity/DawidWrona92/WWIII/assets/tools/generate_materials.py) (w 100% proceduralne / wolne od ograniczeń licencyjnych, spójne fizycznie wartości `roughness` i `metallic`):

| Materiał | Zastosowanie | Roughness / Metallic | Warstwy PBR i ślady eksploatacji |
|---|---|---|---|
| `alpen_us_carc_green` | Pojazdy USA (M151A2, M35A2, M102) | `0.82` / `0.12` | Matowy CARC 383 + alpejski kurz drogowy + łączenia blach |
| `alpen_su_4bo_green` | Pojazdy ZSRR (BMD-1, BTR-D, GAZ-66, UAZ-452, D-30, ZU-23-2) | `0.80` / `0.15` | 4BO Protective Green + błoto/kurz polowy + spawy pancerza |
| `alpen_heli_skin_us` | Śmigłowce USA (UH-60A, CH-47C, AH-1S, OH-58A) | `0.74` / `0.28` | Matowe aluminium lotnicze CARC + sadza turbin + linie nitów |
| `alpen_heli_skin_su` | Śmigłowce ZSRR (Mi-8T, Mi-24D) | `0.72` / `0.28` | Oliwkowe poszycie VVS + smugi spalin + linie nitów |
| `alpen_canvas_weathered` | Plandeki M35A2, GAZ-66, BTR-D Supply | `0.94` / `0.00` | Grube płótno brezentowe + zacieki deszczu/kurzu + przeszycia |
| `alpen_mud_splash` | Dolne progi, fartuchy błotne, osłony gąsienic | `0.93` / `0.00` | Zaschnięte alpejskie błoto i brud drogowy |
| `alpen_warning_yellow` | Końcówki łopat wirników wszystkich 9 śmigłowców | `0.65` / `0.10` | Matowa żółta farba ostrzegawcza |
| `alpen_gunmetal_worn` | Lufy, wieże, liny holownicze, maszty, okucia | `0.46` / `0.78` | Oksydowana stal z przetarciami krawędzi |
| `alpen_us_m81_woodland` | Umundurowanie 101st Airborne (12 kart) | `0.91` / `0.00` | 4-barwny M81 Woodland 50/50 NYCO + kurz polowy + szwy BDU |
| `alpen_vdv_afghanka` | Umundurowanie WDW (8 kart) | `0.92` / `0.00` | Wypłowiała bawełna khaki-oliwka + kurz alpejski + szwy |
| `alpen_vdv_kzs_berezka` | Kombinezon maskujący WDW (`vdv_scout`, `vdv_assault`, `vdv_sniper`) | `0.94` / `0.00` | Siatka KZS + wyblakłe liście brzozowe + przetarcia |

---

## 3. Mikrodetale i zróżnicowanie wprowadzone w 50 / 50 modelach

- **Pojazdy naziemne i artyleria (18 / 18):**
  - matowe powłoki CARC 383 i 4BO z warstwami kurzu i linii paneli,
  - czerwone światła tylne (`taillight`), pasy zaschniętego błota na dolnych partiach kadłubów i osłonach gąsienic (`alpen_mud_splash`),
  - białe oznaczenia taktyczne na maskach/burtach (USA + WDW),
  - narzędzia saperskie (łopata na burcie M35A2) oraz zewnętrzne liny holownicze na BMD-1 i BTR-D,
  - zaktualizowane 27 par **LOD1 / LOD2** w [`assets/out/lod/`](file:///home/antigravity/DawidWrona92/WWIII/assets/out/lod).
- **Śmigłowce (9 / 9):**
  - wszystkie łopaty wirników głównych otrzymały żółte pasy ostrzegawcze na zewnętrznych 8% rozpiętości (`alpen_warning_yellow`),
  - poszycia lotnicze z liniami nitów i smugami spalin turbinowych (`alpen_heli_skin_us` / `alpen_heli_skin_su`).
- **Piechota i zespoły wsparcia (23 / 23):**
  - kontrolowane zróżnicowanie wypłowienia mundurów pomiędzy kartami,
  - **malowanie maskujące twarzy** (oliwkowo-grafitowe) u zwiadowców i snajperów obu frakcji (`us_scout`, `us_sniper`, `vdv_scout`, `vdv_sniper`),
  - zachowane pełne zróżnicowanie anatomiczne (wzrost, wiek, masa, muskulatura, zarost) i zmodernizowane 10 broni z Iteracji I,
  - zaktualizowany generator tablic zbiorczych [`make_master_sheet.py`](file:///home/antigravity/DawidWrona92/WWIII/assets/tools/make_master_sheet.py) — produkuje zarówno [`master_characters_sheet.png`](file:///home/antigravity/DawidWrona92/WWIII/assets/out/master_characters_sheet.png) (PBR), jak i [`master_characters_clay_sheet.png`](file:///home/antigravity/DawidWrona92/WWIII/assets/out/master_characters_clay_sheet.png) (CLAY).

---

## 4. Końcowe statystyki geometrii i zasobów (Stan początkowy → Iteracja II)

| Kategoria | Karty | Trójkąty (przed) | Trójkąty (po Iter II LOD0) | Przyrost | Rozmiar GLB | Audyt QC |
|---|---:|---:|---:|---:|---:|---|
| Pojazdy naziemne i artyleria (`vehicle`) | 18 | 36 284 | **80 840** | **2.23×** | 10.4 MiB | **18/18 PASS** |
| Śmigłowce (`air`) | 9 | 38 052 | **80 208** | **2.11×** | 9.7 MiB | **9/9 PASS** |
| Piechota i zespoły wsparcia (`character`) | 23 | 367 522 | **373 366** | **1.02×** | 52.1 MiB | **23/23 PASS** |
| **RAZEM** | **50** | **441 858** | **534 414** | **1.21×** | **72.2 MiB** | **50/50 PASS** |

---

## 5. Porównania BEFORE / AFTER i końcowe tablice kontrolne

- **Pojazdy naziemne (Iter I vs Iter II):** [`iter2_before_after_vehicles.png`](file:///home/antigravity/DawidWrona92/WWIII/assets/reports/iter2_before_after_vehicles.png)
- **Śmigłowce (Iter I vs Iter II):** [`iter2_before_after_air.png`](file:///home/antigravity/DawidWrona92/WWIII/assets/reports/iter2_before_after_air.png)
- **Piechota 23/23 (Stan początkowy vs Iter II PBR):** [`iter2_before_after_characters.png`](file:///home/antigravity/DawidWrona92/WWIII/assets/reports/iter2_before_after_characters.png)
- **Końcowe tablice zbiorcze:** [`master_vehicles_sheet.png`](file:///home/antigravity/DawidWrona92/WWIII/assets/out/master_vehicles_sheet.png), [`master_air_sheet.png`](file:///home/antigravity/DawidWrona92/WWIII/assets/out/master_air_sheet.png), [`master_characters_sheet.png`](file:///home/antigravity/DawidWrona92/WWIII/assets/out/master_characters_sheet.png), [`master_characters_clay_sheet.png`](file:///home/antigravity/DawidWrona92/WWIII/assets/out/master_characters_clay_sheet.png)

---

## 6. Pozostałe ograniczenia i potencjalne dalsze kierunki (Godot 4.x)
- Eksport GLB Kuźni Assetów wypieka bazową mapę koloru (`baseColorTexture`) i gładkie normalne wierzchołkowe (`auto-smooth 40°`), natomiast parametry `roughness`/`metallic` i opcjonalne normal mapy detali mogą być dodatkowo wzmocnione przez shadery/materiały Godot 4.x na podstawie metadanych z `assets/materials/*.json`.
- Dla piechoty wyeksportowano pełny szkielet z klipem `walk` (oraz zweryfikowane pozy `IDLE/WALK/AIM/SHOOT` na wzorcu); kolejne klipy (`run`, `kneel`, `prone`, `shoot`) można dogrywać z tego samego szkieletu bez przebudowy geometrii.
