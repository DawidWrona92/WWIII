# Waldpass w Godocie

Waldpass to scena środowiskowa w skali **3200 × 2000 m**. Jeden metr w kontrakcie odpowiada jednej jednostce Godota. Współrzędne kontraktu `x, y, elevationM` przechodzą na `X, Z, Y`. Północ jest przy `Z = 0`.

## Wypiek i uruchomienie

Z głównego katalogu WWIII. Potrzebne są Godot 4.6.3, Python 3.11+ oraz Kuźnia Assetów, sprawdzona z repozytorium Skills na `07a90392fe75df093708f4141d826b16a789ac8d`.

```bash
python3 -m venv /tmp/waldpass-venv
/tmp/waldpass-venv/bin/python -m pip install -r ../Skills/modern-pixel/tests/requirements.txt
OPENBLAS_NUM_THREADS=1 /tmp/waldpass-venv/bin/python godot/waldpass/source/bake.py --skills ../Skills --jobs 4
python3 godot/waldpass/source/contract_sync.py --write   # osłona, ukrycie i długości dróg w kontrakcie
python3 godot/waldpass/source/visibility.py --write      # siatka widoczności dla symulacji i stref w grze
godot --path . res://godot/waldpass/waldpass.tscn
```

W środowisku WWIII z onboardingu można użyć `/workspace/.wwiii-tools/skills-venv/bin/python` i `/workspace/.wwiii-tools/godot/godot`. Interfejs podglądu obsługuje przesuwanie WASD lub środkowym przyciskiem, obrót prawym przyciskiem, zbliżenie rolką, zmianę nakładki trybu klawiszem M i widoki klawiszami 1–5.

## Przegląd iteracji

- [Osada i dojścia](reviews/01-osada.md)
- [Krajobraz i hydrologia](reviews/02-krajobraz.md)
- [Geometria i dane dla gry](reviews/03-funkcjonalnosc.md)
- [Inspekcja końcowa](reviews/04-inspekcja.md)
- [Taras wioski, asfalt i wieże](reviews/06-wioska.md)

Klawisz **F** przełącza między spacerem na wysokości oczu a kamerą RTS. W trybie spaceru działają WASD i rozglądanie myszą, a Escape przywraca kamerę RTS. **G** pokazuje klasy podłoża w trybie RTS. **T** przenosi na kolejną platformę obserwacyjną. Na wieży obowiązuje sterowanie ze spaceru. Escape wraca do kamery RTS.

```bash
godot --path . res://godot/waldpass/waldpass.tscn -- --tour /tmp/waldpass-spacer
godot --path . res://godot/waldpass/waldpass.tscn -- --survey --capture /tmp/waldpass-diagnoza --views overview,rts
```

Trasa inspekcji zapisuje kadry posesji, lokalnych ulic i punktów krajobrazowych. Zapytania do sceny opisuje [raport funkcjonalności](reviews/03-funkcjonalnosc.md).

### Environmental storytelling i dalszy krajobraz

- [Iteracja I — infrastruktura cywilna](reviews/07-infrastruktura-cywilna.md)
- [Iteracja II — przerwane życie](reviews/08-przerwane-zycie.md)
- [Iteracja III — las i pastwiska](reviews/09-las-i-pastwiska.md)
- [Iteracja IV — otoczenie mapy](reviews/10-otoczenie.md)

Wypiek dodaje zestawy rekwizytów z `source/dressing-*.json`. Opcja `--dressing-only` odświeża ich położenie, GLB i manifest na wcześniej wypieczonym terenie. Sceny i nowe modele są gotowe do uruchomienia z dołączonej paczki.

Scena obsługuje `--dressing-through 0…3` do porównań kolejnych iteracji i `--no-surroundings` do kontroli warstw zewnętrznych. Klawisz **O** przełącza nakładkę sektorów. Przy krawędzi wyświetla się komunikat o granicy obszaru działań.

```bash
godot --path . res://godot/waldpass/waldpass.tscn -- --tour /tmp/ulica --tour-views przystanek,ulica,dostawa,mostek
godot --path . res://godot/waldpass/waldpass.tscn -- --capture /tmp/granice --views east_edge,east_close,west_edge,south_edge,max_zoom
```

