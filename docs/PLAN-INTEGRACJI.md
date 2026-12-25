# Plan integracji: symulacja + mapa 3D + prawdziwe modele

Cel: testy i ocena rozgrywki na prawdziwych modelach jednostek, na wypieczonej mapie Waldpass, z rozstrzyganiem przez ten sam rdzeń symulacji, który dziś testuje `npm test` i Simulation Lab.

## Stan wyjściowy

### Symulacja (`simulation/`, autorytatywna)

- **Takt i skala:** 5 s na krok. Jednostką jest drużyna, pojazd lub śmigłowiec. Piechota ma indywidualnych żołnierzy w `PersonnelDomain`; pojazdy mają punkty kadłuba (`hullHp`).
- **Ruch:** po grafie miejsc i tras. Prędkość zależy od nawierzchni (`road` 100%, `dirt` 75%, `offroad` 55%, `mountain_trail` 50%). Śmigłowiec leci prosto na lądowisko. Rozkaz `move` przyjmuje `viaSite`; AI używa go do flankowania (etap 6).
- **Osłona i ukrycie:** jedna wartość na miejsce, mierzona z wypieku (`contract_sync.py`).
  - Szansa trafienia: `moc × (100 − 0,6·osłona)% × premia wysokości i doświadczenia`, w granicach 8–85%.
  - Między miejscami osłona wynosi stałe 20. Strzelać może tylko jednostka stojąca.
- **Wykrycie:** zasięg wzroku profilu skrócony przez ukrycie celu (do 55%), z premią wysokości i rozpoznania. Linię wzroku przecinają miejsca `blocksLos` i dym.
- **Obrażenia:**
  - Piechota: trafienie wybiera żołnierza; z szansą 35% ginie, w pozostałych przypadkach jest ranny.
  - Pojazd: traci kadłub; z szansą 25% ulega usterce `mobility`, `operation` albo `communication`; przy zerze kadłuba jest stracony, a los załogi i pasażerów rozstrzyga się osobno.
- **Styk z frontendem:** `observe(side)` (mgła wojny) i `submitOrders(side, orders)`. Serwer `simulation/tools/viewer-server.js` wystawia już piaskownicę po HTTP: `start`, `order`, `step`, `unit`, `export`.

### Mapa 3D (`godot/waldpass/`, osobny projekt Godot 4.6)

- Teren, drogi z osiami 3D (`world.routes[].points`), osłony taktyczne z klasami i kolizjami, rowy oraz zapytania o podłoże (`environment_query.gd`).

### Modele (`assets/`, projekt w katalogu głównym)

- 23 drużyny w 36 modelach żołnierzy, 27 pojazdów i śmigłowców z klipami (`gen_vehicle_animations.py`, `gen_heli_animations.py`).
- Od teraz piechota ma klipy z Kuźni Animacji (`bake_infantry_animations.py`).

### Luki

- ~~Mapa i modele żyją w dwóch projektach Godota.~~ Jeden projekt od I1.
- ~~Nic w Godocie nie uruchamia `MatchEngine`.~~ Od I2 mecze idą przez pomost Node.
- Pozycje jednostek w symulacji to punkty na prostej między miejscami. Wypieczone drogi mają kształt, ale symulacja go nie zna.
- Żołnierz w Godocie nie wie, w jakiej jest fazie (ruch, postój, ogień, trafienie).

## Tryby gry (decyzja z 9 grudnia 2026)

- **Gra pojedyncza:** gracz wybiera stronę (US albo VDV), tryb (Conquer albo Extraction) i ziarno. Drugą stronę prowadzi AI doktrynalne z `simulation/ai/`.
- **AI kontra AI:** gotowy zestaw, obie strony prowadzi AI, gracz obserwuje mecz. Ten sam przebieg co `lab/runner.js` dla tego samego ziarna.
- **Ręczne testy w Godocie:** menu główne, poligon ze wszystkimi jednostkami, podgląd mapy i zbrojownia. F10 wraca do menu.
- Pomost do symulacji: proces Node 22 uruchamiany przez Godota (I2).

## Etapy

| Etap | Zakres | Test na prawdziwych modelach |
|---|---|---|
| **I1. Jeden projekt** ✅ | Waldpass i assety w jednym projekcie Godota 4.6. Drużyny i pojazdy ładowane po `res://` na mapie. Menu główne z trybami gry i poligonem. | Scena Waldpass z każdą z 23 drużyn i 27 pojazdów postawionych na terenie; audyt osadzenia (szczelina pod stopami i kołami). |
| **I2. Pomost symulacji** ✅ | Godot uruchamia `MatchEngine` jako proces Node (JSON przez stdin/stdout, bez sieci) i co krok pobiera `observe`. Rozkazy z UI i AI idą tą samą drogą. Gra pojedyncza (rozkazy ruchu do miejsc) i AI kontra AI działają na znacznikach miejsc. | Mecz z ziarnem 1985 w Godocie headless: hash replayu równy wynikowi `lab/runner.js --cmd verify-replay`. |
| **I3. Obraz z symulacji** ✅ | Jednostki z `observe` jako prawdziwe drużyny i pojazdy. Ruch między krokami po osi wypieczonej drogi (`world.routes[].points`), nie po prostej. Wysokość z terenu. | Każda jednostka z obserwacji ma model; odchyłka od osi trasy poniżej szerokości jezdni; brak zawieszonych modeli. |
| **I4. Stany i animacje** ✅ | Faza symulacji przechodzi w klip: `moving` → `walk` albo `run`, `stationary` → `idle`, strzał (`fireEvents`) → `crouch_shoot` ze smugą, rana → `hit_react`, śmierć żołnierza → `death`. Pojazdy dostają ruch kół i wieży z ich klipów; usterka i zniszczenie są widoczne. | Zapis meczu: każde zdarzenie symulacji ma swój klip u właściwego żołnierza; liczba poległych w scenie równa liczbie w `PersonnelDomain`. |
| **I5. Osłona i ukrycie w terenie** ✅ | Drużyna na miejscu rozstawia żołnierzy za osłonami z wypieku (klasy `coverClasses`, rowy) i przyjmuje postawę: klęk albo leżenie zależnie od osłony. Wartości osłony i ukrycia miejsca pozostają zmierzone (`contract_sync.py`), więc obraz i rachunek mówią to samo. | Audyt: żołnierze na miejscu stoją w zasięgu 12 m od twardej osłony w proporcji zgodnej z osłoną miejsca w kontrakcie. |
| **I6. Pętla testowa** | Jedno polecenie uruchamia Lab, mecz w Godocie headless i arkusz zrzutów z kluczowych chwil (kontakt, strzał, strata). | Arkusz PRZED/PO dla każdego etapu balansu. |

