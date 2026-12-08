# Alpenfront 1985 — Katalog Assetów 3D (Kuźnia Assetów → Godot 4.x)

Kompletny, spójny wizualnie i historycznie (koniec września 1985) pipeline produkcyjny dla wszystkich **50 kanonicznych kart** z [`simulation/design/unit-catalog-aw06.json`](../simulation/design/unit-catalog-aw06.json) (USA 101st Airborne + ZSRR WDW 106. Gwardyjska Dywizja Powietrznodesantowa).

## Struktura katalogu
- `PRODUCTION_REGISTRY.md` — rejestr produkcji, weryfikowane wymiary 1:1, standard artystyczno-techniczny PBR, rozstrzygnięcia dokumentacyjne, rejestr licencji i wyniki kontroli jakości.
- `asset-catalog.json` — maszynowy manifest mapujący wszystkie 50 kart na przepisy, broń, podwozia bazowe, pliki `.glb` i arkusze QC.
- `materials/` — dedykowane materiały proceduralne Kuźni (`alpen_us_m81_woodland`, `alpen_vdv_afghanka`, `alpen_vdv_kzs_berezka`).
- `recipes/weapons/` — 11 nowych przepisów broni 1:1 (`m16a1`, `m16a1_m203`, `m60`, `m21`, `m47_dragon`, `bgm71_tow`, `fim92_stinger`, `m224_mortar`, `fagot_9k111`, `strela3_9k34`, `podnos_2b14`) + ponowne użycie `aks74`, `rpk74`, `pkm`, `svd` z `DawidWrona92/Skills`.
- `recipes/characters/` — 23 przepisy postaci piechoty i zespołów broni z kontrolowaną wariacją anatomii, twarzy, nakryć głowy i oporządzenia.
- `recipes/vehicles/` — 27 przepisów pojazdów kołowych, gąsienicowych, śmigłowców i artylerii holowanej (warianty zadaniowe przez `extends`).
- `tools/` — skrypty budowy (`build_benchmarks.py`, `build_all.py`, `make_master_sheet.py`, `qc_audit.py`).
- `out/` — wyeksportowane zasoby GLB 2.0, sidecary `.vehicle.json` dla Godota 4.x, wielowidokowe arkusze QC oraz zbiorcze arkusze spójności (`master_vehicles_sheet.png`, `master_air_sheet.png`, `master_characters_sheet.png`).

## Uruchomienie budowy i weryfikacji
Wymagane repozytorium Kuźni Assetów `../Skills` oraz Python 3.11+ z `numpy==2.3.5` i `pillow==11.3.0`:

```bash
# Wszystkie 27 pojazdów, śmigłowców i dział holowanych (~1–2 min):
python3 -u assets/tools/build_all.py --only vehicles --workers 2

# Wszystkie 23 jednostki piechoty i zespołów wsparcia (z możliwością wznawiania):
python3 -u assets/tools/build_all.py --only characters --workers 2 --skip-existing

# Zbiorcze arkusze spójności i automatyczny audyt QC (GLB 2.0, trójkąty, sidecary):
python3 assets/tools/make_master_sheet.py
python3 assets/tools/qc_audit.py
```
