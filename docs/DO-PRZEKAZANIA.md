# Do przekazania sesji Kuźni

Zebrane wiadomości, które czekają na przekazanie. Usuwać dopiero po potwierdzeniu, że dotarły. Gałąź: `claude/magical-fermat-xym88s`.

## Decyzje

- **Wieś w Waldpass** jest opuszczona w pośpiechu i po nawale artyleryjskiej, przed bitwą. To nie pobojowisko: kilka domów trafionych wprost, reszta z wybitymi szybami.
- **Podział:** gra rysuje wszystko, co jest samym obrazem. Kuźnia bierze to, co daje osłonę lub blokuje przejście.

## Dla Kuźni, po audycie

1. **Skała:** `godot/landscape_look/rock_look.gdshaderinc`, opis w `godot/landscape_look/README.md`. Bardzo ważna: Kuźnia ma z niej korzystać.
2. **Ślady ludzi i ostrzału:** `godot/war_wear/`, opis w README modułu. Shadery dróg, ścian, dachów i okien nie potrzebują tekstur.
3. **Wiatr i powietrze:** `godot/air_life/`, opis w README modułu. Wspólny wiatr drzew i upraw, kurz, mgła, dym. Działa na każdej roślinie z korzeniem w punkcie 0.
4. **Krzywo porzucone auta,** też z otwartymi drzwiami lub bagażnikiem. Dziś stoją równo i to najmocniejszy zgrzyt w opuszczonej wsi. Do tego traktor w połowie bruzdy, rusztowanie, jedna lub dwie zawalone szopy, meble przed domem.
5. **Ogólna reguła „stan miejsca”:** zamieszkane, opuszczone, ostrzelane. Przyda się w następnych grach.
6. **Dane budynków:** `finishWear` ma 31 z 84 budynków, przydałby się każdemu. Pole `damage` 0–1 pozwoliłoby Kuźni wybierać uszkodzone domy; dziś liczy to gra.
7. **Kształt głazu `outcrop`:** szeroka czapa na wąskiej nodze, jak grzyb. Fakturę ma już ze skały ścian (`boulder.gdshader`), a w Waldpass bryłę zastępuje `crag.gd`. Generator `build_outcrop` warto poprawić tak samo: bloki ścięte płaszczyznami, szersze u dołu.
8. **Potoki zakryte terenem:** na nowym wypieku teren wystaje ponad lustro w 75 z 1041 odcinków, najwięcej o 0,39 m przy (1010, 552) i 0,25 m przy (388, 616). Nurt znika tam na kilka metrów.
9. **Łąka:** atlas `landscape_look/meadow.png` z ośmioma roślinami i skrypt `make_meadow.py`. Nadaje się na wspólny zasób Kuźni. Kolejne pory roku i gatunki to nowe pola atlasu.
10. **Uprawy:** `landscape_look/field_rows.gd` z atlasem `fields.png` zastępuje modele `crop_*`. Kępa ma do 84 trójkątów zamiast 1600–3500. Warto przenieść do Kuźni razem z łąką.
11. **Drzewa i krzewy:** gotowa metoda w `landscape_look/crowns.gd` z atlasem `twigs.png`, opis w README modułu. Bierze model drzewa z Kuźni i zamienia bryły liści na gałązki na płatach. Świerk z bliska ma około 2 tys. trójkątów zamiast 7,5 tys., ze średniej odległości około 450 zamiast 1300. Krzewy mają do 32 trójkątów zamiast 780–6300. Warto przenieść do generatora drzew, razem z obrazkami dalekich drzew (`-far`) wypiekanymi z nowych koron. Poziom `-mid` nie jest już w Waldpass wczytywany, więc wypiek może go pominąć.
12. **Błąd na `main`:** po wypieku z Kuźni 576ab65a `--selftest` zawisa, bo `wp-west-staging` leży teraz w zasięgu wroga i oddział ginie. Na gałęzi `claude/magical-fermat-xym88s` drugi odcinek prowadzi do bazy i test przechodzi.
13. **Dach z blachy:** faktura składu ma jasne kropki rozrzucone losowo. Z bliska wyglądają jak śnieg, nie jak wkręty.
14. **Zarośla i młode drzewa:** `godot/waldpass/wilds.gd` sadzi je przy starcie gry, tylko w komórkach, które siatka widoczności liczy jako las albo zarośla. Las wygląda dużo lepiej, gdy ma drzewa w każdym wieku, od 17 do 72% wysokości starych. Gdy Kuźnia zagęści las, może wypiekać je sama; wtedy `wilds.gd` trzeba usunąć, żeby nie sadzić dwa razy.
15. **Murek `stonewall`:** 18 gładkich kul po 224 trójkąty, wysokość 0,72 m. Gra zastępuje go modelem z `landscape_look/drywall.gd` o wysokości 1,0 m. Klęczący żołnierz ma klatkę na 1,0 m, a karabin na 1,05–1,25 m, więc niższy mur go nie osłania. Ta miara przyda się Kuźni dla każdej niskiej osłony.
16. **Wczytywanie modeli:** ten sam plik GLB wczytany kilka razy kosztuje za każdym razem pełny czas i osobną kopię tekstur na karcie. W Waldpass jedno wczytanie na model skróciło start z 42 do 25 s. Adapter Godota w Kuźni powinien robić tak od razu.
17. **Cienie chmur:** `godot/air_life/cloud_shade.gdshaderinc`, bez tekstur. Nadaje się do każdej gry z otwartym terenem.
18. **Leje jako zagłębienia:** zrobione w grze, bez zmian w wypieku. Teren jest sumą wypieku i lejów (`terrain_mesh.gd`, `dig`), a gęstsza siatka powstaje tylko pod lejem (`war_wear/pits.gd`). Duży lej daje osłonę także w symulacji (`match_engine.js`, `craters`).
19. **Niszczenie:** `war_wear/ruin.gd` rozrywa dowolny model na jego własne części, bez osobnych modeli zniszczonych. Działa, gdy deski i kamienie są w siatce osobnymi bryłami; warto tego pilnować w generatorach płotów, murków i bram.
20. **Braki w animacjach żołnierzy:** `crouch_to_prone` nie mają m.in. `us_assault`, `us_scout`, `vdv_engineer`, a `stand_to_crouch` nie mają `us_rifle_v3` i `us_mg_asst`. `us_assault_mg` ma tylko `idle`. Gra używa zastępczo `prone_shoot`. **Nieaktualne:** żołnierze z Kuźni Replik mają komplet 13 klipów.