## Zasady

- Symulacja JS pozostaje jedynym źródłem rozstrzygnięć (GDD §6.3). Godot niczego nie losuje i nie liczy trafień.
- Zgodność sprawdzają 29 zestawów `npm test` i hash replayu.
- Ruch po kształcie drogi jest wyłącznie wizualny. Gdyby czas przejazdu miał wynikać z kształtu, długości tras w kontrakcie już są mierzone z tych samych osi.

## Decyzja do potwierdzenia (I2)

**Rekomendacja:** proces Node uruchamiany przez Godota. Rdzeń zostaje jeden, testy zgodności działają od razu, a port do GDScript lub C# można zrobić później, z tym samym hashem replayu jako odbiorem.

**Koszt:** do uruchomienia gry potrzebny jest Node 22. Dla prac rozwojowych i testów nie jest to przeszkodą.

## I1: wynik

- `project.godot` w katalogu głównym obejmuje mapę (`res://godot/waldpass/`), modele (`res://assets/out/`) i powłokę gry. Renderer: GL Compatibility, ten sam, na którym mierzono mapę.
- Scena startowa: `godot/scenes/MainMenu.tscn`. Autoload `GameShell` przechowuje wybraną sesję (rodzaj, strona, tryb, ziarno) i obsługuje F10.
- `godot/scenes/Poligon.tscn`: 23 drużyny, 18 pojazdów naziemnych i 9 śmigłowców z `assets/asset-catalog.json` na łące na wschód od wsi.
  - Żołnierz stoi pionowo, na wysokości terenu pod własnymi stopami.
  - Pojazd i śmigłowiec opiera się na swoich najniższych wierzchołkach (koła, gąsienice, płozy, podwozie, zderzak ogonowy). Pochylenie i przechył dobiera się tak, by największa szczelina pod podporami była najmniejsza.
  - Próg: 0,10 m dla żołnierza; dla pojazdu skok zawieszenia z jego `vehicle.json`.
- Audyt mapy (`--audit`) przechodzi w nowym projekcie bez zmian w wynikach.
- Uwaga do modeli: kadłub UH-60 sięga ziemi na wysokości kół, a podwozie śmigłowców pochodzi z jednego szablonu w `vehicle.json`. Na nierównym terenie UH-60 opiera się na kadłubie, kołach i ogonie, więc koła potrafią wisieć ponad 0,2 m.

## I2: wynik

- `simulation/tools/godot_bridge.js`: jeden mecz na proces, jedna linia JSON na żądanie (`hello`, `start`, `orders`, `step`, `view`, `hash`, `quit`). Bez sieci.
- `MatchEngine.tick(aiUS, aiVDV)`: jeden krok z decyzjami AI. `runMatch` i pomost używają tej samej ścieżki; hash replayu przed wydzieleniem i po nim jest ten sam (`a531e39f…` dla Waldpass Conquer, ziarno 1985).
- Gra pojedyncza: strona gracza bez AI, widok `observe(strona)` z mgłą wojny. AI kontra AI: obie strony AI, zbudowane jak w `verify-replay`, widok całego pola z klatki replayu.
- `godot/scripts/SimBridge.gd` uruchamia Node (`node` w PATH albo `ALPENFRONT_NODE`); `godot/scenes/Match.tscn` pokazuje mecz.
  - Znaczniki jednostek (ikona i nazwa o stałej wielkości na ekranie), smugi strzałów, wynik, czas, RP, prędkość: pauza, 1×, 4×, 16×.
  - Rozkazy gracza: wybór jednostki LPM, ruch LPM na miejscu, wezwanie z rezerwy, zajęcie sektora, podjęcie i dostarczenie celu, wsiadanie i wysadzanie.
- Odbiór:
  - `node tests/i2_bridge.test.js` (w `npm test`): AI kontra AI przez proces pomostu ma hash Simulation Lab w Conquer i Extraction; gracz widzi tylko swoje i wykryte jednostki; rozkazy przechodzą przez `submitOrders`.
  - `godot --headless --path . -s res://godot/tests/bridge_replay_test.gd`: mecz rozegrany z Godota krok po kroku (420 żądań `step`) ma hash `verify-replay`.

## I3: wynik

- **Silnik:** rozkaz ruchu ma `route: 'shortest' | 'fastest'`:
  - `shortest` to najkrótsza droga, także po bezdrożach;
  - `fastest` to najmniejszy czas według `SURFACE_SPEED_PCT` nawierzchni, czyli głównie drogi.
  - `observe` podaje dla własnych jednostek resztę trasy (`route`). Hash replayu bez zmian.
