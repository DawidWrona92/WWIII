# Waldpass · plan poprawy grafiki

Punkt odniesienia to WWIII `b7dbf0c` z Kuźnią przypiętą do `41f900ea`. Prace zaczynają się w Godocie na gałęzi `codex-graphic-enchantment`. Obecna dolina, drogi, zabudowa i sektory są podstawą planu.

Kierunek wizualny to alpejska dolina pod koniec września. Z góry powinno być widać różnicę między pastwiskiem, ścierniskiem i lasem. Z kamery taktycznej liczą się granice pól, czytelne drogi i układ zarośli. Przy ziemi widać źdźbła, przerwy między kępami oraz wilgotny brzeg potoku. Ujęcia WARNO służą jako punkt odniesienia dla czytelności na tych trzech skalach.

## Kolejność wdrożeń

1. **Światło i cienie w Godocie.** Oświetlenie dzienne przy stałej ekspozycji. Etap wykonany w `c4df6f8` i zaakceptowany przez Dawida.
2. **Gęstość roślinności.** Dogęszczenie trawy w Godocie wykonane w `4dbd136` i zaakceptowane przez Dawida. Następna próba obejmuje dekoracyjne krzewy przy skraju lasu i potoku.
3. **Kolor i głębia.** Ujednolicić odcień gruntu i trawy, po czym dostroić perspektywę atmosferyczną na dalekim planie.
4. **Pola uprawne we współpracy z Kuźnią.** Opracować trzy próbne działki na dnie doliny. Po sprawdzeniu ich wyglądu z kilku odległości rozszerzyć regułę rozmieszczenia.
5. **Otoczenie doliny.** Dopracować podszyt, brzegi, drogę i wodę. W osobnych próbach sprawdzić niebo, wiatr i przejścia szczegółowości lasu.

## Godot · od najłatwiejszych do najtrudniejszych

| Trudność | Zmiana | Jak ocenić |
|---|---|---|
| Bardzo łatwa | Światło otoczenia, energia słońca i siła SSAO | W cieniu widać podłoże i detale elewacji przy stałej ekspozycji. |
| Łatwa | Zagęszczenie istniejących kęp trawy w `grass_field.gd` | Na jednym fragmencie łąki porównać obecną gęstość z około 2× i 4×. Wybrać po ocenie obrazu, czasu klatki i czytelności sylwetek. |
| Łatwa | Wrześniowa paleta gruntu i trawy | Sucha łąka ma więcej oliwki i słomy. Wilgotny brzeg ma chłodniejszą zieleń. Odcień łąki jest spójny po zaniku trawy 3D. |
| Łatwa | Perspektywa atmosferyczna | Kolejne grzbiety rozdzielają się w `valley_west` i `ridge`. Wieś i znaczniki zachowują czytelność. |
| Średnia | Wysokość kęp, podszyt i zasięg rysowania | Sprawdzić trzy skale kamery i przejazd przez strefę zaniku roślin. Zagęszczać roślinność w pobliżu kamery według wyniku pomiarów. |
| Średnia | Materiał upraw z maski Kuźni | Z góry czytelna barwa działki, bliżej koszenie, ściernisko i bruzdy. Sprawdzić migotanie przy obrocie kamery. |
| Średnia | Pobocza i potok | Sprawdzić osobno przejście asfalt–żwir i kontrast między płycizną, mokrym brzegiem a suchym gruntem. |
| Trudna | Niebo i powolne cienie chmur | Zacząć od statycznego wariantu nieba. Sprawdzić spójność światła na budynkach i gruncie. |
| Trudna | Zgodność modeli, kart i impostorów drzew | Wyrównać jasność i gęstość koron w ruchu kamery. Przenikanie testować, gdy widać skok poziomu szczegółowości. |
| Bardzo trudna | Wiatr i pył | Wprowadzać osobno. Sprawdzić koszt cząstek i zgodność ich widoczności ze stanem meczu. |

## Kuźnia · od najłatwiejszych do najtrudniejszych

