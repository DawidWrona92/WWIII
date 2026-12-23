# Efekty pola walki

Moduł niezależny od gry i mapy. Potrzebuje Godota 4.6 z rendererem Forward+ lub Mobile oraz funkcji `(x, z) -> wysokość gruntu`.

```gdscript
var fx := preload("res://godot/combat_fx/combat_fx.gd").new()
add_child(fx)
fx.setup(terrain.height_at, sun)
fx.explosion(point, 1.7)                       # siła to z grubsza promień kuli ognia w metrach
fx.tracer(muzzle, target, Color.RED, 8, 0.07)
```

| Plik | Zawartość |
|---|---|
| `combat_fx.gd` | błysk, smugacz, rakieta, iskry, uderzenia kul, wybuch, pierścień kurzu, ślad na ziemi |
| `particle.gdshader` | wspólny ruch: dym, kurz, odłamki, smugi, zasłona |
| `puff.gdshader` | kłąb oświetlony słońcem, żar stygnący w dym, miękkie przecięcie z terenem |
| `glow.gdshader` | błyski i smugacze o najmniejszej szerokości na ekranie |

Wszystkie efekty rysują trzy systemy cząstek (4096 kłębów, 2048 błysków, 1024 grudy), więc liczba walczących nie dodaje węzłów. Pula ma 48 śladów i 6 świateł. `density` skaluje liczbę kłębów, `speed` tempo; `speed = 0` wstrzymuje obraz razem z grą. `wind` to słaby wiatr (domyślnie 1,7 m/s, z wahaniem kierunku), wspólny dla dymu i kurzu; nie zmienia zasad gry. Nie wywołuj efektów w tej samej klatce co `setup`, bo silnik dopiero przygotowuje bufor.

WWIII łączy moduł z symulacją w `godot/scripts/match/BattleFx.gd`. Broń rozpoznaje po typie jednostki i czasie przeładowania, więc zapis meczu i jego hash zostają bez zmian.

```bash
godot --path . --rendering-driver vulkan --fixed-fps 15 --resolution 1280x720 -s godot/tests/combat_fx_views.gd -- --graphics wysokie --frames KATALOG
```
