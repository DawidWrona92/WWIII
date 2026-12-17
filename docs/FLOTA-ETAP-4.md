# Etap 4 · audyt wizualny floty

**1 z 27 modeli zamknięty w uzgodnionym zakresie.** [Plan prac](PLAN-GRAFIKI.md) · [Historia prób materiałowych](GRAFIKA-WALDPASS.md). Stan modeli z `654ccb7`, audyt 14 grudnia 2026. Numery odpowiadają galerii Godota, w kolejności alfabetycznej plików GLB z tej wersji, najpierw `assets/out/vehicles`, potem `assets/out/air`. Numery pozostają stałe.

**Jak czytać tabelę.** **+** dodać, **~** poprawić istniejący element, **?** sprawdzić przed zmianą, **—** nie dotyczy widocznej konfiguracji. Tekst w kolumnie wierności wskazuje, co porównać ze zdjęciami właściwego wariantu z epoki. Dla wszystkich modeli ta ocena pozostaje otwarta. Podstawą oględzin były 3 widoki na model, receptury w `assets/recipes/vehicles` i generatory Kuźni w `assets/tools`. Obserwacje dotyczą osobnych modeli w galerii. Obsada dodawana przez scenę gry wymaga niezależnego sprawdzenia.

**Zakres.** W zamkniętym nadwoziu sprawdzamy osobno ruchome skrzydło, otwór za nim i widok przez szybę. Modele otwarte bez kabiny nie potrzebują sztucznych drzwi. Sztywne zabudowy i śmigłowce nie wymagają plandeki skrzyni. Jeśli wzorzec nie potwierdzi proponowanego elementu, wpisz powód pominięcia. Każdy wiersz obejmuje też próbę ruchu, LOD i kosztu z planu. Liczba klipów oznacza animacje zapisane w pliku, zero wymaga testu po przełączeniu siatki.

**Dotychczasowe prace przy nr 14.** Próba M to [materiały](baselines/graphics/truck-4-1.webp) z `3ce76be`. Próba K to [kurz i błoto](baselines/graphics/grime-4-2.webp) z `fd47a06` i `7400be1`. Zostały w grze. Po zmianie geometrii trzeba ponownie sprawdzić oba efekty. Kolumna „Już jest” obejmuje również elementy pierwotnego modelu.

## Modele lądowe

