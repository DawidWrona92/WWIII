# Powietrze i wiatr

Sam obraz, bez wpływu na symulację. Wszystko jest rzadkie, żeby nikt nie wziął tego za zasłonę dymną, która działa w grze.

| Plik | Zawartość |
|---|---|
| `sway.gdshaderinc` | wspólny wiatr roślin: `sway_gust` (podmuch wędrujący przez mapę) i `sway` (wychylenie wierzchołka) |
| `cloud_shade.gdshaderinc` | cienie chmur sunące po ziemi: `cloud_light(xz, TIME)` zwraca, ile światła zostaje w danym miejscu |
| `plant.gdshader` | uprawy i zarośla: barwa z wierzchołków i wiatr |
| `drift.gdshader` | kurz, dym i mgła na jednej karcie; ruch liczony z czasu, bez systemu cząstek |
| `air_life.gd` | rozstawianie: `dust(miejsce)`, `smoke(miejsce)`, `mist(miejsce)`, na końcu raz `build()` |

```glsl
#include "res://godot/air_life/sway.gdshaderinc"
VERTEX += sway(VERTEX, MODEL_MATRIX, TIME, 14.0, 0.34);   // na wysokości 14 m roślina wychyla się o 0,34 m
```

Cień chmur działa na wszystko, co czyta `cloud_light`: teren, trawę, uprawy, drzewa, głazy, domy i wodę. Nowy shader krajobrazu mnoży przez niego `ALBEDO`. Pojazdy i żołnierze go nie mają, więc w cieniu lekko się wyróżniają. Niebo (`landscape_look/sky.gdshader`) płynie w tę samą stronę, ale jego chmury nie odpowiadają cieniom jeden do jednego.

Kurz wstaje tylko tam, gdzie właśnie przechodzi podmuch. Kierunek `SWAY_WIND` jest ten sam co `wind` w `combat_fx.gd`, więc drzewa, kurz i dym walki idą w jedną stronę.

Na niskich ustawieniach zostaje sam dym, na średnich kurz sięga bliżej. `--no-air` wyłącza kurz, dym i mgłę. Cienie drzew z dalszych poziomów szczegółowości stoją nieruchomo.
