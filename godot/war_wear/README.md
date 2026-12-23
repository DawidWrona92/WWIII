# Ślady ludzi i ostrzału

Miejscowość opuszczona w pośpiechu, po nawale artyleryjskiej, ale przed bitwą. Pociski padają salwami w wydłużonych pasach. Najwyżej pięć domów dostało wprost, pozostałe tracą szyby i dachówki zależnie od odległości od leja, a odłamki siedzą na ścianach zwróconych do wybuchu. Moduł rysuje tylko obraz: nic nie zasłania, nie blokuje i nie zmienia danych mapy ani symulacji. Układ śladów jest taki sam przy każdym uruchomieniu.

| Plik | Zawartość |
|---|---|
| `wear_look.gdshaderinc` | `wear_road` (łaty, spękania, dziury, ziemia od pobocza), `wear_wall` (odpadnięty tynk nad cegłą, ślady odłamków, sadza), `wear_roof` (zerwane i wymienione dachówki, wybite dziury), `wear_window` (wybite, zabite deskami, wypalone) |
| `war_wear.gd` | leje, ślady gąsienic, ścieżki i goła ziemia przy ścianach, gruz pod trafieniami, walizki, ubrania i papiery przy drzwiach |
| `crater.gd` | tekstury leja liczone przy starcie |

Shader sam nie potrzebuje tekstur; wymiary cegły, dachówki i dziur są w metrach.

```gdscript
var war := preload("res://godot/war_wear/war_wear.gd").new()
add_child(war)
war.setup(Vector4(x, z, pelne_zniszczenia_m, spokoj_m), obrysy_domow, terrain.height_at, wolne_miejsce, osie_drog)
war.ground_map()
war.apply(material_gruntu)      # war_map, war_rect, war_zone; to samo dla trawy
# przy każdym domu: war.building(...), war.strikes(...), war.litter(...)
war.scatter()                   # raz, po domach
```

Leje kładą się na siatki z warstwą `GROUND_LAYER`, więc nie brudzą żołnierzy i pojazdów. Drobne rzeczy to jedna bryła w `MultiMesh` na kwadrat 48 m, widoczna do 300 m, bez cieni.

W Waldpass środek i zasięg zniszczeń wynika z zabudowy: środek największego skupiska domów, promienie w `WAR_M` w `godot/waldpass/waldpass.gd`. Uruchomienie z `--no-war` pokazuje wieś nietkniętą. Kadry do porównań: `barrage`, `struck`, `street` i `yard` w `godot/tests/tactical_views.gd`.
