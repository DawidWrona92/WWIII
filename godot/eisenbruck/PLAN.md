# Eisenbrück 3D — plan i stan

Mapa 3D dla `simulation/design/maps/eisenbruck.json` (**2200 × 1500 m**, realistyczny wycinek austriacko-niemieckiego miasta przemysłowego w dolinie rzecznej, wrzesień 1985).

| Krok | Zakres | Stan |
|---|---|---|
| 1. Blockout (v3) | Topografia doliny, otwarta rzeka Eisen, Starówka po obu brzegach z 3. mostem, autostrada A9 ze zjazdem, kolej przez centrum + railyard z 114 wagonami i fabryką, bazy Altes Werk i Ostmarkt, 11 dominant zwiadowczych | ✅ przyjęty 2026-12-16 |
| 2. Produkcja 3D (bazowa) | 41 modeli GLB z Kuźni Assetów (`eb_assets.py`), scena Godota (`eisenbruck.tscn`, `eisenbruck.gd`), 70 kafli terenu, 747 struktur, 5 mostów, 1056 drzew | ✅ zacommitowany (`a0d8076`) |
| 3. Realizm WARNO / WiC (detale 1+2+3) | Teren PBR CC0 (`eb_terrain.gdshader`), alpejska woda z Fresnelem (`eb_water.gdshader`), pasy jezdni, wieloklastrowe jesienne drzewa, ulepszony kościół St. Barbara, bloki L-kształtne, 942 elementy dressingu miejskiego (`eb_dressing.py`) | ✅ zacommitowany (`0201aa7`) |
| 4. Iteracja I (PROMPT 2) — Urbanistyka i dostępność | Audyt działek (`audit_city.py`: 81 → **0** błędów), usunięcie kolizji 9 landmarków z drogami, ulice dojazdowe, pierzeje + podjazdy + garaże (1086 struktur), czyste żywopłoty, widoczny `AlpineHorizon` | ✅ zacommitowany (`4da5cf3`) |
| 5. Prompt 3, Iteracja I — Infrastruktura uliczna 1985 | Reuse `waldpass/source/civil_vehicles.py` & `dressing_assets.py` + miejskie rozszerzenia (78 kitów GLB, 1169 elementów dressingu): żółte linie StVO 1985, zebry, 344 pojazdy 1985, 6 lokali usługowych, 4 sygnalizacje, 6 przystanków | ✅ zacommitowany (`f9918a1`) |
| 6. Prompt 4, Iteracja I — Środowisko piechoty | `eb_tactical.py`: niezależny rejestr właściwości gry (`cover`/`concealment`/`blocksLos`/role budynków), reuse `waldpass/source/tactical_assets.py` (93 kity GLB), **1690** instancji 3D roślinności ukrycia (14 pasów w MultiMesh), **31** naturalnych osłon miejskich/narracyjnych, flaga `--no-tactical`. Raport: `reviews/p4-iter1-srodowisko-piechoty.md` | 🔶 do oceny (przed P4 Iteracją II) |
| 7. Prompt 4, Iteracje II–IV | II: sieć komunikacyjna, klasy nawierzchni i rzeka; III: `contract_sync.py`, `environment_query.gd`, `route_network.gd`, mapy warstw kontrolnych i audyt komórkowy; IV: `npm test`, Simulation Lab (`swapMapPositions`), profilowanie Godot i regresja Waldpass | ⬜ oczekuje po odbiorze P4 Iteracji I |

## Krok 3 — Pass realizmu WARNO / World in Conflict

### Plansze porównawcze PRZED / PO (WebP w `reviews/`)
- `reviews/porownanie-03_old_town_bridge.webp` — Starówka, rzeka Eisen, 3. most, pasy drogowe, auta, latarnie, bloki L
- `reviews/porownanie-04_railyard_factory.webp` — Stacja kolejowa (114 wagonów), kontenery, latarnie, fabryka Eisenwerk
- `reviews/porownanie-07_street_old_town.webp` — Poziom ulicy: nowy kościół St. Barbara (dach dwuspadowy, absyda, okna gotyckie, krzyż), latarnie, auta

### Wszystkie 8 renderów 3D po zmianach (`reviews/krok3-warno-*.webp`)
- `krok3-warno-01_overview_west.webp`, `02_overview_east.webp`, `03_old_town_bridge.webp`, `04_railyard_factory.webp`, `05_villas_watertower.webp`, `06_stadtpark_blocks.webp`, `07_street_old_town.webp`, `08_street_bridge.webp`

### Zweryfikowane wyniki
- **Wypiek (`bake.py --rebuild-models`):** 42 kity GLB, `ground_albedo.png` + `terrain_splat.png` (PBR RGBA), 747 struktur, 5 mostów, 1056 drzew, **942 elementy dressingu** (`lamps: 394`, `cars: 239`, `hedges: 224`, `containers: 68`, `tents: 7`, `barricades: 10`).
- **Audyt Godota 4.4.1 (`--audit` + `--capture`, OpenGL3/llvmpipe):** `AUDIT_OK`, 0 błędów skryptu i shaderów, czas ładowania **10,62 s**.

### Uczciwa lista słabych stron (do ewentualnej kolejnej rundy)
- Pierścień gór na horyzoncie (`AlpineHorizon`) w `eisenbruck.gd` ma odwrócony winding trójkątów (przy domyślnym `cull_back` nie rysuje się z góry — wymaga 1 linii `mmat.cull_mode = BaseMaterial3D.CULL_DISABLED`).
- Na ujęciu z poziomu ulicy (`07_street_old_town`) pojedyncze skrajne latarnie/auta stoją blisko kamery, a dach kościoła ma schodkowy kształt z 5 warstw zamiast gładkiego pryzmatu `gable_roof`.
- Auta cywilne i drzewa w `MultiMesh` są lekkimi uproszczonymi bryłami (idealnymi z kamery RTS, prostszymi z bardzo bliska); na docelowym GPU można podmienić na bogatsze siatki z Kuźni Assetów.
- Brak jeszcze kolizji fizycznych budynków (`StaticBody3D`) i ponownego przebiegu macierzy neutralności AI w Simulation Lab (`aw28..aw32`).
