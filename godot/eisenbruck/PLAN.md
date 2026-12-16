# Eisenbrück 3D — plan i stan

Mapa 3D dla `simulation/design/maps/eisenbruck.json` (3400 × 2200 m, dolina przemysłowa w Austrii, wrzesień 1985).
Wykorzystuje nową **Kuźnię Map** (`Skills/modern-pixel/mpx`: `seed_plan`, `build_world`, `audit_map`) do generowania i audytu dzielnic (działki, płoty, bramy, dojścia do drzwi) oraz wspólne narzędzia niwelacji tras z Waldpass (`../waldpass/source/terrain.py`).

| Krok | Zakres | Stan |
|---|---|---|
| 1. Blockout | Dolina rzeczna, rzeka Eisen ze sklepionym kanałem pod hutą, 2 mosty drogowe, 9 dzielnic z Kuźni Map (0 błędów audytu), huta, kolej ÖBB (10 torów), lotnisko sportowe, mozaika pól | 🔶 do oceny |
| 2. Produkcja | Docelowe modele 3D (GLB z Kuźni Assetów: fasady austriackie, hala/piece/kominy huty, mosty z przyczółkami, tory/wagony, lasy/roślinność), materiały PBR/CC0, osłony | ⬜ |
| 3. Integracja | Scena Godota (`eisenbruck.tscn`), podgląd RTS + spacer pieszy, spięcie z symulacją i AI (`contract_sync`), kolizje, neutralność w Simulation Lab, raport wydajności | ⬜ |

## Krok 1 — Blockout (raport odbiorczy)

Obrazy przeglądowe (WebP):
- `reviews/krok1-urban-blockout.webp` — całość 3400 × 2200 m w stylu WARNO z góry
- `reviews/krok1-zoom-city.webp` — zbliżenie 1:1 na West-Town, Altstadt (Marktplatz), Arbeiterviertel, hutę, oba mosty i węzeł kolejowy
- `reviews/krok1-sectors.webp` — nakładka sektorów i stref kontraktu AW-18
- `reviews/krok1-topography.webp` — rzeźba doliny i rzeka (bez sztucznych padów i pierścieni)
- `reviews/krok1-roads-rail.webp` — hierarchia sieci drogowej, kolejowej i 2 mostów
- `reviews/krok1-navigation-grade.webp` — przechodniość, stoki, woda, przeszkody

### Wyniki wypieku i weryfikacji
- **Kuźnia Map (`mpx.map_audit.audit_map`):** 9/9 dzielnic przeszło audyt z **0 błędów** (`west_town_w`, `west_town_e`, `west_town_n`, `altstadt`, `altstadt_core`, `arbeiter`, `muehlendorf`, `ostsiedlung`, `brueckenwirt` — łącznie 321 działek, 186 płotów/żywopłotów, pełne dojścia do drzwi). Plany zapisywane w `baked/plans/*.plan.json`.
- **Skala i teren:** 3400 × 2200 m, wysokości 294,3–351,5 m n.p.m., maksymalne nachylenie osi drogi **0,118** (bez sztucznych kraterów/padów).
- **Rzeka i mosty (decyzja: wariant B + kanał pod hutą):** rzeka Eisen płynie otwartym korytem przez oba mosty drogowe (`eb-north-bridge`, `eb-south-bridge`), a pod terenem huty wchodzi w sklepiony kanał (`culvertZ: [960, 1240]`). Audyt: dokładnie 2 mosty drogowe, 0 budynków w wodzie, 0 nieoczekiwanych przepraw.
- **Zabudowa i kolej:** 308 budynków (18 obiekty huty, 5 kolej, 4 lotnisko, 93 jednorodzinne, 61 Altstadt, 23 Arbeiter, 31 wsie, 23 przemysł/usługi, 49 ogródki działkowe, 1 kościół/ratusz), 10 połączonych torów kolejowych (linia główna + 7 torów rozrządowych + 2 bocznice do huty).
- **Test kontraktu:** `node simulation/tests/aw18.test.js` → **4/4 PASS** (dwie trasy wschodnie zmienione z `bridge` na `road`).

### Jawne słabe strony do dopracowania w Kroku 2 (albo przed nim, jeśli Dawid wskaże)
- Wciąż jest to blockout 2D/wysokościowy (`baked/heights.f32`, `world.json`, `plans/*.plan.json`) — nie wyeksportowano jeszcze modeli GLB ani sceny Godota (to zakres Kroków 2 i 3).
- Złącza lokalnych ulic wygenerowanych przez Kuźnię Map z głównymi arteriami kontraktu AW-18 są w paru miejscach lekko przesunięte (np. krawędź `west_town_w` vs szosa południowa) — w Kroku 2 dociągniemy skrzyżowania T.
- Budynki w dzielnicach Kuźni Map mają obecnie jednolitą wysokość per dzielnica; zróżnicowanie brył, dachów i austriackich fasad trafi do Kroku 2.
- Plac huty ma regularny prostokątny obrys ogrodzenia; w Kroku 2 można go wyprofilować wzdłuż brzegu rzeki i torów.

### Odtworzenie wypieku
```bash
python3 godot/eisenbruck/source/bake.py              # używa cache planów w baked/plans/ (~6 s)
python3 godot/eisenbruck/source/bake.py --rebuild-plans  # pełne przeliczenie Kuźni Map (~1,5 min)
```