- **Obraz (`godot/scripts/match/`):**
  - `RouteGeometry.gd`: osie dróg z wypieku (`world.routes[].points`), odczyt pozycji symulacji jako (krawędź, ułamek) i próbkowanie punktu na osi.
  - `UnitView.gd`:
    - drużyny z animacją marszu lub biegu (próg 2,4 m/s) i ustawieniem w kolumnie;
    - pojazdy pochylone według terenu;
    - śmigłowce 45 m nad ziemią;
    - pierścień zaznaczenia; nazwa tylko pod kursorem albo przy jednej zaznaczonej jednostce.
  - Między krokami symulacji jednostka jedzie po osi drogi. Po minięciu węzła najpierw kończy starą krawędź. Jednostki na tym samym odcinku idą jedna za drugą (16 m dla drużyny, 22 m dla pojazdu).
  - `CoverPoints.gd`: osłony z rekwizytów mapy (`tactical.coverClasses`) i budynków, do 70 m od miejsca. Zatrzymana drużyna stoi w linii za osłoną, przodem do wroga: tam, gdzie wskazał gracz, albo przy najlepszej wolnej. Pojazdy stoją w pierścieniu przy miejscu.
- **Sterowanie (gra pojedyncza):**
  - LPM zaznacza jednostkę, z Shiftem dodaje. Przeciągnięcie LPM zaznacza ramką.
  - PPM: ruch do miejsca pod kursorem najkrótszą drogą. F + PPM: najszybciej, drogami.
  - Przeciągnięcie PPM nadal obraca kamerę.
  - Przy zaznaczonej piechocie kursor nad osłoną pokazuje punkty, w których staną żołnierze: zielone dla pełnej osłony, żółte dla częściowej. PPM zapisuje tę pozycję.
  - Planowana trasa zaznaczonych jednostek to cienka przerywana linia po osi drogi z kółkiem u celu.
  - B: posiłki. Spacja: pauza. Esc: odznacz.
- **Interfejs (`MatchHud.gd`):**
  - górny pasek: tryb, czas, wynik, RP, posiłki, prędkość;
  - dolny pasek: karty jednostek (portret, kolor strony, zdrowie, strzałka ruchu). Klik zaznacza, dwuklik pokazuje jednostkę;
  - panel zaznaczenia z akcjami;
  - okno posiłków: karty z portretem, kosztem i czasem odblokowania.
  - Portrety z modeli: `godot --path . -s res://godot/tools/bake_unit_icons.gd` zapisuje je do `assets/out/icons/`.
- **Parametry przeglądu po `--`:**
  - `--follow`, `--distance M`: kamera za pierwszą zaznaczoną jednostką;
  - `--hover-cover SITE`: kursor nad osłoną przy miejscu;
  - `--reserve`: otwarte okno posiłków;
  - `--dump-units`: pozycje jednostek w logu.
- **Odbiór:** `npm test` przechodzi (292 PASS). `bridge_replay_test.gd` daje hash `a531e39f…`, równy Lab.

## I3e: sterowanie (lista A po przeglądzie CoH 1–3 i WARNO)

| Co | Jak | Gdzie w kodzie |
|---|---|---|
| Pozycja i front | PPM: oddziały zajmują osłony najbliższe kursora, po jednej na oddział. Gdy osłon brakuje, stają w linii w otwartym terenie, a pojazdy za punktem. Przeciągnięcie PPM obraca front według strzałki. PPM w miejscu, gdzie oddział już stoi, zmienia tylko jego pozycję przy tym miejscu. | `Match._plan_slots`, `CoverPoints.formation(…, facing)` |
| Podgląd | Przed kliknięciem punkty żołnierzy w kolorze osłony: zielone dla pełnej, żółte dla częściowej, białe dla otwartego terenu. Pojazd ma krążek. | `Match._update_hover` |
| Kolejka | Shift + PPM dodaje odcinek. Następny odcinek rusza, gdy jednostka stanie. Kolejne odcinki to bledsza przerywana linia. | `Match._run_queues`, `_plan_path` |
| Zmiana rozkazu w drodze | PPM na jednostce w ruchu: symulacja zawraca albo jedzie dalej, zależnie od tego, co szybciej prowadzi do nowego celu. Rozkaz ma `redirect: true`, AI go nie wysyła, więc hash Lab bez zmian. | `MatchEngine.#reroute` |
| Odwrót | R albo przycisk w panelu: najszybciej do bazy, także ze środka drogi. Jednostka w ruchu nie strzela. | rozkaz `retreat` w `match_engine.js` |
| Grupy | Ctrl + 1–9 zapisuje grupę, 1–9 ją zaznacza, dwa szybkie wciśnięcia centrują kamerę. | `Match._group` |
| Ten sam typ | Dwuklik na jednostce zaznacza wszystkie jednostki tego typu na ekranie. | `Match._select_type` |
| Desant | PPM piechotą na własnym transporcie: wsiadanie. Jeśli transport stoi gdzie indziej, oddział najpierw tam idzie. U: wysadzenie. | `Match._command_board`, `_unload` |
| Holowanie | PPM działem na ciężarówce (M35, GAZ-66) albo BTR-D: obsługa podprowadza działo do haka i wsiada. Jeden pojazd ciągnie jedno działo i jedzie wtedy 75% prędkości. U: odczepienie. | `TowedGun`, `GunCrew.hitch`, `transport_domain.js` |
| Dym | C, potem LPM: własny dym zaznaczonych jednostek, tylko tych, które go mają (granaty M18/RDG-2 w drużynach, zwiadzie, saperach i dowództwie; wyrzutnie BMD-1/1K; pociski moździerzy i dział). Shift + C: zasłona artylerii spoza mapy, wzywa ją tylko dowództwo lub obserwator. | rozkaz `unit_smoke`, `Match._unit_smoke_at`, `_barrage_at` |
| Zasięg i linia wzroku | Zaznaczone jednostki mają pierścień zasięgu broni po terenie. Wciśnięte V pokazuje linię od pierwszej zaznaczonej jednostki do kursora: zielona, gdy widać, czerwona, gdy zasłonięte, z odległością i informacją o zasięgu. Liczy to reguła symulacji (`hasLos`, z dymem) przez polecenie pomostu `los`. | `Match._update_sight`, `godot_bridge.js` |
| Kamera w meczu | WASD i krawędzie ekranu przesuwają, Q/E i przeciągnięcie ŚPM obracają, kółko przybliża. PPM jest zarezerwowany dla rozkazów. | `Match._camera_keys` |

