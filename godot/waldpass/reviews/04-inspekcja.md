# Iteracja IV — inspekcja na wysokości oczu

## Ocena ujęć przed dopracowaniem

Kadry z poziomu ulicy pokazały trzy problemy mniej widoczne z kamery RTS. Tynk miał duże, pikselowe plamy. Elewacje i dachy sąsiednich domów powtarzały ten sam rytm. Nawierzchnie były jednorodne, a plac, pole i obrzeże lasu miały niewiele śladów użytkowania. Z bliska pozostawały też widoczne uproszczone krawędzie modelu wysokości.

## Wykonane poprawki

Tynk i drewno elewacji korzystają z dwóch sprawdzonych zestawów PBR CC0. Ich skala jest podana w metrach niezależnie od UV starych atlasów. Siedem budynków dostało indywidualne warianty materiałów, dachów albo wieku, a zajazd, sklep, skład i część domów także skromne szyldy. Dom przy lipie ma dach czterospadowy, a sąsiedni dom drogomistrza drewnianą partię piętra, inny dach i front bez balkonu. Miejsca napraw asfaltu dopasowano do istniejącej osi. Niskie murki i pniaki przy lesie pochodzą z przepisów Kuźni. Dodano samotne drzewo w osadzie, kępy przy oczku i stonowano refleks światła.

Tryb spaceru w Godocie używa kapsuły o średnicy 0,56 m, kamery na wysokości oczu 1,68 m oraz fizycznych kolizji z terenem i przeszkodami. Kadry Before/After obejmują m.in. wejście zajazdu, plac przy kościele, dojazd do magazynu i leśne oczko. Porównania, pełny spis kadrów posesji i pliki pomiarowe są w katalogu IV pakietu.

## Źródła i Kuźnia

Kierunek cech zabudowy wywodzi się z udokumentowanych obejść Kramsach, a zróżnicowanie nawierzchni z ciągów dojazdowych widocznych w ortofotografii Tyrolu. [Rejestr licencji](../materials/README.md) zawiera adresy, autorów i sumy plików. Recepty fasad, pniaków i murków rozwinięto w WWIII z użyciem istniejących generatorów Kuźni. Użyty checkout Skills zachował wersję bazową.

## Kontrola i granice odbioru

Audyt bada fizyczne drogi dojścia i kapsułę inspekcyjną. Dostęp do wnętrz, otwieranie bram, manewry pojazdów w obrębie posesji i wpływ podłoża na walkę pozostają zadaniami docelowego klienta gry. Na niektórych stokach nadal widać uproszczenia siatki gruntu i nagłe przejścia przy drogach. Powtarzalność drzew na dalekim planie oraz wygląd rumowisk na poziomie człowieka wymagają dalszej pracy, podobnie jak ścisłe historyczne datowanie rekwizytów i infrastruktury. Wydajność gry z jednostkami i AI wymaga próby na docelowym GPU.

W kontrolnym spacerze zapisano 43 kadry na wysokości oczu. Obejmują 32 posesje, siedem ulic i cztery punkty krajobrazu. Dodatkowy komplet dziewięciu kadrów obejmuje widok całej mapy, RTS, maksymalne zbliżenie i główne obszary. Po przejrzeniu ujęć wybrane składy drewna dopasowano do płaszczyzny gruntu i ułożono drabiny obok budynków. Powtórzono związane z tym cztery ujęcia.

Natywny audyt obejmuje dziewięć punktów, 20 połączeń, 5411 próbek korytarzy AW-17, 32 podejścia i fizyczne kontakty kapsuły: podparcie na terenie oraz zatrzymanie na ścianie. AW-17 zaliczył 4/4, testy wypieku 8/8, a pełna regresja symulacji i smoke testy przeszły. Khronos sprawdził 71 plików GLB z wynikiem 0 błędów i 0 ostrzeżeń. Odtworzenie wypieku w oddzielnym katalogu oraz ponowny eksport dwóch ostatnich zmienionych fasad dały identyczne dane sceny i zgodność 87 plików binarnych.

**Uwaga z kontroli dojazdów.** Pozytywny wynik próbek przy wejściach i na sieci AW-17 nie potwierdza pełnej przejezdności lokalnych dróg. Osobny pomiar spadku między węzłami lokalnych osi ujawnił ostrą skarpę na Riedweg (240%) i odcinki powyżej 60% na Forstzufahrt oraz Bachlerhofzufahrt. Te łączniki wymagają przeprojektowania przed odbiorem pojazdów. W raporcie JSON zapisano wartości wszystkich siedmiu ulic. Przejezdność tras kanonicznych była kontrolowana osobno.

**Wydajność.** Próba w rozdzielczości 1280 × 800 na programowym Mesa llvmpipe zanotowała średnio 615 ms na klatkę RTS, 702 ms dla wioski i 810 ms dla lasu. Zbliżenie do placu dało 334 ms. Wynik spaceru w 960 × 600 to mediana 1,68 s z próbek po zmianie punktu kamery. W części pomiaru jednocześnie trwał wypiek. Pomiary pokazują koszt podglądu w tej instancji, a odbiór wydajności wymaga GPU.
