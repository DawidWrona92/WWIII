# Prompt 3, Iteracja I — Infrastruktura uliczna, przestrzeń publiczna i codzienne życie (Austria, wrzesień 1985)

Data: 2026-12-17 | Gałąź: `eisenbruck-3d` | Kontrakt: `simulation/design/maps/eisenbruck.json` (bez zmian balansu/sektorów)

## 1. Zakres i reuse biblioteki Waldpass (zero duplikacji)
Zamiast duplikować system dressingu, [`eb_assets.py`](../source/eb_assets.py) importuje bezpośrednio współdzielone generatory z `godot/waldpass/source/` (`civil_vehicles.py` i `dressing_assets.py` — bez żadnych zmian w plikach Waldpass) i rozszerza bibliotekę o miejskie warianty dla Eisenbrück.

### Odniesienia historyczne (Austria, wrzesień 1985)
- **Oznakowanie poziome:** wg austriackiego rozporządzenia `BGBl. Nr. 226/1963` i `StVO z 27.09.1985` podłużne linie przerywane na miejskich arteriach są **żółte** (rytm 3 m kreska / 3 m przerwa), natomiast przejścia dla pieszych (białe zebry), miejsca parkingowe i pasy na autostradzie A9 są **białe**.
- **Flota cywilna 1985 (współdzielona z Waldpass + rozszerzenie):** VW Golf I (1974–83), VW Golf II (od 1983), Mercedes-Benz W123, VW Transporter T3, regionalny żółty **ÖBB/Post Postbus** oraz miejsko-przemysłowy **Steyr 91** z plandeką (`veh_truck_steyr`), wszystkie z czarnymi austriackimi tablicami rejestracyjnymi z epoki.

## 2. Rejestr nowych assetów i zestawów (78 kitów GLB, 1169 elementów dressingu)

| Grupa | Nowe kity GLB | Liczba instancji / rozmieszczenie |
|---|---|---|
| **Pojazdy cywilne 1985** | `veh_golf1`, `veh_golf2`, `veh_golf2_forest`, `veh_w123`, `veh_w123_forest`, `veh_t3`, `veh_t3_beige`, `veh_postbus`, `veh_truck_steyr` | **344 pojazdy** — zaparkowane przy krawężnikach, na podjazdach willi i domów robotniczych, w zatokach przy Hauptbahnhof i Marktplatz, 2 żółte Postbusy na przystankach, 5 ciężarówek Steyr przy hucie/stacji/bazach |
| **Infrastruktura drogowa** | `prop_traffic_light`, `prop_bus_shelter`, `prop_hydrant`, `prop_sign_speed`, `prop_sign_street`, `prop_sign_crossing`, `prop_sign_direction`, `prop_utility_pole` | 4 skrzyżowania z sygnalizacją świetlną, 6 przystanków Postbus z wiatą, 14 żeliwnych hydrantów, 10 przejść dla pieszych (zebr), chodniki z krawężnikami, zatoki parkingowe, słupy energetyczne |
| **Przestrzeń publiczna i lokale usługowe** | `prop_shop_bakery`, `prop_shop_apotheke`, `prop_shop_gasthof`, `prop_shop_post`, `prop_canopy_tankstelle`, `prop_pump_island`, `prop_kiosk`, `prop_phone_box`, `prop_post_box`, `prop_bench`, `prop_litter_bin`, `prop_bike_stand`, `prop_bike`, `prop_play_swing`, `prop_picnic`, `prop_greenhouse`, `prop_produce`, `prop_delivery`, `prop_tools` | **151 rekwizytów**: 6 lokali usługowych (*Bäckerei Gruber*, *Stadt-Apotheke*, *Gasthof zur Eisenbrücke*, *Postamt Eisenbrück*, *Tankstelle & Kfz-Werkstatt*, *Tabak-Trafik*), wyposażenie Marktplatz, Stadtpark, 2 szkół, podwórek Plattenbau i 16 szklarni w ogrodach Villenviertel |

## 3. Weryfikacja i poprawki po własnej inspekcji renderów
- **Złapany i naprawiony błąd podczas inspekcji:** przy pierwszym renderze markiza *Bäckerei Gruber* wisiała na otwartym placu bez budynku, a żółty Postbus stał zbyt blisko zatoki parkingowej przy Hauptbahnhof.
  - Dodano pełną, stojącą na gruncie witrynę sklepową (cokół, szyba, drzwi, markiza) w `eb_assets.py`.
  - Przypięto witryny *Bäckerei*, *Apotheke* i *Gasthof* automatycznie (`snap_shop_to_facade`) do rzeczywistych elewacji kamienic Starego Miasta.
  - Odsunięto Postbus i ławkę na Marktplatz od zatok parkingowych.
- **Audyt urbanistyki (`audit_city.py`):** `totalIssues = 0` (wszystkie 5 kategorii = 0).
- **Testy symulacji:** `aw18.test.js` (4/4 PASS), `aw20_23.test.js` (8/8 PASS).
- **Regresja Waldpass:** brak zmian w plikach `godot/waldpass/` (import wyłącznie do odczytu).

## 4. Rendery i plansze porównawcze (`reviews/`)
- `p3-iter1-porownanie-ulica.webp` — PRZED/PO: ulica i Marktplatz (pudełkowe auta → flota 1985 + meble uliczne)
- `p3-iter1-porownanie-starowka.webp` — PRZED/PO: Altstadt & Alte Brücke (żółte linie StVO 1985, zebry, sygnalizacja, przystanki)
- `p3-iter1-09-street-marktplatz.webp` — Zbliżenie z poziomu ulicy na Marktplatz (kiosk, budka ÖPT, skrzynka Post, ławki, auta)
- `p3-iter1-10-street-bahnhof-bus.webp` — Zbliżenie na Hauptbahnhof (żółty Postbus, Postamt, sygnalizacja, zebra, flota 1985)
- Pełny komplet 10 widoków: `p3-iter1-01..10*.webp`.

## 5. Uczciwa lista słabych stron (do kolejnych iteracji Promptu 3)
- **Iteracja II (Przemysł, kolej, nabrzeże, obrzeża):** huta Eisenwerk i railyard nie mają jeszcze portierni, tablic hal, palet/beczek/profili stalowych, semaforów i słupów trakcyjnych ÖBB, a nabrzeża i obrzeża — murków/balustrad nabrzeżnych, schodów nad rzekę, ogródków działkowych z szopami i leśnych ambon/składów drewna.
- **Iteracja III (Przerwane życie i mikrohistorie):** brak jeszcze widocznych śladów nagłego przerwania codzienności (niedokończone dostawy, porzucone walizki i rowery, 3–4 indywidualne wraki/kolizje z `civil_vehicles` w wariantach `ditch`/`burnt`/`evacuation`, połamane znaki i płoty).
- **Iteracja IV (Świat poza granicami mapy — Warstwa A/B/C):** krawędzie grywalnego obszaru `2200 × 1500 m` wciąż kończą się na prostokącie terenu przed odległym pierścieniem `AlpineHorizon` — potrzebna jest Warstwa B (kontynuacja rzeki, dróg, torów, pól i domków za granicą) i Warstwa C (wielowarstwowe zalesione zbocza doliny).
