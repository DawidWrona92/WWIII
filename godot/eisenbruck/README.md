# Eisenbrück 1985 — mapa 3D (Kuźnia Assetów + Godot 4.4)

Kompaktowy wycinek austriacko-niemieckiego miasta przemysłowego w dolinie rzeki Eisen (**2200 × 1500 m**, wrzesień 1985) dla **ALPENFRONT: 1985** (`simulation/design/maps/eisenbruck.json`).

## Co jest na mapie
- **Topografia:** wyrównane dno doliny rzecznej w centrum (~302–305 m n.p.m.) i łagodne wzgórza narastające od rzeki (do 356 m); otwarte koryto rzeki Eisen bez sztucznych padów.
- **Zabytkowa Starówka (`eb-old-town`, centrum VP):** po **obu brzegach rzeki**, spięta 3. centralnym mostem (`Alte Brücke`), z `Marktplatz`, kościołem `Pfarrkirche St. Barbara` (46 m), ratuszem i dwoma półpierścieniami `Ringstraße` (równy dojazd 1010 m z obu baz).
- **Kolej przez miasto i wielka stacja (`eb-railyard`):** dwutorowa linia ÖBB z Dworcem Głównym (`Hauptbahnhof`, 2 zadaszone perony) w centrum, kratownicowym mostem kolejowym, 9-torową stacją rozrządową (**114 wagonów towarowych** jako osłony dla piechoty) oraz fabryką **Eisenwerk** (hale, wielkie piece, gasometer, kominy 64 m i 56 m).
- **Dzielnice:** zachodnia dzielnica willowa (`eb-west-villas` — szerokie aleje i otwarte przestrzenie), wschodni park miejski (`eb-city-park` — staw, polany, kępy drzew), blokowiska z lat 60.–80. z 2 szkołami i boiskami, osiedle pracownicze, cmentarz, autostrada A9 z węzłem zjazdowym przy lotnisku (`eb-west-helipad`).
- **Realistyczne bazy:** `US:HOME` w starym zakładzie/tartaku `Altes Werk West` z bocznicą, `VDV:HOME` na umocnionym targowisku `Ostmarkt` z halami i straganami.
- **11 wysokich dominant dla drużyn zwiadu (`reconVantages`):** wieża kościoła (46 m), `Hochhaus Oststadt` (44 m), `Hochhaus Nordstadt` (38 m), `Alter Wasserturm West` (38 m), `Getreidesilo Bahnhof` (40 m), `Aussichtsturm Stadtpark` (30 m), `Flugplatz Turm` (24 m), `Ostmarkt Uhrturm` (34 m), `Altes Werk Kamin` (42 m), `Schornstein 1 & 2` (64 m, 56 m).

## Wypiek i uruchomienie

Wymagane: Python 3.11+ (`numpy`, `Pillow`), sąsiednie repozytorium `Skills` (Kuźnia Assetów), Godot 4.4+.

```bash
# 1. Wypiek terenu, tekstur podłoża, 41 modeli GLB z Kuźni Assetów i manifestu world.json (~11 s):
python3 godot/eisenbruck/source/bake.py

# 2. Podgląd interaktywny w Godocie (WASD + Q/E):
godot --path godot/eisenbruck

# 3. Audyt i automatyczny capture 8 ujęć 3D (OpenGL3 / llvmpipe):
xvfb-run -a -s "-screen 0 1440x900x24" godot --path godot/eisenbruck \
  --rendering-method gl_compatibility --rendering-driver opengl3 \
  -- --audit /tmp/eb-audit.json --capture /tmp/eb-renders

# 4. Test kontraktu symulacji:
node simulation/tests/aw18.test.js
```

## Raport licencji i źródeł
Wszystkie modele 3D (`baked/models/*.glb`) są generowane proceduralnie z kodu własnego i Kuźni Assetów (`DawidWrona92/Skills`, `mpx.gen.architecture`, `mpx.mesh`, `mpx.materials`, `mpx.scene_glb`) bez zewnętrznych zasobów objętych restrykcjami licencyjnymi. Katalog `baked/` jest wykluczony z gita (`.gitignore`).
