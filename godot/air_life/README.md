# Powietrze i wiatr

Sam obraz, bez wpływu na symulację. Wszystko jest rzadkie, żeby nikt nie wziął tego za zasłonę dymną, która działa w grze.

| Plik | Zawartość |
|---|---|
| `sway.gdshaderinc` | wspólny wiatr roślin: `sway_gust` (podmuch wędrujący przez mapę) i `sway` (wychylenie wierzchołka) |
| `plant.gdshader` | uprawy i zarośla: barwa z wierzchołków i wiatr |
| `drift.gdshader` | kurz, dym i mgła na jednej karcie; ruch liczony z czasu, bez systemu cząstek |
| `air_life.gd` | rozstawianie: `dust(miejsce)`, `smoke(miejsce)`, `mist(miejsce)`, na końcu raz `build()` |

```glsl
#include "res://godot/air_life/sway.gdshaderinc"
VERTEX += sway(VERTEX, MODEL_MATRIX, TIME, 14.0, 0.34);   // na wysokości 14 m roślina wychyla się o 0,34 m
```

Kurz wstaje tylko tam, gdzie właśnie przechodzi podmuch. Kierunek `SWAY_WIND` jest ten sam co `wind` w `combat_fx.gd`, więc drzewa, kurz i dym walki idą w jedną stronę.

Na niskich ustawieniach zostaje sam dym, na średnich kurz sięga bliżej. `--no-air` wyłącza kurz, dym i mgłę. Cienie drzew z dalszych poziomów szczegółowości stoją nieruchomo.