Odbiór:
- `npm test`: 293 PASS, w tym test zmiany rozkazu w drodze i odwrotu w `i2_bridge.test.js`.
- `bridge_replay_test.gd`: hash `a531e39f…`, równy Lab.
- `godot --headless --path . res://godot/scenes/Match.tscn -- --selftest` przechodzi 12 kontroli przez te same funkcje, które wywołują mysz i klawisze: grupy, kolejka, front, zmiana rozkazu w drodze, odwrót, wsiadanie, wysadzanie, dym, dwuklik.

Poza zakresem (lista B): postawa ogniowa, stop w pół drogi, wsteczny, atak w ruchu, mapa taktyczna.

## I3f: strefy widoczności, miejsca w pozycji, tryby ognia

Zasada: obraz i symulacja mówią to samo. Jednostka nie zobaczy niczego poza polem widzenia i nie strzeli poza zasięg broni, nawet gdy cel widzi.

| Co | Jak | Gdzie w kodzie |
|---|---|---|
| Siatka widoczności | Wypiek z mapy co 8 m (250 × 163 kratki). Dla każdej kratki: wysokość terenu, wysokość przeszkody (dach budynku, korony lasu 16 m) oraz rodzaj ukrycia: otwarte, roślinność, las, budynek, przy budynku. Do tego przebieg każdej drogi tak, jak ją rysuje gra. | `godot/waldpass/source/visibility.py` → `simulation/design/maps/waldpass.visibility.json` |
| Linia wzroku | Promień od oka (1,8 m piechota, 2,6 m pojazd) do celu na wysokości 1,4 m. Teren albo dach na drodze zasłania. Las przepuszcza około trzech kratek (24 m), dalej zasłania. Grunt do 12 m od obu końców nie zasłania, bo żołnierz wychodzi na grzbiet lub róg. Dym zasłania na każdej odległości. Reguła z 7 kół i pewnej widoczności do 180 m zostaje tylko na mapach bez siatki. | `engine/visibility_grid.js` `sightLine`, `MatchEngine.#sees` |
| Wykrycie | Zasięg wykrycia zależy od kratki, w której stoi wróg: otwarte 100% wzroku obserwatora, roślinność 50%, las 30%, budynek 10% (minimum 60 m). Pojazd +15 pkt., ruch +20 pkt. Strzał zdradza pozycję na 10 s (co najmniej 75%). | `VisibilityGrid.detectionRangeM` |
| Miejsce w pozycji | Symulacja zna dokładne miejsce jednostki: punkt wybrany przez gracza (`spot` w rozkazie ruchu, do 80% promienia pozycji) albo najlepsze wolne ukrycie przy środku (najpierw przy budynkach i w lesie). PPM w obrębie tej samej pozycji to przejście w nowe miejsce. Godot stawia jednostki dokładnie tam. | `MatchEngine.#settle`, `VisibilityGrid.pickSpot`, `Match._assign_positions` |
| Strefy jak w WARNO | Przytrzymane V pokazuje strefy pierwszej zaznaczonej jednostki z jej miejsca, a Shift + V z miejsca pod kursorem (planowanie zasadzki). Ciemne: nie widzi. Kreskowane: widzi, ale ukryty tam wróg pozostanie niewykryty na tej odległości (budynki zawsze). Czyste: wykryje wroga. Każdą kratkę liczy symulacja (polecenie `viewshed`). | `MatchEngine.viewshed`, `Match._update_zones` |
| Tryby ognia | G albo przyciski w panelu jednostki. Swobodny: strzela do każdego widocznego wroga w zasięgu. Odpowiedź: strzela dopiero, gdy wróg ją wykryje albo do niej strzela (pamięta to 20 s): zasadzka, oszczędzanie amunicji. Wstrzymaj: nie strzela. AI zostawia ogień swobodny. | rozkaz `fire_mode`, `Match._cycle_fire` |

Odbiór:
- `npm test` przechodzi, w tym `i3f_visibility.test.js`: dom zasłania już na 40 m, skraj lasu widać, a głąb nie, budynek ukrywa do 60 m, strzał zdradza, miejsce gracza i AI, zgodność `viewshed` z `lineOfSight`, dym tylko z wyposażeniem, Wstrzymaj nie strzela, Odpowiedź nigdy nie otwiera ognia pierwsza.
- `bridge_replay_test.gd`: nowy hash `d79158f9…`, równy Lab. Stary hash `a531e39f…` przestał obowiązywać, bo zmieniły się reguły widoczności.
- Selftest Godota przechodzi 16 kontroli, w tym miejsce oddziału w symulacji, strefy V i tryb ognia G.
- Wyniki AI kontra AI (conquer, 10 ziaren): US 8, VDV 1, remis 1. Przed zmianą: US 8, VDV 2. Po zamianie stron US 7, VDV 2, remis 1. Przewaga US wynika z profili frakcji, nie z siatki.

## I3g: symbole NATO i układ interfejsu

Obecny układ i kolory opisuje etap 5 w [planie grafiki](PLAN-GRAFIKI-WALDPASS.md). Poniżej stan z I3g.

- **Symbole na mapie:** zamiast kropek każda jednostka ma symbol APP-6. Własna strona ma prostokąt, wróg romb, w kolorze strony. W środku rodzaj wojsk:
  - piechota X, desant powietrzny „skrzydełka”, aeromobilna „V”;
  - zwiad ukośna kreska, przeciwpancerni „^”, OPL łuk, moździerz;
  - saperzy, sanitariusze, transport (koło), zaopatrzenie, gąsienice (owal), koła („ooo”), śmigłowiec (muszka);
  - dowództwo ma laskę sztabową.
  Nad ramką jest szczebel: drużyna •, sekcja Ø. Napisy (ASLT, MG, ATGM, MANPADS, ZU-23, APC, C2, U/A/R/C) są rysowane kreskami, bo rasteryzer SVG nie ma czcionek. `godot/scripts/match/MilSymbol.gd`, tablica przeglądowa: `godot/tests/symbol_sheet.gd`.
