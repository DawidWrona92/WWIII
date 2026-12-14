# Waldpass • dokumentacja zmian graficznych

**ALPENFRONT 1985** · 14 grudnia 2026 · gałąź `graphics/visual-quality-performance` · stan kodu `7400be1`

Przewodnik obejmuje wykonane etapy 1.1–1.2, 2.1–2.4, 3.1–3.4 i 4.1–4.2. Dawid zaakceptował zmiany do 4.1 włącznie. Ślady użytkowania z etapu 4.2 czekają na ocenę. Kolejność dalszych prac, szczegółowe procedury i historię pomiarów zawiera [plan grafiki](PLAN-GRAFIKI.md).

## Jak czytać wyniki

Każda para pokazuje ten sam kadr przed konkretną zmianą i po niej. Punkty odniesienia zmieniają się między etapami. Przykładowo porównanie poboczy zawiera już poprawione łąki po obu stronach.

Użyliśmy Godota 4.6.3, trybu Compatibility, OpenGL przez Mesa llvmpipe i średnich ustawień jakości. Okno ma 1280 × 720, a zapisany obraz gry 1152 × 720. Stały krok 30 klatek na sekundę służy powtarzalności testu. **Rzeczywista płynność na sprzętowym GPU pozostaje niezmierzona.** Liczby trójkątów i prymitywów opisują tylko wskazaną warstwę obrazu.

## 1. Stałe kadry i przejazd kamery

Wersja `46889c9` ustala trzy punkty odniesienia. [Wieś](baselines/graphics/village.webp) służy do oceny czytelności z góry, [skraj lasu](baselines/graphics/forest.webp) pokazuje kontakt drzew z gruntem, a [drużyna z transportem](baselines/graphics/squad.webp) pokazuje skalę detalu przy zbliżeniu. Dwa uruchomienia bazowe dały identyczne obrazy. Dla każdej kamery test zapisuje też pozycje trzech punktów gruntu na ekranie.

Wersja `f3a04a6` dodaje przejazd nad wioską od 32 do 420 m. Czternaście próbek pozwala sprawdzić, kiedy warstwy przestają być widoczne. W testach dystans kamery oznacza odległość od punktu skupienia.

## 2. Trawa, drzewa i cienie

### Trawa z bliska i z daleka

Okrągły obszar wokół kamery ogranicza liczbę kępek z 12 544 do 9856. Korzenie leżą na trójkątach terenu. Obie strony źdźbła reagują podobnie na światło. Na średnich ustawieniach warstwa ma 68 992 trójkąty wobec 263 424 na początku. Na niskich ma 49 280, na wysokich i ultra 206 976.

![Porównanie trawy i wilgotnej gleby w trzech kadrach](baselines/graphics/grass-2-1.webp)

Od 160 do 320 m źdźbła maleją. Przy 319 m poprzednia wersja wciąż zmieniała 1105 pikseli powyżej progu 12/255, a po poprawce kadr jest zgodny z próbą bez trawy. Przy 320 m cała warstwa przestaje być rysowana.

![Oddalanie kamery i maska różnic](baselines/graphics/zoom-2-2.webp)

Kod obejmuje `godot/waldpass/grass_field.gd`, `grass.gdshader` i `terrain.gdshader`. Główne zmiany zapisano w `be6ba8e`, `a89d686`, `ab360b0` i `9d485fc`.

### Lipy na skraju lasu

Kuźnia tworzy drobniejsze skupiska liści wzdłuż gałęzi. Wersja `afe4a37` wyrównuje jasność modelu 3D, kart i atlasu. Porównaliśmy cztery kierunki przy stałej skali drzewa.

| Wariant | Trójkąty na średnim dystansie | Największa różnica jasności między poziomami przy tym samym kącie |
|---|---:|---:|
| Lato | 7172 → 3807 | 16,8 → 6,4 |
| Jesień | 7012 → 3587 | 22,8 → 7,6 |

![Lipy w rzeczywistym kadrze lasu](baselines/graphics/forest-2-3.webp)

