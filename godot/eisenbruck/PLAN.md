# Eisenbrück 3D — plan i stan

Mapa 3D dla `simulation/design/maps/eisenbruck.json` (**2200 × 1500 m**, realistyczny wycinek austriacko-niemieckiego miasta przemysłowego w dolinie rzecznej, wrzesień 1985).

| Krok | Zakres | Stan |
|---|---|---|
| 1. Blockout (v3) | Topografia doliny, otwarta rzeka Eisen, Starówka po obu brzegach z 3. mostem, autostrada A9 ze zjazdem, kolej przez centrum + railyard z 114 wagonami i fabryką, bazy Altes Werk i Ostmarkt, 11 dominant zwiadowczych | ✅ przyjęty 2026-12-16 |
| 2–3. Produkcja 3D i Godot | 41 modeli GLB z Kuźni Assetów (`eb_assets.py`), scena Godota (`eisenbruck.tscn`, `eisenbruck.gd`), 70 kafli terenu z `ground_albedo.png`, MultiMesh 1056 drzew, 747 struktur, 5 mostów, audyt i 8 renderów 3D | 🔶 do oceny (przed merge do `main`) |

## Krok 2–3 — Produkcja 3D i weryfikacja w Godocie 4.4.1

### Rendery 3D (WebP w `reviews/`)
- `reviews/krok2-01_overview_west.webp` — panorama RTS od zachodu (wieża ciśnień, wille, Starówka po obu brzegach, `Hauptbahnhof`, 3 mosty, Stadtpark, Railyard, Eisenwerk)
- `reviews/krok2-02_overview_east.webp` — panorama RTS od wschodu (Railyard z wagonami, silos, blokowiska ze szkołą, `Hochhaus Oststadt`, Starówka)
- `reviews/krok2-03_old_town_bridge.webp` — zbliżenie RTS na 3. most (`Alte Brücke`), Starówkę po obu brzegach i `Hochhaus`
- `reviews/krok2-04_railyard_factory.webp` — stacja rozrządowa (114 wagonów), silos (40 m), fabryka `Eisenwerk` (kominy 64 m/56 m) i `Ostmarkt`
- `reviews/krok2-05_villas_watertower.webp` — dzielnica willowa (`eb-west-villas`) i zabytkowa wieża ciśnień (38 m)
- `reviews/krok2-06_stadtpark_blocks.webp` — Stadtpark ze stawem, wieża widokowa (30 m), blokowiska i boisko szkolne
- `reviews/krok2-07_street_old_town.webp` — widok z poziomu ulicy: `Marktplatz`, kościół `St. Barbara` (46 m) i kamienice
- `reviews/krok2-08_street_bridge.webp` — widok z poziomu ulicy na rzekę Eisen, 3. most i wschodnią Starówkę

### Wyniki pomiarów i testów
- **Wypiek (`bake.py --rebuild-models`):** 11,3 s — 41 kitów GLB z Kuźni Assetów, 747 struktur, 5 mostów, 1056 drzew, `ground_albedo.png` (2200×1500 px).
- **Audyt Godota 4.4.1 (`--audit` + `--capture`, OpenGL3 / llvmpipe):** `AUDIT_OK`, 0 błędów skryptu, czas ładowania sceny **9,29 s** (70 kafli terenu, 747 budynków, 5 mostów, 1056 drzew w `MultiMeshInstance3D`, 11 dominant zwiadowczych).
- **Testy symulacji:** `aw18` (4/4), `aw20_23` (8/8), `aw26` (3/3), `aw27` (5/5) — PASS.

### Uczciwa lista słabych stron (do dalszego dopracowania po odbiorze)
- Drzewa w scenie używają lekkiego `MultiMeshInstance3D` z prostą geometrią pni i koron (dla szybkiego renderu na llvmpipe); na docelowym GPU można je podmienić na pełne siatki z Kuźni Drzew (`tree_broadleaf.glb` / `tree_conifer.glb` są już wyeksportowane w `baked/models/`).
- W widoku z poziomu ulicy (`07`, `08`) tekstura podłoża `ground_albedo.png` (1 m/px) jest lekko miękka na bliskim planie — na etapie dopieszczania warto dodać shader detalu (tiling asfaltu/bruku/trawy z `godot/waldpass/materials/`).
- Brak jeszcze drobnego „dressingu” ulicznego (latarnie, zaparkowane cywilne auta, płotki posesji) i fizycznych kolizji budynków (`StaticBody3D` jest do dodania przy integracji z rozgrywką).
- Testy neutralności AI w Simulation Lab (`aw28..aw32`, 128 meczów) nie były jeszcze ponownie uruchamiane na nowym kontrakcie `2200 × 1500 m`.