| Trudność | Zmiana | Jak ocenić |
|---|---|---|
| Łatwa | Kępy dekoracyjne na skraju lasu, przy miedzy i wodzie | W lokalnych regułach Waldpass porównać około 2× i 3× gęstości krzewów na wybranym fragmencie. Zostawić prześwity i widoczne dojazdy. |
| Łatwa | Podgląd warstw pokrycia | Na jednym podkładzie sprawdzić dno doliny, pastwiska, las, brzegi i obszary wykluczenia. |
| Średnia | Trzy działki próbne | Na dnie doliny przygotować skoszoną łąkę, słomkowe ściernisko i zaoraną ziemię. Każda działka dostaje kierunek pracy i stopień wysuszenia. |
| Trudna | Generowanie pól uprawnych | Wykorzystać istniejące granice i dojazdy. Unikać stromizn, lasu, wody, zabudowy i lądowisk. Sprawdzić na dwóch kolejnych fragmentach doliny. |
| Trudna | Piętra lasu i zarośla | Powiązać skupiska roślin z wilgotnością, wysokością i nasłonecznieniem. Zacząć od roślinności dekoracyjnej przy istniejących drzewach. |
| Bardzo trudna | Pokrycie koron przy dużej odległości | Jeśli przejazdy wykażą ubytki lasu, wygenerować z tego samego drzewostanu maskę pokrycia i uproszczone barwy. Zmierzyć koszt pamięci i wypieku. |

Reguły konkretnej mapy są w `godot/waldpass/source/`, a wspólne generatory w `asset-forge/forge/gen/` w Skills. Kuźnia wyznacza już miedze i otoczenie działek. Pole potrzebuje również typu uprawy dla całej powierzchni. Kanał B obecnej maski gruntu opisuje przekopaną ziemię przy grządkach i wpływa na klasyfikację nawierzchni. Dane o uprawach przekażemy w osobnej teksturze wizualnej, tak aby wypiek zachował klasy nawierzchni, osłony i widoczność.

## Porównania i kryteria odbioru

- Po każdym etapie porównać obrazy przed zmianą i po niej z identycznej kamery, przy tej samej wersji wypieku i ustawieniach jakości. Zapisujemy je razem z wersją kodu.
- Dla roślinności użyć widoków z `graphics_frames.gd -- --meadow` oraz przejazdu `--zoom-play`. W wersji meczu sprawdzić czytelność piechoty i znaczników.
- Na docelowym GPU powtórzyć ten sam przejazd po rozgrzaniu sceny. Porównać medianę i 95. percentyl czasu klatki oraz liczbę wywołań rysowania. Wzrost p95 powyżej 5% jest proponowanym progiem do analizy.
- Po zmianie wypieku uruchomić `audit_bake.py`, `contract_sync.py --check` i `visibility.py --check`. Sprawdzić też powtórkę po każdej zmianie, która może dotknąć symulacji.

## Etap 1 · wynik

Wariant z `c4df6f8` podnosi energię światła otoczenia z 0,90 do 1,08, obniża energię słońca z 1,35 do 1,27 i osłabia SSAO z 1,35 do 1,12. Porównanie w Godocie 4.6.3, Forward+, na wysokich ustawieniach obejmuje widok taktyczny i ścianę domu z poboczem. Oddzielne próby obejmowały mocniejsze światło otoczenia oraz słabsze słońce.

Audyt wypieku zaliczył 12 testów. Kontrakt, siatka widoczności i audyt sceny przeszły kontrolę. Powtórka bazowa zgadza się z Simulation Lab. Render wykonano na programowym Vulkanie, więc pomiar na docelowym GPU pozostaje otwarty.

[Porównanie przed i po](baselines/graphics/waldpass-daylight-before-after.webp)

## Etap 2 · trawa w Godocie

Jedna przesunięta siatka dodaje 2101 potencjalnych kęp w promieniu 48 m wokół punktu skupienia kamery. W środku tego obszaru gęstość siatki się podwaja. Na obrzeżu źdźbła stopniowo maleją. Od 42 m od punktu skupienia dodatkowe kępy zanikają przy oddalaniu kamery, a od 140 m MultiMesh rysuje tylko bazową siatkę. Niskie ustawienia zachowują bazową gęstość na każdym dystansie.

Na wysokich ustawieniach warstwa trawy w zbliżeniu zgłasza 251 097 trójkątów wobec 206 976 w wersji bazowej. Próba z czterokrotnie gęstszą siatką w środku osiągnęła 339 801 trójkątów. W wybranym wariancie zliczone wywołania rysowania pozostają na poziomie bazowym. Czas klatki wymaga pomiaru na sprzętowym GPU.

Sprawdzono cztery ustawienia jakości, przełączanie ich przy nieruchomej kamerze, zakończenie zagęszczania przy 140 m i wygaszenie całej warstwy przy 320 m. Kadry z 22 i 62 m wykonano w Forward+ na wysokich ustawieniach przy zatrzymanym wietrze.