### Taktyczne dopracowanie Waldpass

- [Iteracja I — osłony i ukrycie](reviews/11-oslony-i-ukrycie.md)
- [Iteracja II — sieć i podłoże](reviews/12-siec-i-podloze.md)
- [Iteracja III — skrzyżowania i tereny przejściowe](reviews/13-spojnosc-srodowiska.md)
- [Iteracja IV — walidacja taktyczna](reviews/14-walidacja-taktyczna.md)
- [Etap 5 — osłony dla piechoty i storytelling w skali RTS](reviews/15-oslony-i-storytelling-rts.md)
- [Etap 6 — mapa 3D spięta z symulacją i AI](reviews/16-mapa-symulacja-ai.md)

`--tactical-only` odświeża osłony, roślinność i modele na gotowym wypieku. Do porównań sceny służy `--no-tactical`. **G** w spacerze przełącza odczyt podłoża, roślinności i osłony wskazywanej wzrokiem.

```bash
python godot/waldpass/tests/audit_tactical.py --out /tmp/waldpass-mapy
node simulation/engine/cli.js --map waldpass --mode extraction --seed 42 --us airmobile --vdv mechanized --swap
```

## Materiały produkcyjne

- [layout.json](source/layout.json) zawiera przebiegi tras, parametry rzeźby i płaty lasu. [settlement.json](source/settlement.json) zawiera działki, dojazdy, pola, rekwizyty i wymiary typów zabudowy.
- `baked/maps/` zawiera 16-bitowy PNG wysokości, mapy topografii, dróg, budynków, roślinności, kolizji z przechodniością i sektorów. Wysokości w PNG są liniowe od 550 m do 1080 m n.p.m. Zieleń mapy przechodniości odpowiada stokom do 32°, brąz większym spadkom, jasne linie trasom, a ciemne obrysy i punkty przeszkodom.
- `baked/models/` zawiera wygenerowane GLB z materiałami Kuźni. [Materiały terenu i rejestr licencji](materials/README.md) są w repozytorium.
- `baked/world.json` zawiera kontrakt AW-17 z całą metryką sektorów, parametrami ruchu i SHA-256 źródła, współrzędne rzeczywistych ścieżek, działki i listę zewnętrznych względem sceny modeli. `baked/heights.f32` to siatka little endian w kolejności wierszy od północy do południa.
- Opcja `--jobs 4` rozdziela eksport niezależnych budynków na cztery procesy. W Godocie teren ma kafle 200 × 200 m z identyczną geometrią renderu i kolizji. Kafle roślinności wykorzystują MultiMesh, frustum culling i dwa modele drzew o różnych budżetach. Fizyka używa prostych pni i przybliżonych obrysów budynków oraz skał.

## Etapy

[Układ przestrzenny](ITERATION-1.md) · [Środowisko](ITERATION-2.md) · [Audyt końcowy](ITERATION-3.md)

## Integracja

Scena udostępnia `terrain.height_at(x, z)`, markery z pełną metryką kontraktu i `route_network.path(from, to, vehicle)`. Wynik ścieżki zawiera punkty 3D i koszt z AW-17. Ścieżki zablokowane dla pojazdów pozostają dostępne piechocie zgodnie z kontraktem. Przebiegi architektoniczne do gospodarstw są dekoracją, bez zmian grafu gry. Warstwa kolizji 1 to grunt, warstwa 2 to przeszkody.

Docelowy frontend może rysować jednostki i cele z `observe(side)`, a rozkazy kierować przez `submitOrders`. Symulacja v0.9 pozostaje źródłem prawdy o widoczności i osłonach. Fizyczne promienie sceny służą do kontroli wizualnej, a włączenie ich do mechaniki wymaga odrębnej decyzji projektowej.

## Weryfikacja

```bash
node simulation/tests/aw17.test.js
python godot/waldpass/tests/audit_bake.py
godot --headless --path . res://godot/waldpass/waldpass.tscn -- --audit /tmp/waldpass-audit.json
godot --path . res://godot/waldpass/waldpass.tscn -- --neutral --capture /tmp/waldpass-neutral
godot --path . res://godot/waldpass/waldpass.tscn -- --capture /tmp/waldpass-render
```