![Dwie pory roku i trzy poziomy szczegółowości](baselines/graphics/linden-2-3.webp)

Receptury są w `godot/waldpass/source/assets.py`, eksport w `source/bake.py`, a strojenie materiałów w `waldpass.gd`. Pełniejsze korony zajmują więcej pikseli. Z bliska nadal widać kanciaste skupiska liści.

### Zasięg cieni

Wersja `adec4ff` zmienia średni poziom cieni w Waldpass. Przy zbliżeniu do 65 m zasięg wynosi 160 m. Między 65 a 100 m rośnie płynnie do 220 m. Krótszy zasięg przy dalszej kamerze powodował widoczną utratę cieni.

| Odległość kamery | Zasięg | Zmiana liczby prymitywów w przebiegu cieni |
|---|---:|---:|
| 62 m | 160 m | −22,1% |
| 82,5 m | 190 m | −6,9% |
| 100 i 145 m | 220 m | 0% |

![Porównanie cieni na skraju lasu](baselines/graphics/shadows-2-4.webp)

## 3. Materiały doliny

### Łąki i mokry grunt

W `b4a4a4f` kolor działki moduluje istniejącą fakturę trawy. Wzór w skali 31 m i drobniejsze plamy 4,2 oraz 1,8 m różnicują pasy koszenia. Na mokrej glebie trawa mniej żółknie. Na drodze gruntowej bardziej szorstkie odbicia ograniczyły liczbę chłodnych, jasnych pikseli w kontrolnym wycinku z 2344 do 706. Ten pomiar obejmuje również inne chłodne fragmenty obrazu.

![Pole z dwóch odległości i leśna droga po deszczu](baselines/graphics/meadow-3-1.webp)

### Pobocza

W `26a1d6d` dodatkowy odczyt maski terenu wykrywa asfalt obok żwiru. Drobny wzór rozbija krawędź przy trawie i zanika z oddaleniem. Na zakręcie jasność fragmentu pobocza wzrosła z 64,6 do 75,5 w skali 0–255. Kadr kontrolny drogi gruntowej pozostał identyczny. Sumy SHA-256 potwierdziły brak zmian tras, wysokości i masek nawierzchni. Obie zmiany terenu znajdują się w `godot/waldpass/terrain.gdshader`.

![Zakręt z dwóch odległości i kontrolna droga gruntowa](baselines/graphics/shoulder-3-2.webp)

### Dwa domy we wsi

W `5ba860a` dwa domy używają wspólnego shadera. Przy ziemi tynk ciemnieje nierównomiernie. Wzór zacieków pochodzi z rozciągniętej mapy szorstkości tynku. Na dachu pozostaje oryginalny układ dachówek lub gontów z Kuźni. Zieleń mchu jest stonowana, a przebarwienie wzdłuż okapu zależy od wysokości połaci. Cokół i kamienny stopień dostały cieplejszy odcień.

| Dom | Pokrycie | Wiek / wilgotność w skali 0–1 | Powierzchnie / trójkąty scalonej siatki |
|---|---|---|---:|
| Haus an der Linde | dachówka | 0,39 / 0,37 | 38 / 2930 |
| Passmeisterhaus | gont dębowy | 0,55 / 0,40 | 36 / 2240 |

![Oba domy z bliska i wspólny widok dachów](baselines/graphics/houses-3-3.webp)

Test potwierdził zachowanie liczby powierzchni, trójkątów i referencji do tekstur koloru na obu siatkach. Shader wykonuje dodatkowe obliczenia. W cieniu balkonu pozostają ciemne fragmenty. Ten sam widok domu stanowi punkt odniesienia do oceny ekspozycji w etapie 3.4.

#### Jak zastosować wariant na kolejnym domu

