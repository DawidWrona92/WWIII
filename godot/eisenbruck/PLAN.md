# Eisenbrück 3D — plan i stan

Mapa 3D dla `simulation/design/maps/eisenbruck.json` (3400 × 2200 m), ten sam kierunek co Waldpass (pipeline: wypiek → GLB → Godot). Wspólny kod tras i niwelacji: `../waldpass/source/terrain.py`; rzeźba, rzeka i mosty: `source/eb_terrain.py`.

| Etap | Zakres | Stan |
|---|---|---|
| 1–2 | Teren doliny, rzeka Eisen, drogi z kontraktu, rozpiętości mostów, mapy z góry | 🔶 do oceny |
| 3 | Zabudowa: huta, tor, miasteczko, lądowiska | ⬜ |
| 4 | Lasy, nabrzeża, otoczenie | ⬜ |
| 5 | Osłony dla piechoty i storytelling RTS | ⬜ |
| 6 | Scena Godota, spięcie z symulacją i AI, neutralność | ⬜ |

## Etap 1–2

Obrazy: `reviews/etap2-sectors.webp`, `etap2-navigation-grade.webp`, `etap2-topography.webp`.

- Rzeka płynie z północy na południe i wybrzusza się na wschód wokół huty; mosty na czterech trasach przekraczających koryto (kontrakt nie zmieniony).
- Koryto jest wycinane po niwelacji dróg; pomost to osobna geometria (etap 3), nie nasyp.
- Wypiek: `python godot/eisenbruck/source/bake.py` (ok. 5 s), wynik w `baked/` (poza gitem).

Znane słabe strony: teren dość łagodny, drogi proste, mosty bez modeli, brak zabudowy.