Rejestr jakości i pomiary wydajności dotyczą wyrenderowanej sceny i sprzętu testowego. Uruchomienie na docelowym sprzęcie z jednostkami i AI jest osobnym kryterium odbioru.

## Renderowanie, detale środowiska i wnioski do Kuźni Assetów

- **Forward+ (Vulkan), SSAO, SSR, ACES i FSR 2.2:** projekt działa w `forward_plus` (`project.godot`), z oświetleniem z nieba (`AMBIENT_SOURCE_SKY`), tonemappingiem `ACES`, SSAO, SSR (kontrolowanymi per preset w `Graphics.gd`) oraz skalowaniem AMD FSR 2.2 poniżej 100%.
- **3-poziomowy LOD drzew (`source/assets.py`, `source/bake.py`, `tree_impostor.gdshader`, `waldpass.gd`):**
  - LOD0 (`0–105 m`): zoptymalizowana siatka 3D (`~7,6k` trójkątów dla świerku, `9391–9511` dla lipy), bezteksturowe powierzchnie scalone w 1 draw call (`_combine_parts`), `backlight` na liściach i spójny odcień per drzewo w `MultiMesh`.
  - LOD1 (`105–320 m`): karty koron 3D `foliage_cards` (`~1,3k` trójkątów dla świerku, `3587–3807` dla lipy) w stylu `painted-rts`.
  - LOD2 (`> 320 m`): oświetlony PBR impostor (`8 kierunków × 128 px`, `painted-rts` bez czarnego konturu pixel-artowego, sferyczna normalna korony, `filter_linear_mipmap`, `BACKLIGHT`).
  - Strefy przestrzenne `180 × 180 m` (zamiast `500 × 650 m`) eliminują błędne przełączanie LOD i redukują liczbę trójkątów w kadrze 2,4–4,5×; drobnica (`understory`, `tuft`, `scree`, `fence`, `woodpile`) nie rzuca cieni.
- **Żywa trawa 3D na GPU** (`grass_field.gd`, `grass.gdshader`). Jeden MultiMesh, 9856 kępek rozstawionych co 1,85 m z losowym przesunięciem w komórce. Shader odtwarza wysokość z trójkątów terenu i wygasza kępki w pasie około 58–102 m od środka. Oddalanie kamery od punktu skupienia od 160 do 320 m dodatkowo zmniejsza źdźbła. Od 320 m MultiMesh jest ukryty. Ustawienie zasięgu widoku dobiera 5 trójkątów na kępkę na niskich ustawieniach, 7 na średnich i 21 na wysokich oraz ultra.
- **Kałuże i mokre powierzchnie** (`terrain.gdshader`). Maska hydrologiczna z wypieku wyznacza wilgotne miejsca na łąkach. Na drogach zatrzymywanie deszczu zależy też od maski nawierzchni. W oddali rośnie szorstkość kałuż, żeby ograniczyć jaskrawe refleksy.
- **Rekomendacje do przeniesienia do Kuźni Assetów (`Skills`):**
  1. **Kuźnia Drzew (`11.6`):** dodać gotowy preset eksportu 3-poziomowego LOD (`mesh` + `foliage_cards` + 8-kierunkowy impostor `painted-rts` bez czarnego obrysu), scalanie bezteksturowych powierzchni w 1 draw call oraz wyrównaną ekspozycję między `mesh` a wypiekanymi kartami/impostorem (dziś `painted-rts` ma `exposure: 1.24`, co wymaga korekty po stronie Godota).
  2. **Adapter Godota (`9.9` / `11.7`):** dodać do wspólnego adaptera Godota w Kuźni gotowy oświetlony shader impostora ze sferyczną normalną (`tree_impostor.gdshader`), lekki moduł pierścienia trawy GPU (`grass_field.gd` + `grass.gdshader`) czytający mapy z Kuźni Terenu oraz warstwę mokrości i kałuż PBR+SSR w `ground_layers.gdshader`.
  3. **Postacie RTS (`7.2` / `12.1`):** udostępnić w eksporcie gotowy lekki wariant siatki RTS (~2 tys. trójkątów) obok pełnego wariantu ~16,5 tys. trójkątów.