- **Prawy dolny róg:** 9 pól z tym, co mogą zaznaczone jednostki.
  - Rząd 1: tryb ognia (aktywny podświetlony).
  - Rząd 2: dym własny z zapasem, zasłona artylerii z liczbą wezwań, strefy widoczności.
  - Rząd 3: odwrót i dwie akcje miejsca (zajmij sektor, wsiądź, wysadź, podejmij lub dostarcz cel).
  - Postawa (klęk lub leżenie) dojdzie w I5.
  `Match._ability_slots`, `MatchHud.show_abilities`.
- **Prawy górny róg:** zakładka „Posiłki (B)”, okno wysuwa się z prawej krawędzi.
- **Lewa strona:** wszystkie skróty klawiszowe, małe, białe, półprzezroczyste.

## I4: stany i animacje

Każde trafienie liczone w symulacji ma swój obraz na modelu. Liczby i reguły dalej należą tylko do `MatchEngine`.

- **Zdarzenia trafień:**
  - `MatchEngine.hitEvents` zbiera w każdym kroku:
    - `wound` / `death` z numerem żołnierza w składzie drużyny (ta sama kolejność co figury);
    - `hull` (z `hullHp` / `maxHullHp`), `fault` z kanałem usterki;
    - `destroyed` z miejscem oraz poległymi z załogi i desantu.
  - Pomost oddaje je w `step` jako `hits`. W `view.fallen` dla każdej pokazanej jednostki są jej polegli i ranni, więc oddział zobaczony pierwszy raz już po stratach nie ma pełnego składu.
  - Zdarzenia nie wchodzą do powtórki.
- **Piechota:**
  - Poległy gra `death` i zostaje tam, gdzie padł (węzeł `Fallen`), także gdy oddział odejdzie.
  - Ranny gra `hit_react`, kładzie się, a po chwili jest zabierany.
  - Martwi i ranni wypadają z szyku i z postaw.
- **Ogień piechoty:**
  - Strzelający obracają się lufą do celu.
  - Za osłoną klęczą. W otwartym polu dwóch na trzech kładzie się, reszta klęczy.
  - Po trzech seriach przychodzi przeładowanie (`reload`); taśma KM starcza na sześć serii.
  - Każdy strzelec ma własny błysk wylotowy i chwilę światła.
  - Postawa walki trwa 15 s czasu gry po ostatnim strzale, potem żołnierze wstają.
- **Rozkładanie KM (reguła silnika):**
  - M60 i PKM strzelają dopiero po 10 s bezruchu (`setupS` w profilu broni). Przejście w obrębie miejsca liczy się jako ruch.
  - `observe` podaje `setupReadyAt`.
  - Na mapie obsługa KM po zatrzymaniu kładzie się za bronią, a za osłoną strzela oparta o nią.
- **Szyk w marszu:** oddział nie idzie w linii. Co 60 m zmienia szyk między kolumną schodkową a klinem, żołnierze rozchodzą się i zwierają, a każdy dochodzi do swojego miejsca krokiem.
- **Pojazdy i śmigłowce:**
  - W ruchu `drive` albo `fly_forward`; uszkodzony śmigłowiec gra `damaged_flight`.
  - Na zatrzymanie `brake` albo `landing`.
  - Przy strzale `fire` / `fire_atgm` / `fire_cannon` / `fire_rocket`.
  - Trafienie w kadłub gra `hit`, usterka `damage`. Poniżej połowy wytrzymałości pojazd dymi.
  - Zniszczenie gra `destroy` albo `crash`; śmigłowiec spada na ziemię. Wrak jest ciemny, pali się, dymi i zostaje na mapie bez symbolu i rozkazów.
- **Etykiety miejsc** wygaszają się przy kamerze, tak jak symbole jednostek.
- **Kontrola:**
  - `godot --path . res://godot/scenes/Match.tscn -- --kind ai_vs_ai --i4-check` gra do strat i sprawdza:
    - liczba ciał na mapie = liczba zdarzeń śmierci;
    - każdy oddział na mapie ma dokładnie tylu brakujących, ilu ma poległych i rannych w symulacji;
    - wraki zostają.
  - Testy Node:
    - każdy poległy w `PersonnelDomain` ma zdarzenie `death` albo jest w załodze lub desancie zniszczonego pojazdu (ziarna 1985 i 7);
    - KM nie strzela przed rozłożeniem.
- **Powtórka:** reguła KM zmieniła hash (ziarno 1985, conquer) na `fd45fbc1…`; Godot równy Lab.
- **Przegląd:** `--i4-demo wreck|body|fight` (z `--i4-off` jak przed I4), zrzuty w `docs/img/i4/`.
- **Bilans conquer (10 ziaren):** US 9, VDV 1 (przed regułą KM: US 8, VDV 1, remis 1).
- **Brakuje klipu strzału na leżąco:** żołnierz leżący trzyma postawę, a strzał widać po błysku. Klip `prone_shoot` trzeba dopisać w Kuźni Animacji (`bake_infantry_animations.py`).

## I5: strzał, osłona, postawa, ruch w walce

Rachunek strzału przebudowany. Wzór siedzi w jednym czystym module `simulation/engine/fire_model.js`, a testy są w `tests/i5_fire.test.js`.

- **Szansa trafienia jednego strzału** (seria albo salwa całej jednostki):
  ```
  szansa = siła × liczebność × osłona celu × (100 + wysokość + doświadczenie + postawa)
           × odległość × ruch × własne stłumienie, w przedziale 3% … 85%
  ```
  - **Siła i liczebność** bez zmian.
  - **Postawa strzelca:** klęk +5%, leżenie +10%.
  - **Odległość:** 100% do ćwierci zasięgu broni, potem spada do `falloffPct` broni na pełnym zasięgu:
    - karabin 40%, KM 50%, RPG / LAW / M203 35%;
    - działko BMD 55–60%, snajper 75%, ppk 90%;
    - ogień pośredni nie traci celności.
  - **Ruch strzelca:** pojazd 50%, piechota 35%.
  - **Stłumienie:** −1% za każde 2 punkty.