| Nr | Model z galerii | Wierność wyglądu · porównać | Drzwi i dostęp | Otwory i szyby | Plandeki | Wnętrze i obsada | Bryła, materiały i detale | Już jest / wykonano | Klipy pełny / L1 / L2 | Powierzchnie | Trójkąty | Odbiór |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | BMD-1 · model gry | Sprawdzić skos przodu i obrys tylnej płyty | ? Typ wejścia | ~ Włazy kierowcy, strzelców, boczne i wieży z obrysami i peryskopami | — | ? Widoczność po otwarciu | ~ Przebudowa WARNO + materiały Kuźni (`alpen_bmd_4bo`/gunmetal/glass/guma/felgi), wypieczona maska `bmd_grime.png` (błoto/sadza/2-tonowe polowe przebarwienia), bump stali, obicia krawędzi, WDW 900 bok+tył | [PRZED/PO](baselines/graphics/flota-01-warno.webp) · [Waldpass 4 kadry](baselines/graphics/flota-01-waldpass.webp) · `bmd_wheels.gd` + `Match --selftest` + `bridge_replay` PASS | 12 / 2 / 2 | 215 | 20072 | Otwarty |
| 02 | Gąsienicowy B | Porównać obrys dachu z 01 i czytelność wariantu z góry | ? Układ dostępu | ~ Odziedziczone włazy i peryskopy z 01 | — | ? Widoczność pod pokrywami | ~ Dziedziczy geometrię WARNO, 6 materiałów Kuźni, `bmd_grime.png` i shader z 01 + anteny C2, agregat i WDW 901 bok+tył | [PRZED/PO](baselines/graphics/flota-01-warno.webp) · `bmd_wheels.gd` PASS | 12 / 2 / 2 | 217 | 20280 | Otwarty |
| 03 | Gąsienicowy C | Zweryfikować wysokość płaskiego dachu i kształt tyłu | ? Sprawdzić tylny dostęp | ~ Nadać grubość krawędziom górnych pokryw | — | ? Widoczne wnęki po otwarciu | ~ Oddzielić panele od poszycia, skorygować jaskrawe koła | Pokrywy zaznaczone na dachu | 11 / 2 / 2 | 226 | 12812 | Otwarty |
| 04 | Gąsienicowy z ładunkiem | Sprawdzić proporcje pakunków względem dachu | ? Sprawdzić dostęp przy ładunku | ? Zweryfikować podziały dachu przy pakunkach | ~ Dodać załamania i pasy na pakunku | ? Wnęki widoczne spoza ładunku | ~ Cień pod ładunkiem, rozróżnić tkaninę i skrzynie, stonować koła | Bryła osłony ładunku | 11 / 2 / 2 | 229 | 13336 | Otwarty |
| 05 | GAZ · skrzynia | Dopasować profil kabiny i odstęp od skrzyni | + Para drzwi kabiny i tylna burta | + Otwory boczne i czołowy, osadzić podzieloną szybę | ~ Krawędź, fałdy, tylny płat i mocowania | + Fotele, deska, kierownica, kierowca | ~ Wydzielić burty i nadkola, zróżnicować płótno | Lustra, szyby, łukowy dach skrzyni | 9 / 0 / 0 | 25 | 7296 | Otwarty |
| 06 | GAZ · zabudowa C2 | Zweryfikować linię dachu i odległość zabudowy od kabiny | + Kabina i wejście zabudowy | + Wyciąć okna kabiny, pogłębić małe okno zabudowy | — | + Kierowca, deska i widoczna część zabudowy | ~ Podzielić długi bok na panele i dodać stopień | Sztywna zabudowa z oknem | 9 / 0 / 0 | 28 | 7312 | Otwarty |
| 07 | GAZ · serwis | Porównać zaokrąglenie dachu i wysokość modułu z 06 | + Kabina i drzwi modułu | + Osadzić szyby w ramach, pogłębić wnękę boczną | — | + Fotele, kierowca, podłoga modułu | ~ Oddzielić element dachowy od poszycia, wymodelować próg | Bryła modułu i nadstawka | 9 / 0 / 0 | 27 | 7392 | Otwarty |
| 08 | UAZ · podstawowy | Osobny audyt historyczny odłożony | Przednie skrzydła w podglądzie, tylne odłożone | Przezroczyste szyby | Płótno z fakturą i mocowaniami | Fotele, kierownica, deska. Obsada i drugi rząd odłożone | [Kurz, rozbryzgi, przetarcia i opony](baselines/graphics/uaz-08-wear.webp) | 094d92b · opcjonalny znak СА | 9 / 0 / 0 | 29 | 6320 | Zamknięty w uzgodnionym zakresie |
| 09 | UAZ · C2 | Sprawdzić wysokość dachu z nadstawką i linię okien | + Wydzielić drzwi po obu stronach | + Rozdzielić boczne szyby i ramy przedniej | ? Zweryfikować dach pod nadstawką | + Kierowca i sylwetki siedzeń za nim | ~ Nadać grubość dachowi i osadzić nadstawkę | Bryła na dachu i podział szyb | 9 / 0 / 0 | 26 | 3520 | Otwarty |
| 10 | UAZ · sanitarny | Sprawdzić łuk dachu i proporcje kabiny do tylnego przedziału | + Drzwi kabiny, boczne i tylne według wzorca | + Oddzielić okna kabiny i przedziału, dodać wnęki | — | + Kierowca, przegroda i widoczna podłoga | ~ Wymodelować nadkola i stopień, zachować czytelność oznaczeń | Oznaczenia, lustra i osobne okna | 9 / 0 / 0 | 24 | 5884 | Otwarty |
| 11 | UAZ · wariant dachowy | Porównać kształt dachu i wsporników z 08–09 | + Drzwi i progi pod linią szyb | + Wyciąć boczne okna i osadzić przednią szybę | ? Ustalić pokrycie pod stelażem | + Deska, kierowca i tylne siedzenia | ~ Odseparować stelaż od dachu, zaokrąglić błotniki | Stelaż dachowy | 9 / 0 / 0 | 26 | 3696 | Otwarty |
| 12 | Sprzęt otwarty A | Sprawdzić boczny obrys i skalę kół w galerii | — | — | — | — | ~ Rozdzielić gumę i metal, sprawdzić cień przy ziemi | Otwarta forma na kołach | 9 / 0 / 0 | 15 | 3024 | Otwarty |
| 13 | M151 · otwarty | Zweryfikować profil maski, stopnie i wysokość ramy | — | ~ Zachować otwarte boki, poprawić ramę i przejrzystość szyby | ? Potwierdzić wariant bez pokrycia | ~ Dodać kierowcę, dopasować dłonie i pozycję do siedzenia | ~ Stonować pomarańczową tapicerkę, wydzielić maskę | Siedzenia, kierownica, deska i lustra | 9 / 0 / 0 | 26 | 7036 | Otwarty |
| 14 | M35 · transport | Porównać profil kabiny, maskę i rozstaw burt z wzorcem | + Drzwi z grubością i zawiasami, tylna burta | + Otwory drzwi i okien, słupki, zastąpić kryjący gradient | ~ Zachować szwy, dodać brzeg, tylny płat i wiązania | + Podłoga, deska, kierownica, siedzenia i kierowca | ~ Osobna maska i burty, dopasować zabrudzenia po zmianie siatki | Próby M i K · lakier, guma, szkło, szwy, kurz | 9 / 0 / 0 | 32 | 9384 | Otwarty |
| 15 | M35 · C2 | Sprawdzić styki kabiny i wysokiej zabudowy oraz profil maski | + Kabina i dostęp do zabudowy | + Otwory kabiny, sprawdzić okna zabudowy | — | + Kierowca i wnętrze widoczne z wejścia | ~ Poprawić jasne chlapacze i styki nadstawki z dachem | Zabudowa z nadstawką | 9 / 0 / 0 | 35 | 9408 | Otwarty |
| 16 | M35 · serwis | Porównać boczne wnęki i linię zabudowy z 15 | + Kabina, wejście i klapy boczne według wzorca | + Okna kabiny i wnęki w obudowie | — | + Kierowca, fotele i widoczny próg modułu | ~ Oddzielić maskę i błotniki, poprawić chlapacze i boczne panele | Moduł z zaznaczonym panelem | 9 / 0 / 0 | 34 | 9664 | Otwarty |
| 17 | Sprzęt otwarty B | Sprawdzić sylwetkę po skosie i widoczność z góry | — | — | — | — | ~ Ujednolicić cieniowanie krawędzi, sprawdzić kontakt opon z podłożem | Otwarta forma bez kabiny | 9 / 0 / 0 | 14 | 2960 | Otwarty |
| 18 | Sprzęt otwarty C | Zweryfikować zarys podstawy i widoczne z boku prześwity | — | — | — | ? Zweryfikować widoczność obsady w grze | ~ Stonować kolor siedzisk i sprawdzić cień pod bryłą | Widoczne siedziska | 9 / 0 / 0 | 17 | 3496 | Otwarty |