1. W `godot/waldpass/source/character.json` wybierz profil w `facades`. Ustaw `weatheredFinish` na `true` i podaj parametry `age` oraz `moisture` w zakresie 0–1. Wzorem jest Haus an der Linde.
2. Wypiek zapisze parametry w `finishWear` w pliku `world.json`. Przy istniejącej mapie wystarczy polecenie poniżej. Zmiana samego przełącznika zachowuje modele GLB.
3. Po scaleniu siatek `facade_materials.gd` przypisuje `house_finish.gdshader` do tynku i materiałów z prefiksem `roof_`. Sprawdź zgodność materiałów w nowym modelu. Test wymaga obu rodzajów wykończenia.
4. Aby przywrócić poprzedni wygląd, usuń przełącznik z profilu i powtórz wypiek. Zachowaj parametry wieku i wilgotności, jeśli nadal korzysta z nich generator Kuźni.

```bash
.cache/venv/bin/python godot/waldpass/source/bake.py --skills ../Skills --facades-only
godot --headless --path . -s godot/tests/house_finish.gd
```

### Światło na elewacjach i w cieniu domu

Przy tej samej pozycji i energii słońca porównaliśmy dwie korekty światła otoczenia. W bazowym ujęciu buty postaci zlewały się z czarnym podłożem. Pierwsza próba rozjaśniła grunt tylko nieznacznie. W drugiej próbie większą część światła otoczenia daje stała barwa rozproszona. Wybraliśmy ten wariant, ponieważ lepiej widać grunt i zacieniony front domu, a jasny tynk zachował fakturę.

![Drużyna przy domu, nasłoneczniona ściana i skraj lasu przed i po zmianie](baselines/graphics/lighting-3-4.webp)

| Ustawienie w `waldpass.gd` | Baza | Próba A | Próba B w grze |
|---|---:|---:|---:|
| Udział nieba w świetle otoczenia | 0,78 | 0,78 | 0,36 |
| Energia światła otoczenia | 0,65 | 1,05 | 0,90 |
| Ekspozycja ACES | 1,05 | 0,98 | 1,00 |
| Kontrast | 1,06 | 1,02 | 0,955 |
| Nasycenie | 1,08 | 1,08 | 1,02 |

| Mediana jasności w wycinku, skala 0–255 | Baza | Próba A | Próba B w grze |
|---|---:|---:|---:|
| Grunt w cieniu przy drużynie | 0,0 | 4,3 | 18,9 |
| Drużyna wraz z tłem | 23,2 | 27,9 | 44,1 |
| Front pod balkonem | 30,7 | 35,0 | 51,2 |
| Tynk w słońcu | 194,7 | 189,4 | 194,9 |
| Drzewa na skraju lasu | 32,6 | 34,2 | 44,9 |

Pomiar z Kuźni obejmuje stałe prostokąty w obrazie. W wycinku słonecznego tynku przedział od 10. do 90. percentyla jasności zmienił się z 183,5–202,1 na 184,8–201,8. Odsetek pikseli poniżej 5/255 w całym kadrze drużyny spadł z 18,85% do poniżej 0,01%. Liczby opisują te ujęcia w trybie Compatibility. Dwa uruchomienia wersji B dały identyczne pliki PNG dla wszystkich trzech kamer.

Zmiana obejmuje krajobraz Waldpass i jego obiekty. Zachowaliśmy dotychczasowe światło do kontroli w trybie `--neutral`. Nie dodaliśmy źródeł światła, tekstur ani efektów. Przeniesienie grupy pod dom dotyczy wyłącznie kamery testowej `--lighting`. Wersja bazowa to `ca33aaa`, a wybrana `708bb0c`.

## 4. Materiały ciężarówki transportowej

Etapy 4.1–4.2 są przykładem pracy nad materiałami dla całej floty. Następna próba obejmie geometrię kabiny, osobne drzwi i widocznego przez szyby kierowcę. [Karta floty](FLOTA-ETAP-4.md) zawiera pomiary wszystkich 27 modeli przed przebudową.

Na poligonie porównaliśmy podstawowy model `us_m35` na otwartej łące, częściowo w cieniu Haus an der Linde i z kamery RTS. Zbliżenia z 8,6 m pokazują różnicę między lakierem a tkaniną. W widoku z 29 m szwy stają się mniej widoczne. Warianty serwisowy i dowódczy zachowały swoje materiały.