- **Osłona celu z miejsca, w którym stoi** (siatka widoczności z I3f), nie z całego miejsca:
  - Rodzaj terenu: otwarte 10, zarośla 30, las 50, budynek 70, skraj budynku 60.
  - Na postoju na miejscu liczy się większa z tej wartości i zmierzonej osłony miejsca (mury, rowy, gruz), plus postawa: klęk +10, leżenie +20, najwyżej 90.
  - W ruchu sam teren.
  - Pojazdy to duże cele: połowa osłony na postoju, 30% w ruchu.
  - Śmigłowiec w locie ma osłonę 10.
- **Postawa (pole w siatce, klawisz X):**
  - Tryby: samoczynna, leżąca, klęcząca.
  - Samoczynna: w spokoju stoi; w walce (strzał albo ostrzał w ostatnich 20 s) klęczy za osłoną, a w otwartym polu leży.
  - Przygwożdżona leży. KM po rozłożeniu leży, przy budynku klęczy oparty o mur.
  - Leżących wróg wykrywa z 75% odległości.
  - Godot pokazuje dokładnie postawę z symulacji (`posture` w `observe`).
- **Stłumienie (przygwożdżenie):**
  - Każdy strzał w jednostkę, trafiony czy nie, dodaje nacisk broni: karabin 10, KM 18–25, działko BMD 18, granatnik 12, ogień pośredni 30. Trafienie liczy się ×1,5, w pojazd ×0,5.
  - Nacisk zanika o 1 na sekundę.
  - Od 65 piechota jest przygwożdżona: nie strzela, kładzie się, w ruchu czołga się (40% prędkości).
  - Panel jednostki pokazuje osłonę, postawę i nacisk („pod ostrzałem 40”, „PRZYGWOŻDŻONA”).
- **Siła rażenia:** jedno trafienie broni obszarowej może wyeliminować kilku ludzi. Moździerz i artyleria do 3, granatnik i działko BMD do 2; każdy kolejny z szansą 50%.
- **Ogień w ruchu (pole w siatce, klawisz J: „W ruchu: strzela / staje do strzału”):**
  - Pojazdy z bronią pokładową strzelają w ruchu (50% celności).
  - Piechota może strzelać w marszu (35% celności), ale tylko do celów bliżej niż 40% zasięgu broni.
  - Ppk, moździerze, działa i KM w ruchu nie strzelają nigdy.
  - Domyślnie piechota staje do strzału: zatrzymuje się, gdy ma cel, strzela z pełną celnością i idzie dalej. Pojazdy domyślnie strzelają w ruchu.
  - Jednostka z „wstrzymaj ogień” nie staje.
  - Rdzeń (`TransportDomain`) pozwala teraz w ruchu zużyć amunicję na strzał (`engage`, `special`, `support_fire`); wszystkie inne zdarzenia logistyki dalej wymagają postoju.
- **Tryb ruchu (pole w siatce, klawisz H: marsz / polowanie):**
  - Marsz: idzie do celu.
  - Polowanie: przy pierwszym kontakcie (cel w zasięgu albo ostrzał) staje na drodze, a piechota przechodzi do najlepszej osłony w promieniu 30 m.
  - Nowy rozkaz ruchu prowadzi dalej.
  - Godot pokazuje zatrzymaną jednostkę w szyku, nie w marszu.
- **Siatka 3×3:**
  - Rząd 1: ogień (G), postawa (X), ruch (H).
  - Rząd 2: w ruchu (J), dym (C), zasłona artylerii (⇧C).
  - Rząd 3: odwrót i dwie akcje miejsca.
  - Strefy widoczności zostają pod V.
- **Kuźnia Animacji:**
  - Nowy przepis `modern-pixel/recipes/motion/postures/prone_shoot.json` (seria 3 strzałów w leżeniu). Pasuje na szwach do `crouch_to_prone` i `prone_to_stand` i przechodzi bramkę na dwóch sylwetkach (test `test_motion_postures.py`).
  - Wypiek 36 modeli: `prone_shoot` przyjęty w 30. Odrzucony w us_dragon, us_tow, vdv_fagot i vdv_mortar: wyrzutnia przebija tułów, tak samo we wszystkich klipach z klękiem, więc to stary błąd. Odrzucony też w vdv_cmd i vdv_mg: prawe ramię wchodzi w tułów o 1,5–2,7 cm (limit 1,5 cm). Te modele strzelają na leżąco w pozie `crouch_to_prone`, a strzał widać po błysku.
  - Wypiek `bake_infantry_animations.py` dodaje klip do wszystkich modeli piechoty.
- **Powtórka:** hash dla ziarna 1985 (conquer) to teraz `8b9a1f73…`, Godot równy Lab; mecz kończy się szybciej (241 klatek zamiast 421).
- **Bilans (10 ziaren):**

  | Tryb | Przed I5 | Po I5 |
  |---|---|---|
  | Conquer | US 9 : VDV 1, celność 18,6% | US 10 : VDV 0, celność 14,4% |
  | Extraction | 5 : 5 | 4 : 6 |

  Mniej zabitych, tyle samo rannych, więcej utraconych pojazdów (słaba osłona w ruchu).
  - Pierwsza wersja z ogniem piechoty w ruchu na pełny zasięg dawała w Extraction 2 : 8. Piechota marnowała amunicję w marszu, stąd domyślne „staje do strzału” i strzał w marszu tylko z bliska.
- **Strzał w marszu:** nie ma klipu `walk_shoot`. Strzelających w ruchu widać po błyskach. Klip do dopisania w Kuźni.


## I5b — balans US/VDV, przeciąganie liny, zaopatrzenie