[Porównanie przed i po](baselines/graphics/waldpass-grass-density-before-after.webp)

## Etap 3 · wygląd krajobrazu (gałąź `claude/magical-fermat-xym88s`)

Podstawą są działki z `wip/pola-zarosla` i Kuźnia przypięta do `c27480eb`. Wygląd jest w `godot/landscape_look/` i nie zależy od mapy:

| Plik | Zawartość |
|---|---|
| `landscape_look.gd` | światło, mgła liczona od punktu skupienia kamery, tony roślin i skał, odcień drzew w kępach, bryła cienia |
| `sky.gdshader` | niebo z nieruchomymi chmurami |
| `crown.gdshader` | korony z bliska: postrzępiony brzeg i miękkie światło |
| `ground_look.gdshaderinc` | wrześniowe barwy wspólne dla terenu i trawy, mozaika pól za granicą mapy |

Drzewa bliżej niż 105 m miały barwę rozjechaną z kartami koron (lipa ×2,07, świerk ×1,42). Karty wchodzą teraz od 48 m, a cień dalszych drzew rzuca bryła do 70 trójkątów. Kępa trawy ma 34 cienkie źdźbła zamiast 7 szerokich.

| Kadr | Obraz, mln prymitywów przed → po | Cienie, mln prymitywów przed → po |
|---|---:|---:|
| horizon | 8,01 → 7,01 | 10,17 → 0,72 |
| forest | 4,75 → 4,39 | 7,19 → 1,88 |
| fields | 6,56 → 8,57 | 5,76 → 1,00 |
| valley | 4,66 → 5,12 | 0,43 → 0,95 |
| village | 3,07 → 4,90 | 0,25 → 0,45 |

Wzrost obrazu w trzech ostatnich kadrach pochodzi z łanów i zarośli. W zbliżeniu na łany (`meadow`) cienie nadal kosztują 12,8 mln, głównie przez rośliny uprawne. Render na programowym Vulkanie; czas klatki na GPU niezmierzony.

```bash
godot --path . --rendering-driver vulkan --resolution 1280x720 -s godot/tests/tactical_views.gd -- --graphics wysokie --frames KATALOG
```

[Porównanie przed i po](baselines/graphics/waldpass-krajobraz-przed-po.webp)

## Etap 4 · walka, skały i korony

Kuźnia przypięta do `ee57550e`.

| Co | Gdzie | Uwagi |
|---|---|---|
| Efekty walki | `godot/combat_fx/`, w grze `godot/scripts/match/BattleFx.gd` | smugacze, rakiety ze śladem, wybuchy, zasłony, dymiące wraki, kurz zależny od nawierzchni; moduł nie zależy od gry |
| Wiatr | `wind` w `combat_fx.gd` | 1,7 m/s z lekkim wahaniem kierunku, tylko obraz; zasięg zasłony nadal liczy symulacja, a dym znika kilka sekund po jej wygaśnięciu |
| Skały | `godot/landscape_look/rock_look.gdshaderinc` | rzut tekstury na ściany, ławice, spękane bloki, darń na półkach |
| Karty koron | `godot/landscape_look/crown_card.gdshader` | te same liście co z bliska, bez nowych trójkątów i tekstur |
| Cień żywopłotów | `LOOK.shadow_body(..., bush)` | kopuła zamiast pełnej siatki; łany bez cienia |

Cienie w kadrze `meadow`: 12,8 → 1,7 mln prymitywów. Łany odpowiadały za 2,1 mln, resztę dawały jeżyny i młode drzewka.

Skałę w innej grze opisuje [README modułu](../godot/landscape_look/README.md).

Karty koron, suma ośmiu gatunków (poziom `mid`, RGBA8 z mipmapami):

| Ustawienie | Trójkąty | Pamięć | Obraz |
|---|---:|---:|---|
| `cells` 3, 96 px (w grze) | 15 731 | 20,3 MB | w 1440p nie do odróżnienia od 128 px |
| `cells` 3, 128 px | 15 731 | 36,1 MB | |
| `cells` 4, 128 px | 17 243 | 67,7 MB | prawie bez różnicy |

Klocki w koronach brały się z gładkiej barwy każdego płata, nie z rozdzielczości, dlatego poprawia je shader.

Jasność łanów mierzy `godot/waldpass/tests/crop_tone.py` (luminancja liniowa barw z plików, bez światła). Rośliny z bliska są 2,2–4,6 raza jaśniejsze od gruntu malowanego z daleka; poprawka gry jest w jednym miejscu, `PLANT_TONES`.