## Śmigłowce

| Nr | Model z galerii | Wierność wyglądu · porównać | Drzwi i dostęp | Otwory i szyby | Plandeki | Wnętrze i obsada | Bryła, materiały i detale | Już jest / wykonano | Klipy pełny / L1 / L2 | Powierzchnie | Trójkąty | Odbiór |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 19 | Mi-24D · dwie kabiny | Kadłub 17,51 m, wysoka burta, nowy profil nosa i ogona | Podział boczny, drzwi nieruchome | Dwie osłony z górnymi szybami, po cztery małe okna | — | Fotele i dwie statyczne sylwetki | Wyloty, podwozie, kamuflaż, oznaczenia i osmalenie | [Porównanie](baselines/graphics/mi24-19-body.webp) | 18 / 0 / 0 | 29 | 12728 | Wygląd zaakceptowany |
| 20 | Mi-8T · transport nieuzbrojony | Obły nos, wysoko osadzona belka, zaokrąglony tył | Nieruchome drzwi boczne, obrys i linia styku dwóch tylnych skrzydeł, stopnie | Dwa rzędy szyb kokpitu i po sześć okrągłych okien | — | Dwaj piloci, fotele, ławki | Wyrównana burta, podwozie, zbiorniki, oznaczenia, osad i przetarcia | [Oznaczenia i drzwi](baselines/graphics/mi8-gwiazda.webp) | 14 / 14 / 14 | 14 | 11170 | Wygląd zaakceptowany |
| 21 | Mi-8T · sanitarny | Wspólne obłe poszycie z 20, rampa dopasowana do krzywizny | Szeroka, płaska rampa otwierana przy załadunku, nieruchome drzwi boczne | Oszklenie dziobu i po sześć okien na burtę | — | Piloci, dwa poziomy noszy, ławka i wyposażenie sanitarne | Szarozielona farba, krzyże, kurz i osad | [Ujęcia z Godota](baselines/graphics/mi8-drzwi-rampa.webp) | 14 / 14 / 14 | 26 | 12052 | Wygląd zaakceptowany |
| 22 | AH-1S Cobra | Wąski kadłub, metalowy wydech i skośny statecznik z obłą nasadą | Ramy stałe, klamki i zawiasy | Zagłębione szyby z zaokrąglonymi narożnikami | — | Załoga, fotele i osłony tablic | Oliwkowa farba, numer 22783, oznaczenia, stal, osad i kurz | [Ogon i wydech](baselines/graphics/ah1s-22-ogon-silnik.webp) | 18 / 18 / 18 | 32 | 12836 | Do oceny wyglądu |
| 23 | CH-47C · transport | Dwuwirnikowa sylwetka, wyższy pylon z tyłu, obły dziób i boczne zbiorniki | Pracująca tylna rampa, obrys bocznych drzwi ze stopniem | Dzielone szyby czołowe i po pięć okrągłych okien | — | Piloci, podłoga i ławki w ładowni | Oliwkowa farba, napisy, nity, osmalenie i kurz | [Porównanie](baselines/graphics/ch47c-23-przed-po.webp) | 14 / 14 / 14 | 18 | 12600 | Wygląd zaakceptowany |
| 24 | OH-58A Kiowa · rozpoznawczy | Obły dziób, osłona silnika z dwoma wylotami, odsłonięty maszt, prosta belka i statecznik poziomy o rozpiętości 1,96 m | Obrys czterech drzwi i klamki | Panoramiczna szyba, dolne szyby policzkowe i cztery okna boczne | — | Pilot i obserwator, fotele i tylna ławka | Oliwkowa farba, numer 16827, kurz, osad przy wydechu i przetarcia płóz | [Cały model](baselines/graphics/oh58a-24-przed-po.webp) · [Korekta dziobu](baselines/graphics/oh58a-24-dziob.webp) · [Profil osłony i belki](baselines/graphics/oh58a-24-profil-silnik-ogon.webp) · [Maszt na zdjęciu i w modelu](baselines/graphics/oh58a-24-maszt-proporcje.webp) | 14 / 14 / 14 | 24 | 10776 | Do oceny wyglądu |
| 25 | UH-60 · transport | Ocenić belkę po korekcie, tylne podwozie i kolor w plenerze | ~ Sprawdzić wysiadanie i drzwi kokpitu | ~ Kontrola szkła w locie | — | ~ Piloci i kokpit | ~ Ocenić malowanie i osad na mapie | [Podwozie i kabina](baselines/graphics/uh60-25-cabin.webp) · [45b60d8 i f3f540f · drzwi, otwory, stopień i siedzenia](baselines/graphics/uh60-25-doors.webp) · [Dziób i szyby](baselines/graphics/uh60-25-nose.webp) · [27ad0cd · profil i dach](baselines/graphics/uh60-25-roof.webp) · [Belka](baselines/graphics/uh60-25-boom.webp) · [ea80d1d · klin](baselines/graphics/uh60-25-taper.webp) · [Ogon, wirnik i goleń](baselines/graphics/uh60-25-tail.webp) · [4b5d253 · zaakceptowane malowanie i zużycie](baselines/graphics/uh60-25-paint.webp) | 17 / 17 / 17 | 22 | 9860 | Otwarty |
| 26 | UH-60 · C2 | Kadłub i podwozie jak w 25, kopułka na nosie oraz dodatkowe osłony i anteny | Przesuwne drzwi przedziału, podziały drzwi kokpitu | Przeszklenie i wnęki z 25 | — | Fotele i konsola w przedziale C2 | Oliwkowoszara farba, numer 22381, przetarcia i kurz | [Ujęcia](baselines/graphics/uh60-26-c2.webp) | 14 / 14 / 14 | 24 | 10084 | Otwarty |
| 27 | UH-60 · sanitarny | Zaokrąglona bryła z 25 i 26, wysięgniki po obu stronach | Przesuwne drzwi przedziału, krzyże poruszają się razem z nimi | Oszklenie i wnęki ze wspólnej kabiny | — | Mocowania i nosze na dwóch poziomach, torby | Czerwone krzyże na nosie, dachu i drzwiach, przetarcia i kurz | [Przedział i wysięgniki](baselines/graphics/uh60-27-med.webp) | 14 / 14 / 14 | 25 | 10260 | Otwarty |