Pomiar: Waldpass, pomost (AI ze stałymi ustawieniami), 50 ziaren × zamiana stron = 100 meczów na tryb.

### Przyczyny jednostronnego balansu (Conquer US 33 : VDV 7)

1. **Wybór broni:** drużyna zawsze brała broń o największej sile (M203/RPG, amunicja X). Po zużyciu granatów nie strzelała wcale, choć miała amunicję A.
2. **Brak zaopatrzenia w polu:** amunicji A wystarczało na 8 salw (80 s). Rozkaz `resupply_home` zaczynał zadanie, którego nic nie kończyło. Ciężarówki stawały też bez paliwa.
3. **Puste drużyny:** jednostki z 0 ludzi były „aktywne” i w nieskończoność blokowały sektory.
4. **Spór o sektor:** sektor blokowała każda jednostka (ciężarówki, medycy), więc przez 70–80% czasu był w sporze. Mecz rozstrzygał wyścig o pierwsze przejęcia, który US wygrywał śmigłowcem UH-60 w 45 s.
5. **AI:**
   - BMD wiozło drużynę dowodzenia, która nie zajmuje sektorów.
   - Jednostki, które nie zajmują sektorów, szły do wioski.
   - VDV kupowało bezużyteczne UAZ i drugi zespół przeciwlotniczy.
   - Profil VDV odwoływał się do Mi-24, którego nie ma w puli.
6. **KM:** zespoły KM nigdy nie strzelały, bo postój do strzału trwał krócej niż 10 s rozkładania.
7. **Długość meczu:** przy 300 VP mecz trwał ~12 min. Wahadło śmigłowców US dawało około +18 pp. Przy dłuższym meczu przewaga znika.

**Czy US jest za mocne?** Lekko:
- US startuje z 34 ludźmi, VDV z 24.
- UH-60 szybko przewozi drużyny.

Koszt za żołnierza jest równy. Po poprawkach i przy celu 600 VP strony są wyrównane.

### Zmiany

- **Silnik:**
  - Broń wybierana po spodziewanym efekcie i dostępnej amunicji.
  - Paczki salw: jedna amunicja A to 3 salwy `engage` albo 2 salwy `support_fire`.
  - Dyscyplina ognia: strzał przy szansie ≥ 8%, pod ostrzałem ≥ 5%.
  - Postój do strzału trwa co najmniej czas rozkładania.
  - Drużyna bez ludzi jest stracona (`loss`).
  - Sektor blokuje tylko jednostka bojowa.
- **Przeciąganie liny (jak w Company of Heroes):**
  - **Sektor:** pasek od −100 (VDV) do +100 (US). Ciągną ludzie drużyn zdolnych do zajmowania, 0,5/s na żołnierza (maks. 8/s), wynik to różnica stron. Wróg najpierw neutralizuje sektor (nowe zdarzenie `neutralize` w `ConquerDomain`), potem go przejmuje. Rozkaz `capture` tylko sprawdza warunki: drużyna stojąca w sektorze ciągnie sama.
  - **Skrzynia:** ładuje ją załoga wozu ewakuacyjnego (2/s na człowieka, maks. 10/s). Wrogie jednostki bojowe przy skrzyni wstrzymują załadunek. `extract_pickup` przechodzi dopiero przy pełnym pasku (inaczej odmowa `LOADING`).
  - `observe` podaje `progress` sektorów i skrzyń.
- **Zaopatrzenie polowe:**
  - Nowe rozkazy `supply_load` (z własnego składu) i `supply_unload` (do jednostki obok, także do siebie: paliwo).
  - Domyka je nowy krok `#stepLogistics`.
  - AI wozi ciężarówkami amunicję i paliwo do jednostek, którym brakuje.
- **AI:**
  - **Zasadzki:** w ukryciu (≥ 30) ogień tylko w odpowiedzi, a wróg bliżej niż 230 m zwalnia ogień.
  - **Dym:** pod presją przy spornym sektorze.
  - **Polowanie:** zatrzymane wznawia się, gdy wróg zniknie. Po 30 s przechodzi w szturm marszem.
  - **Lądowiska:** tylko zimne, a w Extraction najbliższe środkowej skrzyni.
  - **Eskorta:** idzie do środkowych skrzyń.
  - **Jednostki bez zdolności zajmowania** nie idą do pustych sektorów.
  - **Rozkazy taktyczne** mieszczą się w limicie kompetencji (1/3 limitu, nowicjusz nie robi mikro).
- **Konfiguracja:** cel Conquer 600 / 900 / 1200 VP (kompania / wzmocniona / batalion).
- **HUD:**
  - Panel jednostki pokazuje „zajmowanie sektora N%” albo „załadunek celu N%”.
  - Przycisk akcji pokazuje postęp.
  - Demo: `--tug-demo <miejsce> --tug-pct N`.

![Przeciąganie liny na sektorze](img/i5b/tug_sektor.png)

### Wyniki (100 meczów na tryb)

| Tryb | Przed | Po |
|---|---|---|
| Conquer | US 33 : VDV 7 (40 meczów) | US 45 : VDV 55, strony: zachód 50 / wschód 50 |
| Extraction | US 44 : VDV 56 | US 42 : VDV 42 : 16 remisów |

**Otwarty problem w Extraction: przewaga strony zachodniej (82 : 2).**
- Wynik rozstrzyga skrzynia w wiosce. Ciężarówki obu stron docierają tam równocześnie (305 s), więc wygrywa ten, czyja piechota dojdzie pierwsza.
- Piechota z zachodu (sad Oberhof 149 m od wioski) dochodzi średnio 25 s wcześniej niż ze wschodu (żywopłot Sattel 265 m).
- Bez walki czasy przejścia są równe (245 s / 240 s), więc o różnicy decyduje teren podejścia.
- Do poprawy w generatorze mapy: wyrównać podejścia do wioski albo przesunąć skrzynię.

**Powtórka:** hash dla ziarna 1985 (conquer) to teraz `233c78bb…` (269 klatek), Godot równy Lab.

