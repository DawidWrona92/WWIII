# Wygląd krajobrazu

Moduł niezależny od mapy i gry. Potrzebuje Godota 4.6 (Forward+); siatki, układ i dane gry zostają bez zmian. Pliki szukają się pod `res://godot/landscape_look/`, więc po skopiowaniu gdzie indziej trzeba poprawić ścieżki `#include` i `preload`.

| Plik | Zawartość |
|---|---|
| `rock_look.gdshaderinc` | ściany skalne: ławice, półki, spękane bloki, zacieki |
| `meadow.png`, `make_meadow.py` | atlas ośmiu roślin łąki i skrypt, który go rysuje |
| `fields.png`, `make_fields.py`, `field_rows.gd`, `field_rows.gdshader` | uprawy w rzędach z płatów zamiast pełnych modeli: zboże, siano, kukurydza, ziemniaki, ściernisko |
| `crag.gd` | skałka z bloków ściętych płaszczyznami, w obrysie dawnego modelu `outcrop` |
| `boulder.gdshader` | głazy i rumosz w tej samej skale co ściany, z nierówną powierzchnią i mchem |
| `ground_look.gdshaderinc` | barwy gruntu, szum `look_noise` i `look_hash` |
| `twigs.png`, `make_twigs.py` | atlas ośmiu gałązek i krzewów oraz skrypt, który go rysuje |
| `crowns.gd`, `twigs.gdshader` | drzewa, krzewy, gęste zarośla i młodniki z gałązek na płatach |
| `sky.gdshader` | niebo z chmurami |
| `landscape_look.gd` | światło, mgła, tony roślin, bryły cienia drzew i krzewów |

## Drzewa i zarośla

```gdscript
const CROWNS := preload("res://godot/landscape_look/crowns.gd")

var near := CROWNS.tree(parts, broadleaf, false)     # z bliska
var mid := CROWNS.tree(parts, broadleaf, true)       # mniej większych płatów, z drewna pień i konary
var hedge := CROWNS.thicket(7.4, 1)                  # kępa zarośli o średnicy 7,4 m
var stand := CROWNS.young_stand(true, 8.4, 1)        # młodnik świerkowy 8,4 x 8,4 m, sadzony w rzędach
```

`parts` to model drzewa z Kuźni jako lista `{mesh, transform}` z barwami w wierzchołkach. Pień, konary, obrys i barwy zostają, a bryły liści zastępują płaty. Liście świerka układają się wzdłuż jego gałęzi, a lipy tam, gdzie były bryły. Funkcje oddają listę w tym samym kształcie.

Barwy atlasu są wyrównane do jednej jasności, więc inny gatunek albo pora roku to zwykle tylko inne barwy modelu.

## Skała

Zwykłe UV terenu rozciągają teksturę na stromych ścianach w pionowe smugi. `look_rock` rzutuje ją z boków ściany i dokłada budowę skały, bez nowych trójkątów i tekstur. Potrzebne są barwa i normalna dowolnej skały.

```glsl
#include "res://godot/landscape_look/ground_look.gdshaderinc"
#include "res://godot/landscape_look/rock_look.gdshaderinc"

vec3 bumped;
float shelf;
vec3 colour = look_rock(rock, rock_normal, world_position, world_normal, pixel_span, bumped, shelf);
```

| Argument | Znaczenie |
|---|---|
| `world_position`, `world_normal` | punkt i normalna w świecie, w metrach |
| `pixel_span` | ile metrów obejmuje piksel; z daleka drobne pęknięcia gasną i nie migoczą |
| `bumped` | normalna ze szczegółem, w świecie; do `NORMAL` przez `VIEW_MATRIX` |
| `shelf` | 0–1, półka, na której może rosnąć trawa |

Wzór użycia z darnią na półkach: `godot/waldpass/terrain.gdshader`. Podgląd: `godot/tests/tactical_views.gd`, kadry `cliff` i `cliffs`. Rozmiary bloków i ławic są w metrach i pasują do ścian wysokości 30–200 m.
