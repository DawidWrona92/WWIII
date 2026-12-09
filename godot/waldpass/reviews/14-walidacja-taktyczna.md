# Iteracja IV — walidacja taktyczna Waldpass

## Zakres zmian

22 pasy siedlisk obejmują 4690 nowych instancji roślinności. Dwadzieścia rekwizytów uzupełnia osłony w miejscach, które uzasadnia topografia lub gospodarka. Stanowiska sadu Oberhof i miedzy Sattelwald używają tych samych współczynników, co istniejący las Waldpass. Odsłonięty skraj Riedweg przejął profil terenu otwartego. Plac drewna używa istniejącego profilu przemysłowego dla użytkowanego placu. Źródła modeli, miejsc i kandydatów znajdują się w `source/tactical*.py` i `source/tactical.json`.

Siedem nowych połączeń ma 3359 m osi w kontrakcie i cztery stanowiska pośrednie. Punkty wysokościowe dla ruchu w symulatorze pochodzą z gotowej siatki Godota, zaokrąglonej do metra. Pierwotne najkrótsze odległości do wszystkich stanowisk pozostają identyczne dla obu frakcji oraz ruchu pieszego i pojazdów. Zachowano wszystkie pięć sektorów Conquer i pięć celów Extraction.

## Kontrola fizyki i mapy

- Audyt Godota obejmuje 2 876 prób osi, 3 746 prób krawędzi tras samochodowych, 337 prób na 35 dojściach, 13 stanowisk, lądowiska, platformy i mostek. Poza granicą gry promienie nie wykryły kolizji.
- 20 prób w wysokiej roślinności wykazało ukrycie na wysokości 0,9 m bez przeszkody fizycznej. Promienie odróżniły betonową osłonę pełną od częściowej osłony ze zwalonego drewna.
- Odczytane kąty bocznych wlotów wobec drogi głównej wynoszą 78–89°. Najwyższe odchylenia wysokości stanowisk od kontraktu są poniżej 0,025 m.
- Siatka kontrolna zawiera 160 pól po 200 × 200 m. 147 pól sklasyfikowano jako zróżnicowane, 11 jako otwarte, a dwa wskazano do dalszej oceny osłon przy drodze. Siatka nie uczestniczy w generatorze obiektów.
- Czternaście plansz w pakiecie zawiera mapę fizycznych osłon, roślinności, przeszkód, podłoża, spadków, ruchu, przybliżonej widoczności i zmian. Widoczność rastrowa wykorzystuje cztery punkty odniesienia i 8-metrowe próbkowanie. To pomoc do przeglądu geometrii. Przejezdność rastra jest filtrem rzeźby i przeszkód, a przejezdność tras sprawdzono w silniku.

## Symulacja i wydajność

Scenariusze doprowadziły piesze jednostki USA i VDV na stanowiska alternatywne po zwykłym starcie i po zamianie stron. Rozkaz pojazdu dla stanowiska pieszego został odrzucony. Pojazdy obu frakcji dotarły do placu drewna w Extraction. Osobne próby sprawdziły zasłonięcie linii widzenia między stanowiskami, odległość wykrycia w lesie i fizyczne trafienia promienia w Godocie.

W rozgrywkach kompanii z ziarnem 42 i profilami airmobile / mechanized wyniki oraz czasy pokryły się z poprzednią mapą. Conquer zakończył się wynikiem 214–0 i 72–0 dla USA odpowiednio przed i po zamianie startów. Extraction zakończył się 2–3 i 1–3 dla VDV. Wyniki jednego ziarna odtwarzają istniejącą asymetrię. Pełne przebiegi i dane o wykonanych rozkazach są w `odbior/symulacja`. Webowe podglądy 2D i greybox rysują nowe trasy po tych samych punktach pośrednich, które odczytuje silnik.

Profil wydajności w 1152 × 720 jest dołączony do kadrów. Przykładowo w parze zdjęć iteracji III liczba wywołań rysowania w kadrze RTS wyniosła 6501 przed zmianą i 6479 po zmianie. Silnik renderował na llvmpipe współdzieląc zasoby wykonawcze. Wymagana jest osobna próba na docelowej karcie przy jednostkach i pełnym HUD gry. Kuźnia nie wymagała modyfikacji biblioteki.

## Granice weryfikacji

Symulator testuje istniejące profile jednostek i operuje na stanowiskach. Przestrzenne obrysy pojedynczych traw i murków są w Godocie. Te dwie warstwy nie są jeszcze spięte przez klienta 3D z żywymi jednostkami. Lokalny model ugrzęźnięcia oraz interpretacja wody, błota i kolizji w ciągłym ruchu jednostek wymagają integracji. Nie zmieniano zatwierdzonych mnożników prędkości, wykrycia ani trafienia. Dwa pola ze skąpą osłoną przy drodze zaczynają się w punktach (1200, 1000) i (2400, 1000). Warto ocenić je w playteście z jednostkami w scenie.

Klawisz **G** pokazuje podłoże z kamery RTS, a w spacerze **F** odczyt podłoża, ukrycia oraz typu osłony przed kamerą.
