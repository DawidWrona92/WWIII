# Waldpass w Godocie

Waldpass to mapa **2000 × 1300 m** w skali 1:1: zmyślona alpejska przełęcz z wsią, dwiema bazami, jeziorkami, potokami i gospodarstwami. Jeden metr w kontrakcie to jedna jednostka Godota. Współrzędne kontraktu `x, y, elevationM` przechodzą na `X, Z, Y`. Północ jest przy `Z = 0`.

Rzeźbę, wodę, drogi, wieś, pola, las i szczegóły ulic robi z przepisu Kuźnia Assetów (`forge.landscape.v1`). Wypiek zamienia ten krajobraz na kontrakt symulacji, teren, modele, osłony i rekwizyty. Nie ma współrzędnych wpisanych ręcznie: zmiana przepisu daje całą nową mapę.

## Źródła

| Plik w `source/` | Co opisuje |
|---|---|
| `landscape.json` | krajobraz: doliny, woda, miejsca, drogi, budynki, styl ulic (`streets`), roślinność |
| `map.json` | co z tego jest w grze: sektory, bazy, trasy, wygląd domów, wieże, kadry |
| `building_kits.json` | bryły budynków według rodzaju |
| `dressing.json` | drzewa tej gry i ich wysokości (`world`), reguły osłon i rekwizytów (`dress`: płoty, bramy i auta miejsc, granice pól, rzeczy przy budynkach i drogach), osłony punktów kontraktu (`sites`, `chokepoints`), rośliny i kamienie (`scatter`), gęstość drzew, zasięg lasu za granicą mapy (`wood_beyond_m`) |
| `bake.py` | wypiek: kontrakt, trasy, wieże i zapis; wodę, maski, mosty, drogi, budynki i rozstawianie liczy Kuźnia (`forge.gen.landscape_world`, `landscape_dress`) |
| `dressing.py`, `kits.py`, `tactical*.py` | rekwizyty tej gry, ich obrysy (`pieces()`) i modele |

## Wypiek i uruchomienie

Najprościej `python3 bake_all.py` z głównego katalogu; przypięty commit Kuźni jest w tym pliku (`SKILLS_PIN`). Ręcznie (Godot 4.6.3, Python 3.11+):

```bash
python3 -m venv /tmp/waldpass-venv
/tmp/waldpass-venv/bin/python -m pip install -r ../Skills/asset-forge/tests/requirements.txt
OPENBLAS_NUM_THREADS=1 /tmp/waldpass-venv/bin/python godot/waldpass/source/bake.py --skills ../Skills --jobs 4
godot --path . res://godot/waldpass/waldpass.tscn
```

Po celowej zmianie mapy dodaj `--write`: zapisuje kontrakt `simulation/design/maps/waldpass.json` i siatkę widoczności, które trzeba zacommitować. `--data-only` odświeża teren i rozmieszczenie bez modeli.

W podglądzie: WASD lub środkowy przycisk przesuwa, prawy obraca, rolka zbliża, **M** zmienia nakładkę trybu, **O** nakładkę sektorów, 1–5 to widoki. **F** przełącza spacer na wysokości oczu, **G** pokazuje klasy podłoża, **T** przenosi na wieżę obserwacyjną, Escape wraca do kamery RTS.

```bash
godot --path . res://godot/waldpass/waldpass.tscn -- --capture /tmp/waldpass --views overview,rts,village
godot --path . res://godot/waldpass/waldpass.tscn -- --tour /tmp/waldpass-spacer
```

`--no-tactical` i `--no-surroundings` wyłączają osłony i otoczenie do porównań.

## Co powstaje w `baked/` (poza gitem)

- `world.json`: kontrakt z SHA-256, trasy, budynki z dojściami, rekwizyty, chodniki (`walks`), przeprawy (`decks`), woda, las za granicą mapy;
- `heights.f32`: siatka wysokości little endian, wiersze od północy; `terrain-mask.png`, `hydrology.png` (wilgotność, głębokość, bruk), `surface-index.png`: maski podłoża, piksel `i` to metr `i`;
- `carriageways.f32`: wszystkie drogi jako siatka na terenie (trójkąty, float32: x, y, z, metry od osi, pół szerokości, rodzaj: 1 asfalt, 2 droga gruntowa, 3 ścieżka, 4 pobocze, 5 dojazd i plac żwirowy), rysowane materiałem gruntu;
- `models/`: GLB z materiałami Kuźni, tekstury jednego materiału na wspólnej karcie (`pack=True`); `streets.glb` to chodniki, przejścia i wpusty wsi. [Materiały terenu i licencje](materials/README.md) są w repozytorium.

- `audit/`: plan świata i grunt dla ścisłego audytu Kuźni: `python ../Skills/asset-forge/tools/audit_world.py godot/waldpass/baked/audit/plan.json --height godot/waldpass/baked/audit/ground.npz --out /tmp/audyt`.

## Integracja

Scena udostępnia `terrain.height_at(x, z)` (z mostami i chodnikami), markery z metryką kontraktu i `route_network.path(from, to, vehicle)`. Warstwa kolizji 1 to grunt, warstwa 2 to przeszkody. O widoczności i osłonach rozstrzyga symulacja; promienie sceny służą kontroli.

Za granicą mapy teren, droga i las ciągną się dalej tylko do oglądania (`surroundings.gd`). Przy krawędzi las jest taki sam jak wewnątrz, z tych samych modeli drzew, a dalekie gospodarstwa to budynki z tej mapy.

## Weryfikacja