![Porównanie ciężarówki na łące, przy domu i z góry](baselines/graphics/truck-4-1.webp)

### Receptura Kuźni

W `assets/tools/forge_env.py` funkcja `_truck_finishes` rejestruje pięć osobnych materiałów. Każdy zachowuje powiązanie ze wzorem materiału źródłowego. Eksporter Kuźni zapisuje kolory w wierzchołkach GLB oraz parametry odbicia w materiałach. Wyższa szorstkość daje bardziej rozproszony odblask.

| Powierzchnia | Szorstkość przed → po | Efekt w grze |
|---|---:|---|
| Lakier | 0,82 → 0,67 | Łagodny połysk na masce i kabinie |
| Szyby | 0,05 → 0,16 | Chłodny gradient zamiast jednolitego turkusu |
| Opony | 0,80 → 0,88 | Matowe boki i odcięcie obręczy |
| Chlapacze | 0,85 → 0,91 | Ciemna guma zamiast niemal białych prostokątów |
| Plandeka | 0,94 → 0,98 | Przygaszona tkanina, szwy i ciemniejsza dolna krawędź |

W Godocie `TruckFinish.gd` przypisuje trzy materiały korzystające z jednego shadera `truck_finish.gdshader`. Poligon i scena meczu wywołują tę samą funkcję. Szwy oraz profil obręczy powstają przez cieniowanie istniejących powierzchni. Szyby pozostają nieprzezroczyste, a gradient imituje odbicie nieba. Rozstaw szwów i promień obręczy są dopasowane do tego modelu. Przy przenoszeniu na inny pojazd trzeba sprawdzić wymiary i lokalne osie siatek.

### Koszt i kontrola etapu 4.1

Obie wersje mają 32 powierzchnie po zliczeniu wszystkich instancji, 9384 trójkąty i 13 materiałów w GLB. Plik urósł o 24 bajty. Nie dodaliśmy tekstur. Porównanie danych wejściowych i wyjściowych wszystkich dziewięciu klipów potwierdziło ich zgodność bajt po bajcie. Dodatkowe obliczenia shadera wymagają pomiaru na sprzętowym GPU. Dotychczasowe osobne pliki LOD i ikony pozostają bez zmian.

Po zmianie parametrów można wypiec tylko podstawową ciężarówkę. Polecenia uruchom w katalogu WWIII z sąsiednim repozytorium Skills i przygotowanym środowiskiem Pythona. Skrypt tworzy model i plik towarzyszący w katalogu tymczasowym. Do projektu kopiujemy wyłącznie GLB z nowym wyglądem.

```bash
PYTHONPATH=assets/tools .cache/venv/bin/python - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile
from forge_env import build_vehicle
from mpx.vehicle_glb import export_vehicle_glb

with TemporaryDirectory() as work:
    target = Path(work) / "us_m35.glb"
    export_vehicle_glb(build_vehicle("us_m35"), target)
    copyfile(target, Path("assets/out/vehicles") / target.name)
PY
godot --headless --path . --import
godot --headless --path . -s godot/tests/truck_finish.gd
```

### Kurz i rozbryzgi na nadwoziu · 4.2

Dolna listwa ma tylko 16 unikalnych wierzchołków. Kolory zapisane w tych punktach wystarczyłyby do pokazania gradientu, ale drobne plamy zlewałyby się ze sobą. Dlatego `assets/tools/bake_truck_grime.py` łączy wzór `alpen_mud_splash` i szum z Kuźni z położeniem kół z pliku `us_m35.vehicle.json`. Ponowny wypiek dał identyczne piksele.

![Porównanie po dodaniu kurzu na łące, w cieniu domu i z kamery RTS](baselines/graphics/grime-4-2.webp)

Lakier, dolna listwa i chlapacze korzystają ze wspólnej maski 512 × 128 px z mipmapami. PNG zajmuje 42 KiB na dysku. Shader `truck_grime.gdshader` oblicza współrzędne maski w lokalnym układzie modelu. Pył rozprasza połysk i pokrywa lakier maksymalnie w 53%. Wzór jest stały i nie narasta podczas jazdy. Po zmianie rozstawu osi trzeba ponownie wypiec maskę.