## 4.9 · macierz jakości wizualnej

[Pełne kryteria i sześć ujęć porównawczych](DETAL-FLOTY.md). **P** proponowany priorytet, **?** ocenić, **—** brak pokrycia tekstylnego lub kabiny w tej konfiguracji, **M** materiał lub kurz już wypróbowany na 14, do ponownej oceny. Po sprawdzeniu wpisz wynik i commit. T oznacza próbę do oceny, a ~ częściowe wykonanie. Dla 08 podano bieżącą geometrię bez opcjonalnego znaku. Żadne P nie oznacza odbioru.

D01 obrys · D02 podziały · D03 koła i podłoże · D04 lampy · D05 osprzęt · D06 tkaniny · D07 szkło · [D08 kolor i malowanie · D09 oznaczenia · D10 zużycie według typu pojazdu](DETAL-FLOTY.md#wykończenie-każdego-pojazdu) · D11 cień · D12 ruch i RTS.

| Nr | D01 | D02 | D03 | D04 | D05 | D06 | D07 | D08 | D09 | D10 | D11 | D12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 01 | T | T | T | T | T | — | ? | T | T | T | T | ? |
| 02 | T | T | T | T | T | — | ? | T | T | T | T | ? |
| 03 | ? | P | P | ? | ? | — | ? | ? | ? | ? | ? | ? |
| 04 | ? | ? | P | ? | ? | P | ? | ? | ? | ? | ? | ? |
| 05 | P | ? | ? | ? | ? | P | ? | ? | ? | ? | ? | ? |
| 06 | ? | P | ? | ? | ? | — | P | ? | ? | ? | ? | ? |
| 07 | ? | P | ? | ? | P | — | ? | ? | ? | ? | ? | ? |
| 08 | T | ~ | T | ~ | ~ | T | T | T | ~ | T | ? | ? |
| 09 | P | ? | ? | ? | P | ? | ? | ? | ? | ? | ? | ? |
| 10 | ? | ? | ? | ? | ? | — | P | ? | P | ? | ? | ? |
| 11 | P | ? | ? | ? | P | ? | ? | ? | ? | ? | ? | ? |
| 12 | ? | ? | P | ? | ? | — | — | ? | ? | ? | P | ? |
| 13 | ? | ? | ? | ? | ? | ? | P | P | ? | ? | ? | ? |
| 14 | ? | ? | ? | ? | ? | P | P | M | ? | M | ? | ? |
| 15 | ? | P | P | ? | ? | — | ? | ? | ? | ? | ? | ? |
| 16 | ? | ? | P | ? | P | — | ? | ? | ? | ? | ? | ? |
| 17 | ? | ? | P | ? | ? | — | — | ? | ? | ? | P | ? |
| 18 | ? | ? | P | ? | ? | — | — | P | ? | ? | ? | ? |
| 19 | T | ~ | T | ? | ~ | — | T | T | T | T | T | ~ |
| 20 | T | ~ | T | ? | ~ | — | T | T | T | T | T | ~ |
| 21 | T | T | T | ? | ~ | — | T | T | T | T | T | ~ |
| 22 | T | T | T | ? | T | — | T | T | T | T | T | ~ |
| 23 | ? | P | ? | ? | ? | — | P | ? | ? | ? | ? | ? |
| 24 | T | T | T | ? | T | — | T | T | T | T | T | ~ |
| 25 | T | T | T | ? | ~ | — | T | T | T | T | ? | ~ |
| 26 | T | T | T | ? | T | — | T | T | T | T | ? | ~ |
| 27 | T | T | T | ? | T | — | T | T | T | T | ? | ~ |

## Jak odtworzyć pomiar

Po imporcie w Godocie utwórz jedną instancję każdego pełnego GLB. Dla wszystkich węzłów `MeshInstance3D` z siatką zsumuj `mesh.get_surface_count()` i `mesh.get_faces().size() / 3`, tak jak w `godot/tests/truck_finish.gd`. Liczymy każde wystąpienie siatki. Kolumny opisują model przed zmianami. Rzeczywistą liczbę wywołań rysowania mierzymy osobno podczas gry.

Audyt `assets/tools/qc_audit.py` przeszedł dla 50 z 50 zasobów, w tym 27 z tej tabeli. Kontrola plików nie ocenia wyglądu. Szczególnej uwagi wymagają pozycje 01–04 z 216–229 powierzchniami. Przed dodaniem detali sprawdź, które powtarzalne elementy da się scalić bez utraty ruchu.

## Co zapisać przy odbiorze modelu

- Porównanie w tych samych kadrach w słońcu, cieniu i z kamery RTS. Dla kabin także widok przez szybę i test otwarcia drzwi w podglądzie.
- Krótki przejazd lub przelot oraz zmiana odległości kamery. Sprawdź kontakt z podłożem, stabilność detali, przenikanie części i widoczność obsady.
- Wynik po zmianie dla geometrii, powierzchni i tekstur. Dołącz pomiar grupy z punktu 4.8 albo oznacz brak pomiaru GPU. Zapisz ocenę wizualną oddzielnie.