Próba wycofywania ciężarówek przy wrogu przechyliła wynik na VDV (11 : 61), więc ją cofnięto.

---

## I5c — grafika Vulkan, sterowanie i walka CoH/WARNO, swobodny ruch 2D (2026-12-13)

Seria prac domykających fizyczną integrację transportu (`AW-10`), walki pojazdów (`AW-11`), kontroli sektorów (`AW-16`) oraz grywalność RTS w Godocie (gałąź `claude/zealous-franklin-vs8a9f`, scalona do `main`).

### Grafika i wydajność (Godot 4.6)
- Przejście z `gl_compatibility` (OpenGL) na **Vulkan (`forward_plus`)**: SSAO, oświetlenie z nieba (`AMBIENT_SOURCE_SKY`), ACES, FSR 2.2, culling cieni i animacji odległej piechoty, pula markerów podglądu oraz optymalizacja `terrain.gdshader`.
- **Drzewa 3-poziomowy LOD** (3D / karty / impostor 8×128) z oświetlonym shaderem i spójną kolorystyką.
- **Detale terenu:** gęsta 7-źdźbłowa trawa GPU (clumping, płynny zanik do 104 m), kałuże i mokre powierzchnie na drogach/terenie.

### Swobodny ruch 2D, sterowanie i transport (CoH / WARNO)
- **Swobodny ruch 2D A\* (`freePath`)** w `MatchEngine` na siatce 12 m z kopcem binarnym, rasteryzacją sieci dróg (`road` asfalt, `dirt` i `mountain_trail` jako drogi gruntowe z odpowiednim bonusem prędkości) i wygładzaniem *string-pulling* (bez zygzaków i bez przypinania gracza do 12 węzłów POI). Dla AI i powtórek zachowany determinizm i kompatybilność wsteczna.
- **Krok symulacji `1 s`** w grze pojedynczej (`stepSeconds = 1` w `godot_bridge.js`), przy zachowaniu `5 s` w AI vs AI i `--selftest`.
- **Rozkazy taktyczne CoH/WARNO:** `PPM` na wroga = *Focus Fire* z automatycznym pościgiem i zatrzymaniem na ~90% zasięgu broni + czyszczenie celu po śmierci/FoW; `T`/`Backspace` = STOP; `Z` = jazda wstecz (*Reverse*, 55% prędkości, przód pancerza na wroga); `M` = jednorazowy *Attack-Move*; `F` = klikalny *Fast Move*; `U` / `Shift+U` = wysadź na miejscu / w punkcie; Spacja = pauza/`1×`; `G` (dyscyplina ognia) i `R` (odwrót) działają też dla śmigłowców w locie; zbiorcze akcje dla całej zaznaczonej grupy.
- **Śmigłowce WARNO:** ciągły model lotu 60–144 FPS (rozruch wirnika, płynny start/zawis/lądowanie, szukanie płaskiego LZ, `Shift+PPM` kolejka trasy lotu, latanie bokiem), zniesienie blokady 10 s na lądowanie i wymogu tego samego `site` przy załadunku (`<= 25 m`).
- **Załadunek i desant:** żołnierze podbiegają do drzwi i wsiadają po kolei; nad transportem widać żywą etykietę `ZAŁADUNEK X/Y...` i `DESANT ×N`; ruszenie transportu natychmiast przerywa załadunek i przywraca widoczność drużyny.

### Walka, osłony, budynki i czytelność pola bitwy
- **Wieże, lufy i wylot ognia:** płynny obrót `turret` / `gun_cradle` (pojazdy/działa) i `chin_turret` / `chin_gun` (śmigłowce) na cel przed i w trakcie ognia; błyski i smugi wylatują z rzeczywistej lufy (`muzzle_flash`) i wysokości lotu śmigłowca; czerwona linia ataku do `focusTarget`.
- **Kierunkowy pancerz i osłona w symulacji:** pancerz pojazdów zależny od kąta trafienia (przód `1.0×`, bok `1.45×`, tył `2.0×`) + opóźnienie obrotu bezwieżowych dział (`D-30`, `M102`); kierunkowa osłona piechoty (`coverFacing`, flankowanie od tyłu niweluje osłonę).
- **Budynki i ciasne osłony:** kursor w obrysie budynku daje żółte kropki wejścia (osłona 75%, walka CQB wewnątrz, stopniowe wbieganie żołnierzy), kursor poza ścianą daje ciasne wielorzędowe krycie za przeszkodą (1:1 zgodne z kropkami podglądu).
- **Kontrola sektorów CoH3 + paski WARNO + animacje:** okrągłe znaczniki sektorów z łukiem postępu `0–100%` i pierścieniami na ziemi (+ synchronizacja `site` po `freeMove`); pasek celowania (zielony) i przeładowania (niebieski) nad każdą jednostką; naturalny stopniowy start piechoty do marszu; naprawa animacji śmierci/ranienia operatorów AT i przejmowanie wyrzutni AT/AA/MG przez kolejnego członka drużyny.
- **Poprawki pomostu:** filtracja `hits` przez mgłę wojny w `godot_bridge.js` i domykanie procesu Node przy błędzie handshake'u w `SimBridge.gd`.

### Weryfikacja przed scaleniem do `main`
- `node --test simulation/tests/aw27_mechanics.test.js simulation/tests/formation.test.js simulation/tests/i2_bridge.test.js` — **3/3 PASS** (determinizm powtórek SHA-256 zachowany).
- Godot 4.6.3 `Match.tscn -- --selftest` — **`SELFTEST PASS (0 failures)`**, zero błędów skryptów.
- Testy E2E nowych mechanik (`freePath` asfalt 97.5% / drogi gruntowe `mountain_trail` 98.5%, zajmowanie sektorów po `freeMove`, pościg `focus_fire`, kierunkowy pancerz/osłona, natychmiastowe lądowanie i załadunek `<= 25 m`) — **PASS**.

