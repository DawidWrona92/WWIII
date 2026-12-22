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
