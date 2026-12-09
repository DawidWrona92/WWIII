# Iteracja III — audyt sceny Waldpass

## Odbiór techniczny

| Kontrola | Wynik |
|---|---|
| Kontrakt `waldpass.json` | 4/4 testy AW-17. Zachowane granice 3200 × 2000 m, dziewięć punktów, czternaście tras, sektory i cele obu trybów. |
| Regresja symulacji | `npm test` oraz `npm run test:smoke` przeszły. |
| Dane i licencje | 6/6 testów wypieku. Dane zgodne bitowo z SHA-256 kontraktu, PNG wysokości odwzorowuje siatkę sceny, obrysy budynków są rozłączne, wszystkie tekstury CC0 mają zgodne sumy. |
| Import modeli | 63/63 modele GLB zweryfikowane walidatorem Khronos, bez błędów i ostrzeżeń. Godot 4.6.3 wczytał wszystkie modele sceny. |
| Geometria gruntu i przejezdność | 2071 próbek osi tras oraz 3340 próbek bocznych korytarzy pojazdów bez blokady. Maksymalna różnica wysokości sektora 0,0037 m. Maksymalne spadki osi 18,94% na drogach, 18,90% na szutrze i 57,50% na szlakach pieszych. |
| Połączenia i przeszkody | 20 wymaganych połączeń baz z sektorami lub celami. Grań pozostaje wyłączona dla pojazdów. Próbki lądowisk przeszły test wysokości i drożności. Wszystkie 32 budynki mają kolizję. Próba poziomego promienia w zabudowie wykryła przeszkodę. |

Audyt natywny opisuje fizyczną geometrię sceny i przejścia po grafie obowiązującego kontraktu. Spadki i drożność mierzono w punktach wypieku. Lądowiska sprawdzano w siatce 3 × 3 w polu 36 × 36 m wokół punktu. Wymiary minimalnego lądowiska dla poszczególnych modeli śmigłowców wymagają uzgodnienia z frontendem. Przejścia swobodne poza grafem i nawigacja we wnętrzach nie zostały odebrane.

## Odbiór artystyczny i integracja

Zestaw kadrów obejmuje całą mapę, perspektywę RTS, wieś, grań, magazyn i las. Wydzielone płaty lasu, nieregularne żleby, pola nad drogą, podwórza i magazyn wschodni umożliwiają rozpoznanie regionów z kamery gry. W bliskim widoku wciąż widać uproszczenia elewacji, poboczy, przeszkód i poszycia lasu. Sylwetki części gatunków są przybliżone na bazie botanicznych odmian Kuźni. Zakres weryfikacji historycznej i licencyjnej jest w [rejestrze materiałów](materials/README.md).

Gotowy projekt Godota zawiera teren, podgląd z kamerą, markery kontraktu, kolizje i trasowanie po grafie. Nie ma jeszcze przyłączenia do sesji z jednostkami i AI. Dalszy odbiór obejmuje dopracowanie artystyczne, weryfikację oznakowania i infrastruktury z epoki, nawigację i interakcje wewnątrz budynków oraz sprawdzenie współdziałania osłon i LOS po podłączeniu klienta gry. Geometria sceny pozostaje oddzielona od referencyjnej logiki widoczności WWIII.

## Wydajność

Scena ma 160 kafli gruntu 200 × 200 m, 32 budynki i 14 198 instancji środowiska. Wykorzystuje grupowanie MultiMesh, odrzucanie poza kadrem i osobne reprezentacje drzew bliskich i dalekich. W dalekich kaflach roślinność korzysta z atlasowych impostorów bez cieni. Pomiar programowym Mesa llvmpipe informuje o zachowaniu podglądu w tej instancji. Próg wydajności na sprzęcie docelowym z aktywnymi jednostkami pozostaje do sprawdzenia.

Pomiar OpenGL Compatibility, 1280 × 800. Trzy klatki rozgrzewki i sześć mierzonych na widok. Po skróceniu zasięgu pełnej geometrii drzew z 162 do 106 m liczba rysowanych prymitywów w kadrze południowego lasu spadła z 44,67 mln do 1,08 mln. Czas klatki na rendererze programowym pozostaje powyżej docelowego dla gry.

| Kadr | Średnia klatka | Wywołania rysowania | Prymitywy |
|---|---:|---:|---:|
| Widok z góry | 1539 ms | 3983 | 1051926 |
| Kamera RTS | 590 ms | 4705 | 478232 |
| Centralna wioska | 545 ms | 5368 | 874506 |
| Północna grań | 497 ms | 460 | 651172 |
| Magazyn wschodni | 484 ms | 3500 | 626410 |
| Las południowy | 821 ms | 1294 | 1081062 |

## Odtworzenie wypieku

Czysty wypiek do osobnego katalogu z czterema procesami budynków zakończył się w 166,8 s. Wszystkie 63 modele, dziewięć map, maska terenu i siatka wysokości miały zgodne SHA-256. Manifest opublikowanego pakietu pochodzi z czystego wypieku. Dane manifestu są identyczne z wypiekiem iteracyjnym.
