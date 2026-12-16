# Eisenbrück 3D — plan i stan

Mapa 3D dla `simulation/design/maps/eisenbruck.json` (**2200 × 1500 m**, realistyczny wycinek austriacko-niemieckiego miasta przemysłowego w dolinie rzecznej, wrzesień 1985).

| Krok | Zakres | Stan |
|---|---|---|
| 1. Blockout (v2 — prawdziwe miasto) | Topografia doliny (wyrównane centrum, wzgórza od rzeki), otwarta rzeka Eisen, autostrada A9 ze zjazdem, kolej przez centrum z Hauptbahnhof + stacja rozrządowa z wagonami i fabryką, zabytkowa starówka (`eb-old-town`), blokowiska ze szkołami, dzielnica willowa (`eb-west-villas`), park miejski (`eb-city-park`), 2 mosty drogowe | 🔶 do oceny |
| 2. Produkcja 3D | Modele GLB z Kuźni Assetów (kamienice starówki, bloki z lat 60.–80., wille, szkoły, dworzec, wagony, hale i piece fabryki, 2 mosty + wiadukt autostrady + most kolejowy, drzewa i roślinność), materiały PBR/CC0, osłony | ⬜ |
| 3. Integracja | Scena Godota (`eisenbruck.tscn`), podgląd RTS + spacer pieszy, spięcie z symulacją i AI, kolizje, neutralność w Simulation Lab, raport wydajności | ⬜ |

## Krok 1 (v2) — Realistyczny Blockout Miasta

Obrazy przeglądowe (WebP):
- `reviews/krok1-v2-city-overview.webp` — całe miasto 2200 × 1500 m z góry (bez nakładek gry)
- `reviews/krok1-v2-sectors.webp` — taktyczne POI naturalnie osadzone w tkance miejskiej
- `reviews/krok1-v2-zoom-downtown.webp` — zbliżenie na Starówkę (`Marktplatz`, kościół, ratusz), `Hauptbahnhof`, rzekę, mosty i blokowiska ze szkołą
- `reviews/krok1-v2-zoom-railyard.webp` — zbliżenie na wielką stację rozrządową (114 wagonów) i fabrykę `Eisenwerk`
- `reviews/krok1-v2-topography.webp` — czysta topografia doliny (wyrównane centrum, wzgórza im dalej od rzeki, zero sztucznych kraterów)

### Zweryfikowane wyniki
- **Skala i topografia:** 2200 × 1500 m, wysokości 295,3–356,0 m n.p.m., rzeka Eisen płynie otwartym korytem przez całe miasto.
- **Tkanka miejska:** 66 ulic (obwodnice, aleje, bulwary, `Ringstraße`, ulice dzielnicowe, alejki parkowe), autostrada A9 ze zjazdem `Ausfahrt Eisenbrück` i wiaduktem nad rzeką, 15 torów kolejowych (linia główna + `Hauptbahnhof` z 2 peronami + 9 torów rozrządowych + 2 bocznice fabryczne).
- **Zabudowa i obiekty:** 662 struktury (`old_town: 157`, `blocks: 36`, `workers: 229`, `villas: 101`, `wagon: 114`, `industrial: 10`, `rail: 7`, `school: 3`, `airfield: 3`, `civic: 2`), 659 drzew, 2 boiska szkolne, staw parkowy, cmentarz.
- **Testy symulacji (po aktualizacji `eisenbruck.json` i `aw18.test.js`):** `aw18` (4/4), `aw20_23` (8/8), `aw26` (3/3), `aw27` (5/5) — wszystkie PASS.

### Słabe strony do poprawy (w Kroku 2 lub teraz)
- Nadal blockout 2D/wysokościowy (modele GLB i scena Godota w Krokach 2–3).
- Płaskie podłoża prostokątnych dzielnic (`rect` w widoku 2D) mają jeszcze lekko geometryczne krawędzie na przejściu do łąk na wzgórzach — w Kroku 2 zastąpią je maski terenu, ogrody, płoty i lasy na szczytach wzgórz.
- W blokowiskach (Plattenbau) można w Kroku 2 dodać jeszcze więcej budynków L-kształtnych, parkingów i osiedlowych sklepów/placów zabaw oraz użyć Kuźni Map dla działek/płotów w dzielnicy willowej i pracowniczej.

### Odtworzenie
```bash
python3 godot/eisenbruck/source/bake.py
```
