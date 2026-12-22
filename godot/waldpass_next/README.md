# Waldpass (nowy układ)

Druga wersja mapy, obok starej do czasu odbioru: 2000 × 1300 m, id `waldpass-next`. Teren, woda, miejsca, drogi, budynki, las i miedze powstają z przepisu krajobrazu Kuźni Assetów (`source/landscape.json`), nie z ręcznych punktów.

| Plik | Co opisuje |
|---|---|
| `source/landscape.json` | krajobraz: rzeźba, potoki, bazy, wieś, polany, drogi, las |
| `source/map.json` | sektory, skrzynki i trasy kontraktu na miejscach krajobrazu |
| `source/dressing.json` | rekwizyty przy budynkach, drogach i w polu |
| `source/bake.py`, `dress.py` | wypiek do `baked/` i kontrakt w `simulation/design/maps/` |

```bash
OPENBLAS_NUM_THREADS=1 python3 godot/waldpass_next/source/bake.py --skills ../Skills --jobs 4 --write
python3 godot/waldpass_next/tests/audit_bake.py
godot --path . res://godot/waldpass_next/waldpass_next.tscn
npm --prefix simulation run sim:lab -- --cmd neutrality --map waldpass-next --mode extraction
```

`--data-only` odświeża same dane bez modeli, `--write` zapisuje kontrakt i siatkę widoczności. Krajobraz jest w pamięci podręcznej `baked/landscape.pkl` do zmiany przepisu albo generatora. W grze mapę wybiera się w menu, a z wiersza poleceń przez `--map waldpass-next`.

Równowaga: w Wydobyciu każda strona ma dwie skrzynki bliżej siebie, a piąta leży we wsi, w połowie drogi. Zmieniając miejsca w `landscape.json`, sprawdź oba ustawienia stron, bo trzecia skrzynka rozstrzyga mecz.