Koszt to jeden dodatkowy odczyt tekstury na fragment trzech materiałów. Model GLB i animacje pozostały bez zmian. Test sprawdza między innymi wspólną maskę, mipmapy, liczbę powierzchni i trójkątów oraz brak zmian w dwóch pozostałych wariantach.

```bash
.cache/venv/bin/python assets/tools/bake_truck_grime.py
godot --headless --path . --import
godot --headless --path . -s godot/tests/truck_finish.gd
```

## 5. Jak odtworzyć porównania

Polecenia zakładają katalog główny WWIII, sąsiednie repozytorium Skills w wersji `07a90392`, Godota 4.6.3 w PATH, Python 3.11+ i Node.js 22+. Pierwszy wypiek przygotowuje środowisko Pythona i mapę. Kadry wymagają ekranu. Do odczytu obrazów, obliczania luminancji i filtrowania różnic używamy `Skills/modern-pixel/tools/check_shaders_godot.py`.

```bash
python3 bake_all.py --skills ../Skills --verify
out=$(mktemp -d)
render_waldpass() {
  godot --path . --rendering-method gl_compatibility --rendering-driver opengl3 \
    --audio-driver Dummy --fixed-fps 30 --disable-vsync --single-window --resolution 1280x720 \
    -s godot/tests/graphics_frames.gd -- --graphics srednie --frames "$@"
}
render_waldpass "$out/A" --houses
render_waldpass "$out/B" --houses
.cache/venv/bin/python godot/tests/compare_frames.py "$out/A" "$out/B" --repeat --sheet "$out/dom.webp"
```

To próba powtarzalności jednej wersji. Do porównania przed i po zapisz katalog A przed zmianą, B po zmianie i pomiń `--repeat`. Oba uruchomienia muszą mieć takie same kadry i rzut punktów gruntu. Przy zmianach receptur odśwież wypiek dla każdej wersji. Dla domów parą odniesienia jest `8b3205b` i `5ba860a`.

| Zakres | Wybór kadrów lub test |
|---|---|
| Wieś, las i drużyna | pomiń `--houses` |
| Ciężarówka | zastąp `--houses` przez `--truck`. Po imporcie zasobów porównaj `5fa21ca` z `3ce76be` dla 4.1 lub `e18a913` z `7400be1` dla 4.2 |
| Oświetlenie | zastąp `--houses` przez `--lighting` |
| Łąka lub pobocze | zastąp `--houses` przez `--meadow` albo `--shoulder` |
| Oddalanie | `--zoom` oraz `--zoom --without-grass`, analiza w `check_grass_zoom.py` |
| Cienie | `--shadow-test` i `compare_shadows.py` |
| Drzewa | osobny skrypt `tree_views.gd` i `compare_trees.py` |

### Kontrole bez okna

```bash
.cache/venv/bin/python godot/waldpass/source/contract_sync.py --check
godot --headless --path . -s godot/tests/grass_budget.gd
godot --headless --path . -s godot/tests/shadow_range.gd
godot --headless --path . -s godot/tests/house_finish.gd
godot --headless --path . res://godot/scenes/Match.tscn -- --graphics srednie --selftest
godot --headless --path . -s godot/tests/bridge_replay_test.gd
```

Po etapie 4.1 przeprowadziliśmy audyt 50 zasobów, kontrolę osadzenia 50 jednostek, test materiałów trzech wariantów ciężarówki, test meczu i kontrolę powtórki. W etapie 4.2 powtórzyliśmy kontrolę osadzenia, test materiałów, 21 kontroli meczu i test powtórki. Godot i Lab zwróciły zgodny wynik dla 213 klatek. Na sprzętowym GPU pozostaje porównać ustawienia niskie i średnie w Forward+, zapisać czas klatek i sprawdzić migotanie przy ciągłym oddalaniu kamery.