```bash
godot --path . --rendering-driver vulkan --fixed-fps 15 --resolution 1280x720 -s godot/tests/combat_fx_views.gd -- --graphics wysokie --frames KATALOG
```

[Porównanie przed i po](baselines/graphics/waldpass-walka-skaly-korony.webp)

## Etap 5 · interfejs meczu

| Co | Gdzie |
|---|---|
| Wspólny wygląd paneli i przycisków | `godot/scripts/match/UiStyle.gd` |
| Minimapa: sektory, znane jednostki, kadr kamery, alarmy; LPM kamera, PPM ruch | `Minimap.gd` |
| Podkład minimapy liczony przy starcie z rzeźby, rodzaju gruntu i drzew wypieku | `MapPicture.gd` |
| Rozkazy w kolumnach Ruch, Walka, Na miejscu; te same funkcje co klawisze | `MatchHud.show_abilities`, `Match._ability_slots` |
| Symbole APP-6: białe znaki na pełnym kolorze strony, pasek stanu po stratach | `MilSymbol.gd`, `UnitView.gd` |
| Symbole, które by się zasłaniały, stają obok siebie i omijają znaczniki sektorów | `Match._spread_symbols` |
| Komunikaty o stratach i ostrzale | `MatchHud.report` |

Podkład minimapy powstaje z `world.json`, wysokości i mapy gruntu, więc nowy las pojawi się na nim po wypieku bez zmian w kodzie.

[Interfejs w meczu](baselines/graphics/waldpass-interfejs.webp)

## Etap 6 · ślady ludzi i ostrzału

Wieś jest opuszczona w pośpiechu i po nawale artyleryjskiej. Właściwa bitwa zaczyna się dopiero w grze. Drogi mają łaty, dziury i ziemię na jezdni, domy odpadnięty tynk, zerwane dachówki i wybite okna. Wokół są leje, ścieżki, ślady gąsienic, gruz i porzucone rzeczy. To sam obraz, bez zmian w danych mapy. Opis: [README modułu](../godot/war_wear/README.md).

[Wieś przed i po](baselines/graphics/waldpass-slady-wojny.webp)

Dla Kuźni zostają rzeczy, które dają osłonę lub blokują przejście: porzucone auta, rusztowania, zawalone budynki i większe sterty gruzu.

## Etap 7 · powietrze i wiatr

Drzewa, łany i zarośla kłaniają się w podmuchach, które wędrują przez mapę. Z dróg gruntowych i orki podnosi się kurz, nad wodą leży cienka mgła, a nad trafionymi dachami snuje się dym. Opis: [README modułu](../godot/air_life/README.md). [Kadr](baselines/graphics/waldpass-powietrze.webp).

## Etap 8 · woda i głazy

- **Jeziora:** drobna fala idzie z wiatrem, w wodzie odbija się niebo, brzeg się rozpływa i liże go cienka fala.
- **Potoki:** nurt i pasma piany, gęstsze na spadkach.
- **Błoto przy brzegach** jest matowe; wcześniej całe trójkąty terenu świeciły jak kałuże.
- **Głazy i rumosz** mają skałę ścian (`boulder.gdshader`), a krzewy podszytu liście jak korony drzew.

[Kadry](baselines/graphics/waldpass-woda.webp)

## Etap 9 · prawdziwa łąka

- Jednakowe źdźbła zastąpiło osiem roślin: trawa zielona, trawa sucha z wiechami, szczaw, zioła, białe baldachy, jaskry, ostrożeń i tymotka.
- Gatunki rosną płatami, a między nimi trafiają się obce rośliny. Na skoszonych łąkach zostaje niska trawa.
- Liczba trójkątów i wywołań rysowania się nie zmieniła. Doszło wycinanie przezroczystości, a jego kosztu na prawdziwej karcie graficznej jeszcze nie zmierzono.

[Kadry](baselines/graphics/waldpass-laka.webp)

## Etap 10 · uprawy, krzewy i skałki

- **Uprawy** są narysowane na płatach i ustawione w dawnych rzędach. Kępa ma do 84 trójkątów zamiast 1600–3500.
- **Jeżyny i młode drzewka** od 60 m mają co trzeci liść, od 170 m co dziewiąty, za to większy. Wcześniej do 540 m rysowały się w całości, bo zwykłe uproszczenie siatki nie działa na luźnych liściach.
- **Skałki** są szerokie u dołu i łamane u góry; bryłę buduje `crag.gd`.
- **Skoszona trawa** ma barwę pokosu i nie układa się w siatkę.
- **Strefa ostrzału** wynika z zabudowy mapy, bo po nowym wypieku wieś stoi gdzie indziej.