```bash
python3 godot/waldpass/tests/audit_bake.py
python3 godot/waldpass/source/contract_sync.py --check
python3 godot/waldpass/source/visibility.py --check
godot --headless --path . res://godot/waldpass/waldpass.tscn -- --audit /tmp/waldpass-audit.json
godot --headless --path . -s res://godot/tests/bridge_replay_test.gd
(cd simulation && npm test)
```

## Renderowanie, detale środowiska i wnioski do Kuźni Assetów

- **Forward+ (Vulkan), SSAO, SSR, ACES i FSR 2.2:** projekt działa w `forward_plus` (`project.godot`), z oświetleniem z nieba (`AMBIENT_SOURCE_SKY`), tonemappingiem `ACES`, SSAO, SSR (kontrolowanymi per preset w `Graphics.gd`) oraz skalowaniem AMD FSR 2.2 poniżej 100%.
- **3-poziomowy LOD drzew (`source/assets.py`, `source/bake.py`, `tree_impostor.gdshader`, `waldpass.gd`):**
  - LOD0 (`0–48 m`): drewno z modelu Kuźni i gałązki na płatach (`landscape_look/crowns.gd`): `~2,0k` trójkątów dla świerku, `~5,0k` dla lipy; spójny odcień per drzewo w `MultiMesh`.
  - LOD1 (`48–320 m`, cień z uproszczonej bryły): te same korony z mniejszej liczby większych płatów (`~0,45k` i `~1,3k` trójkątów), liczone przy starcie z modelu LOD0. Plików `-mid` z wypieku gra nie wczytuje.
  - LOD2 (`> 320 m`): oświetlony PBR impostor (`8 kierunków × 128 px`, `painted-rts` bez czarnego konturu pixel-artowego, sferyczna normalna korony, `filter_linear_mipmap`, `BACKLIGHT`).
  - Wszystko, co stoi na mapie w wielu sztukach, rysuje `prop_field.gd`: jedna grupa na siatkę i zasięg odległości, wypełniana z komórek 40 m, gdy kamera przejdzie 6 m albo się obróci; komórki poza kadrem są pomijane. Przedmiot bez własnego dalekiego modelu dostaje od 170 m prostszą siatkę bez cienia. Dalekie drzewa wszystkich gatunków to jedna warstwa kart z tablicą tekstur. Poziomy zmieniają się skokiem, bez przenikania. Drobnica (`understory`, `tuft`, `scree`, `fence`, `woodpile`) nie rzuca cieni.
- **Zarośla i młode drzewa** (`wilds.gd`): sadzone przy starcie na krzewach wypieku i między starymi drzewami lasu, tylko dla oka i tylko tam, gdzie siatka widoczności i tak daje ukrycie. Bez ekranu (`--headless`) ich nie ma.
- **Wygląd krajobrazu** (`godot/landscape_look/`): niebo, światło, mgła, barwy roślin i gruntu, niezależne od mapy.
- **Żywa trawa 3D na GPU** (`grass_field.gd`, `grass.gdshader`). Jeden MultiMesh mieści 9856 bazowych kęp rozstawionych co 1,85 m z losowym przesunięciem oraz 2101 dodatkowych kęp w promieniu 48 m od środka. Od średnich ustawień druga siatka zagęszcza trawę w zbliżeniu. Dodatkowe źdźbła zanikają po bokach oraz przy oddalaniu kamery od 42 do 140 m. Od 140 m rysowanych jest najwyżej 9856 kęp. Shader odtwarza wysokość z trójkątów terenu i wygasza bazowe kępy w pasie około 58–102 m od środka. Oddalanie kamery od punktu skupienia od 160 do 320 m dodatkowo zmniejsza bazowe źdźbła. Od 320 m MultiMesh jest ukryty. Kępa ma 4 płaty z roślinami na niskich ustawieniach, 7 na średnich i 17 na wysokich oraz ultra, po dwa trójkąty. Osiem gatunków jest narysowanych w atlasie `landscape_look/meadow.png` (rysuje go `make_meadow.py`), a shader sadzi je płatami: sucha trawa, szczaw, zioła i kwiaty. Na skoszonej łące zostaje sama niska trawa.
- **Kałuże i mokre powierzchnie** (`terrain.gdshader`). Maska hydrologiczna z wypieku wyznacza wilgotne miejsca na łąkach. Na drogach zatrzymywanie deszczu zależy też od maski nawierzchni. W oddali rośnie szorstkość kałuż, żeby ograniczyć jaskrawe refleksy.
- **Rekomendacje do przeniesienia do Kuźni Assetów (`Skills`):**
  1. **Kuźnia Drzew (`11.6`):** dodać gotowy preset eksportu 3-poziomowego LOD (`mesh` + `foliage_cards` + 8-kierunkowy impostor `painted-rts` bez czarnego obrysu), scalanie bezteksturowych powierzchni w 1 draw call oraz wyrównaną ekspozycję między `mesh` a wypiekanymi kartami/impostorem (dziś `painted-rts` ma `exposure: 1.24`, co wymaga korekty po stronie Godota).
  2. **Adapter Godota (`9.9` / `11.7`):** dodać do wspólnego adaptera Godota w Kuźni gotowy oświetlony shader impostora ze sferyczną normalną (`tree_impostor.gdshader`), lekki moduł pierścienia trawy GPU (`grass_field.gd` + `grass.gdshader`) czytający mapy z Kuźni Terenu oraz warstwę mokrości i kałuż PBR+SSR w `ground_layers.gdshader`.
  3. **Postacie RTS (`7.2` / `12.1`):** udostępnić w eksporcie gotowy lekki wariant siatki RTS (~2 tys. trójkątów) obok pełnego wariantu ~16,5 tys. trójkątów.

