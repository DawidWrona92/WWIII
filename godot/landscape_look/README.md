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
| `crown.gdshader`, `crown_card.gdshader` | liście na koronie z bliska i na karcie `foliage_cards` |
| `leaf_noise.gdshaderinc` | szum liści wspólny dla obu koron |
| `sky.gdshader` | niebo z chmurami |
| `landscape_look.gd` | światło, mgła, tony roślin, bryły cienia drzew i krzewów |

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