Trójkąty w kadrze `meadow`, ustawienia wysokie: 9,8 mln na starym wypieku i 2,2 mln na nowym. Kadr stoi w innym miejscu, więc to porównanie jest przybliżone. Na tym samym wypieku i w tym samym kadrze sama zmiana upraw dała 9,8 → 6,8 mln.

[Kadry](baselines/graphics/waldpass-uprawy.webp)

## Etap 11 · drzewa, zarośla i murki

- **Drzewa** mają gałązki narysowane na płatach (`crowns.gd`) zamiast brył liści. Pień, konary, obrys i barwy zostały z modeli Kuźni. Zastępuje to `crown.gdshader` i `crown_card.gdshader` z etapów 3 i 4.
- **Krzewy** (jeżyny, młode drzewka, podszyt) są zrobione tak samo, w wymiarach dawnych modeli.
- **Gęste zarośla** wyrastają tam, gdzie wypiek postawił obok siebie co najmniej trzy krzewy: 494 kępy.
- **Młode drzewa:** między starymi rośnie 9202 młodszych, od 17 do 72% wielkości modelu, gęściej w lukach. Las ma dzięki temu wszystkie wysokości. Osobne kwatery młodnika odpadły, bo wyglądały jak łaty.
- **Rozgrywka** się nie zmienia: `wilds.gd` nie dokłada przeszkód ani ukrycia. Wszystkie nowe rośliny stoją w komórkach `forest` lub `foliage`.
- **Murki** są ułożone na sucho z polnych kamieni (`drywall.gd`). Mają około 1,0 m zamiast 0,72 m, więc klęczący żołnierz chowa za nimi tułów, a karabin (1,05–1,25 m) ma nad kamieniami. Odcinek ma 1,5 tys. trójkątów zamiast 4 tys. Osłonę liczy nadal symulacja dla całego punktu mapy.

Kadr `forest`, ustawienia wysokie: 3,43 → 2,00 mln trójkątów obrazu, już z młodymi drzewami. Czas klatki na GPU niezmierzony.

[Kadry](baselines/graphics/waldpass-drzewa.webp)

## Etap 12 · chmury i szybszy start

- **Cienie chmur** suną po dolinie z prędkością 7 m/s i padają razem na teren, rośliny, domy i wodę (`air_life/cloud_shade.gdshaderinc`). Środek cienia zabiera 34% światła.
- **Chmury na niebie** płyną z tym samym wiatrem. Odbicia i światło nieba liczą się po kawałku co klatkę (`PROCESS_MODE_INCREMENTAL`), a jasność sceny została taka sama.
- **Start mapy:** 42,5 → 24,6 s na programowym Vulkanie. 99 budynków to 28 modeli, a każdy był czytany z pliku tyle razy, ile stoi na mapie; teraz raz (`_import_once`). Obraz bez zmian, a tekstury domów są w pamięci raz.

[Kadry](baselines/graphics/waldpass-chmury.webp)

## Etap 13 · leje i zniszczenia

- **Lej to zagłębienie terenu:** głębokość 0,42 promienia, wał 0,11 promienia, nieregularna krawędź (`terrain_mesh.gd`, `dig`). Pod lejem siatka gruntu ma oczko 33 cm zamiast 4 m (`war_wear/pits.gd`). Wypiek mapy się nie zmienia.
- **Osłona:** symulacja przyjmuje leje o promieniu od 2 m z ostrzału przed meczem i dodaje nowe po pociskach haubic (2,6–2,9 m). Oddział zajmuje lej sam. W środku klęczy 3–5 żołnierzy, reszta leży za wałem.
- **Tylko duży kaliber:** moździerze 60 i 82 mm nie zostawiają leja, który by kogoś ukrył. W skali kompanii nie ma haubic, więc działają tam leje sprzed meczu; nowe powstają w skalach `reinforced` i `battalion`.
- **Zniszczenia** (`war_wear/ruin.gd`): płot i murek pękają na własne deski i kamienie, płyty chodnika znikają, słupy i drzewa się przewracają, auta są odrzucane, rośliny giną. Domy i mosty zostają. Siatka widoczności też zostaje, więc brak murku nie zmienia ukrycia w jego komórce.
- **Ziemia leja** jest liczona w `terrain.gdshader` dla każdego piksela, bez rozciągniętej tekstury. Wyrzucone grudy (`war_wear/clod.gd`) zastępują pudełka.
- **Koszt:** nowy lej wraz ze zniszczeniami zajmuje 10–30 ms na programowym Vulkanie. W meczu najwyżej 80 lejów.