## Dla Kuźni Replik (commit cdbc006e)

1. **`in_hands.py` nie przyjmuje wariantu z `base`:** zadanie z `vdv/soldier_helmet.json` kończy się `KeyError: 'seed'` w `prepare`. `outfit.py` ten sam plik buduje.
2. **Postać do gry strategicznej:** żołnierz WDW w hełmie ma 168 tys. trójkątów i 39 powierzchni. Gra ma już własne przejście: `assets/tools/bake_replica_soldier.py` i `replica_pack.py` (odchudzenie każdej warstwy osobno, jeden atlas koloru, normalnej i szorstkości, zacienienie w wierzchołkach, broń na własnej kości; 36 tys. trójkątów, 3 powierzchnie, ok. 5 MB pamięci karty). Warto przenieść je do Kuźni Replik jako zwykły eksport do gry.
3. **Szkielet i klipy:** 13 klipów piechoty z Kuźni Animacji działa na replice bez przeróbek. `postures/prone_shoot.json` istnieje tylko w commicie `3cb40285` i nie trafił do obecnej Kuźni; kopia jest w `assets/recipes/motion`.
4. **Śmierć:** `rifle_death` kończył się karabinem sterczącym w dłoni poległego. Gra ma poprawiony klip `rifle_death_drop.json` i upadek broni na ziemię (`replica_pack.dropped`).
5. **Broń na bark (Stinger, Strzała-3, Dragon):** gniazdo `butt` na rurze wciska ją pod pachę, bo solver dociska je do dołka barkowego jak kolbę. Pomaga przesunięcie gniazda 12–15 cm pod oś rury: rura kładzie się na barku we wszystkich klipach. Przydałby się osobny rodzaj oparcia „na barku”.
6. **Obsługa broni zespołowej:** gra ustawia ciało celowniczego przy uchwytach w czasie gry (`CrewPose.gd`, dwie kości na kończynę), bez osobnych klipów. Działa dla dział, TOW, Fagota i moździerzy.
7. **Warstwa póz nad klipami:** `SoldierPose.gd` i `SoldierActs.gd` dodają około 40 ruchów (strach, osłona, wsiadanie, opatrywanie) na wspólnym szkielecie, bez nowego wypieku. Nadaje się do każdej gry z tymi żołnierzami.
8. **Działa do holowania:** D-30 ma osobne węzły `trail_c/l/r` i `tow_bar`, dzięki czemu gra składa łoża do marszu. Warto robić tak w każdej replice działa.
9. **Magazynek i zamek jako osobne węzły `item_prop_*`:** przy chowaniu karabinu gra musi ukryć je osobno, inaczej wiszą w powietrzu.
10. **Kuźnia Ruchu (gałąź WWIII `claude/magical-fermat-xym88s`, `docs/KUZNIA-RUCHU.md`):** odpowiednik Kuźni Replik dla ruchu. Punkty ze zdjęcia, automatyczne dopasowanie pozy, audyt anatomii i chwytu, pamięć miar. Działa na wspólnym szkielecie, więc nadaje się do Kuźni Animacji. Zdjęcia wzorcowe można brać z DVIDS (służbowe, domena publiczna); zasady i lista w dokumencie. Audyt klipów `crew_pose_audit.gd -- klipy=*` pokazuje nadgarstki do 16° poza zakresem w `us_sniper` i `us_dragon`.

## Uzgodnienia techniczne

- **Karty drzew:** 96 px i `cells` 3 potwierdzone na nowych drzewach w 1440p. Różnica do 128 px to średnio 1 na 255, oszczędność 16 MB.
- **Jasność kart:** gra nie używa już kart `-mid`, więc zostaje tylko jasność obrazków dalekich drzew.
- **Minimapa** liczy się przy starcie z danych mapy, więc nowy las pojawi się na niej sam.
- **Koszt lasu:** liście na kartach obciążają kartę graficzną przy każdym pikselu korony, więc trzeba mierzyć czas klatki, nie same trójkąty.
- **Scalanie:** gałąź zawiera `main`, `forge/krajobraz-gra` i `codex-graphic-enchantment`. Wypiek bez zmian; w symulacji doszły leje jako osłona.