[Kadry](baselines/graphics/waldpass-leje.webp)

## Co dalej, według wpływu na obraz

1. Pomiar czasu klatki na docelowym GPU, ustawienia średnie i wysokie. Od wyniku zależy reszta, zwłaszcza koszt przezroczystego dymu i szumu liści.
2. Kuźnia: rzędy wysokich drzew na miedzach i gęstszy las (`trees_density` 0,5). Zmienia siatkę widoczności, więc wymaga nowego wypieku i meczów kontrolnych.
3. Kuźnia: jasność roślin uprawnych wyrównana u źródła, wtedy `PLANT_TONES` maleje.
4. Kuźnia: bryła `outcrop` przypomina grzyb, szersza u góry niż u dołu. W Waldpass zastępuje ją `crag.gd`.

## Etap 14 · jednostki z Kuźni Replik

Cała flota, broń, żołnierze i cywilne auta powstają od nowa w Kuźni Replik (Skills, commit `cdbc006e`). Pierwszy krok: strzelcy WDW z AK-74 (`vdv_rifle`, `vdv_rifle_v2`, `vdv_rifle_v3`), używani w wielu drużynach radzieckich. [Ujęcie z gry](baselines/graphics/zolnierz-wdw-replika.webp): w drużynie stoją jeszcze dwa stare modele (jaskrawy beret i kamuflaż w plamy).

| | Stary strzelec | Nowy |
|---|---|---|
| Trójkąty | 17,1 tys. | ok. 36 tys. (replika źródłowa 168 tys.) |
| Powierzchnie | 4 | 3 |
| Tekstury | kolor | kolor 2048, normalna i szorstkość 1024, ok. 5 MB pamięci karty |

- Przepisy: `assets/recipes/replicas/*.json`. Wariant podaje `like` i różnice (głowa, sylwetka, nakrycie głowy).
- Wypiek, ok. 5 minut na żołnierza: `python assets/tools/bake_replica_soldier.py vdv_rifle --forge <Skills> --out assets/out/characters` (warianty do `assets/out/characters/variants`). Wcześniej zbuduj AK-74 z przykładu Kuźni Replik.
- Komplet 13 klipów. Dwa odstępstwa od limitów ruchu są zapisane w przepisie (`accepted`) z powodem.
- Śmierć: broń wypada z dłoni i kładzie się na ziemi.
- `selftest`, `i4-check` i `squad_animation_audit` przeszły. Do zmierzenia na karcie graficznej: koszt pełnej kompanii.

Wszystkie 50 postaci używanych w 23 drużynach USA i WDW (93 żołnierzy) pochodzi już z Kuźni Replik. [Drużyny na mapie](baselines/graphics/druzyny-repliki.webp).

Pełna lista z odhaczaniem: [LISTA-REPLIK.md](LISTA-REPLIK.md). Kolejność dalej:

1. Buchanka (UAZ-452) z rysunku fabrycznego.
2. Warianty żołnierzy USA i ZSRR. Nakrycia głowy i ubiór powstają w Kuźni Replik ze zdjęć i wykrojów, bez gotowych kształtów. Dzisiejsza panama i boonie mają sztywne, płaskie rondo i wyglądają jak kapelusz kowbojski, więc idą do wymiany także w przyjętych strzelcach WDW. Do zbudowania: panama polowa (ZSRR), beret WDW, czapka polowa, boonie i czapka BDU (USA), starsze mundury, bluza, spodnie na but, adidasy. W jednej drużynie żaden żołnierz się nie powtarza.
3. Działa: D-30, ZU-23, M102.
4. Reszta WDW z bronią, pojazdy wojskowe, śmigłowce, cywilne auta.

## Etap 15 · animacje

Zachowania żołnierzy, transport, holowanie i obsługa broni: [LISTA-ANIMACJI.md](LISTA-ANIMACJI.md), opis w [RAPORT-ANIMACJE.md](RAPORT-ANIMACJE.md).
Testy: `godot/tests/transport_test.gd`, `godot/tests/soldier_life_test.gd`.
