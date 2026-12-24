# Etap 4 · jakość modeli w zbliżeniu i w grze

[Plan grafiki](PLAN-GRAFIKI.md) · [Audyt 27 modeli](FLOTA-ETAP-4.md)

Punktem odniesienia jest sześć kadrów WARNO przekazanych przez Dawida. Poniżej są wyłącznie rendery WWIII z Godota 4.6.3, pierwotna baza z `654ccb7`, kolejne wersje opisano przy wynikach. Kierunki widoku są zbliżone. Różne projekcje, tła i oświetlenie wykluczają porównanie jasności piksel po pikselu. Kadry pokazują oczekiwany poziom wykończenia. Historyczny wygląd wariantów wymaga źródeł z epoki.

## Wykończenie każdego pojazdu

Dla każdego nowego lub poprawianego modelu i jego wariantów uwzględnij D08–D10 przed odbiorem. Zachowaj zdjęcia porównawcze w tym samym świetle i zapisz wynik w tabeli floty.

- **D08 · Kolor, malowanie i materiały.** Sprawdź epokę, frakcję i wariant. Dobierz jednolite malowanie albo kamuflaż do referencji. Rozdziel połysk farby, gumy, szkła, metalu i tkanin. Oceń model w słońcu, cieniu i z kamery RTS.
- **D09 · Oznaczenia.** Sprawdź numery, napisy, symbole i ich właściwe umiejscowienie. Odróżnij elementy potwierdzone od fikcyjnych. Przy braku podstaw do znaku konkretnej jednostki pomiń go. Sprawdź kierunek liter po obu stronach, ruch drzwi i stabilność przy oddalaniu.
- **D10 · Śmigłowce.** Prowadź osad od wylotów ku tyłowi. Pył wzbijany przy lądowaniu osiada na spodzie i podwoziu. Skup otarcia przy stopniach, prowadnicach i uchwytach. Pozostaw szyby i czytelne oznaczenia.
- **D10 · Pojazdy naziemne.** Dopasuj rozbryzgi za kołami lub gąsienicami do wysokości nadkoli, błotników i burt. Dodaj kurz na progach i tyle, mokre błoto w zagłębieniach oraz przetarcia na stopniach i uchwytach. Intensywność dobierz do nawierzchni i pogody.

Przy każdym modelu oceń koszt tekstur, materiałów i geometrii. Używaj wspólnych zasobów tam, gdzie zachowują charakter wariantu.

## 01 · BMD-1

![WWIII, model 01 z dwóch stron i od góry](baselines/graphics/flota-01.webp)

| Ujęcie | Co widać w WARNO | Co zmienić w WWIII |
|---|---|---|
| Skos z przodu | Światło rozdziela krawędzie, wnęki i zabrudzony dół. Koła są ciemne, ale zachowują szczegóły. | Białe koła przyciągają wzrok mocniej niż cała bryła. Sprawdzić przypisanie materiałów i kolorów wierzchołków. Rozdzielić matową gumę, metal i cień. |
| Z góry | Duże powierzchnie mają wyraźne podziały, lokalne cienie i drobny relief. | Zieleń zlewa się w płaskie pola. Zaznaczyć styki paneli, grubość krawędzi i zagłębienia. Sprawdzić, które pozostają widoczne w RTS. |
| Drugi bok | Kontrast przecieranych oznaczeń, kurzu i ciemnego podwozia nadaje skalę. | Dodać własne oznaczenia WWIII, różnice połysku i miejscowy osad. Przy oddaleniu cienkie wzory powinny łagodnie zanikać. |

**Pierwsza sesja** obejmuje wyłącznie kolor i cieniowanie kół. Baza ma 216 powierzchni i 13 344 trójkąty po zliczeniu instancji. Sprawdzić poprawę na obu bokach bez dokładania powierzchni i porównać drugi wariant 02.

## 08 · UAZ

![WWIII, model 08 po skosie, od przodu i od tyłu](baselines/graphics/flota-08.webp)

| Ujęcie | Co widać w WARNO | Co zmienić w WWIII |
|---|---|---|
| Skos | Miękki obrys płótna, zaokrąglone błotniki, nachylona rama, wyraźne drzwi i szczeliny. | Dach przypomina płytę, boki tworzą prostokąt. Wymodelować łuk płótna, przejście maski w błotniki, wnęki kół i osobne drzwi. Zweryfikować proporcje w jednolitym szarym materiale. |
| Przód | Przez dzieloną szybę widać siedzenia i kierownicę. Wycieraczki, obręcze lamp, kierunkowskazy i kratka czytelnie różnicują przód. | Turkusowa powierzchnia zasłania kabinę. Wykonać otwór, pochylić ramę, dodać wnętrze i dopiero potem ocenić szkło. Zmniejszyć jaskrawość lamp w dzień. |
| Tył | Małe okno w płótnie, napięte pasy, fałdy, zapasowe koło, chlapacze i zespolone lampy. | Szeroki pas szyby i płaski tył zmieniają sylwetkę. Rozrysować tylny płat z oknem i mocowaniami. Dodać zapas, podział klapy i akcenty świateł. |

**Pierwsza sesja** obejmuje obrys maski, błotników, ramy przedniej i dachu. Baza ma 23 powierzchnie i 3272 trójkąty. Sprawdzić profil i tył również na 09 i 11, zanim zmieni się wspólna receptura Kuźni. Miękki dach dotyczy wskazanego celu wizualnego 08. Dla pozostałych wariantów sprawdzić pokrycie osobno.

## Dodatkowe kategorie dla każdego wiersza floty

| Kod | Kategoria | Jak ocenić w jednej sesji |
|---|---|---|
| D01 | Obrys i zaokrąglenia | Obejrzeć szary model z boku, po skosie i z góry. Usunąć przypadkowe ostre naroża, zachować załamania charakterystyczne dla wariantu. |
| D02 | Podziały i głębokość | Sprawdzić szczeliny, grubość blach, zagłębienia i cień w stykach paneli przy bocznym świetle. |
| D03 | Koła i kontakt z gruntem | Sprawdzić obręcze, gumę, bieżnik, pasy gąsienic lub płozy. Wykluczyć białe dyski, lewitowanie i przenikanie na postoju oraz w ruchu. |
| D04 | Lampy i odblaski | Oddzielić klosz, otoczkę i barwę świateł. Obejrzeć przód i tył w słońcu i cieniu bez wypalonych plam. |
| D05 | Osprzęt zewnętrzny | Sprawdzić lustra, wycieraczki, uchwyty, zawiasy, stopnie i zapas tam, gdzie występują. Zachować z daleka tylko detale zmieniające obrys. |
| D06 | Tkanina i mocowania | Obejrzeć napięcie materiału, szwy, zagięcia przy narożach, pasy i tylne okno. Dla sztywnej zabudowy bez tkaniny wpisać „—”. |
| D07 | Szkło i głębia wnętrza | Sprawdzić uszczelki, słupki, krawędzie zabrudzeń, odbicia i widok przez dwie szyby. Potwierdzić czytelność wnętrza z obu stron. |
| D08 | Faktura i połysk | Obrócić światło. Odróżnić lakier, metal, gumę i płótno po odbiciu i mikrostrukturze przy zbliżonym kolorze. Sprawdzić skalę faktury. |
| D09 | Oznaczenia i typografia | Zaprojektować własne numery, tablice i symbole WWIII. Sprawdzić orientację na obu bokach, zużycie i brak migotania przy oddalaniu. |
| D10 | Zużycie zależne od miejsca | Rozdzielić pył u dołu, zacieki, przetarcia krawędzi i czystsze pola. Sprawdzić, czy wzór nie powtarza się na całej bryle. |
| D11 | Cień i osadzenie detalu | Obejrzeć styki, wnęki i spód w świetle bezpośrednim oraz w cieniu. Unikać czarnych obwódek i podwójnego przyciemnienia. |
| D12 | Czytelność w ruchu i RTS | Porównać zbliżenie, typowy widok gry i ciągłe oddalenie. Sprawdzić przeskoki LOD, znikanie wnętrza, migotanie i koszt grupy na dwóch ustawieniach. |

## Jak utrzymać koszt

W 27 pełnych GLB z bazy audytu sprawdzono pola `images`, `materials[].alphaMode` i `meshes[].primitives[].attributes.TEXCOORD_0`. Wszystkie mają zero obrazów, wyłącznie materiały OPAQUE i brak pierwszego zestawu UV. Modele 01 i 08 mają po 11 materiałów. Wynik dotyczy plików wejściowych. Godot może nadal nakładać własne tekstury, jak na 14.

Najpierw poprawić obrys i reakcję istniejących materiałów na światło. Geometrię przeznaczyć na części ruchome, otwory i elementy zmieniające sylwetkę. Drobne ślady i relief sprawdzić na wspólnej masce lub atlasie. Przed wypiekiem wybrać rzut lokalny albo przygotować UV. Porównać liczbę powierzchni, wywołań rysowania, pamięć i czas klatki z bazą. Koszt GPU pozostaje otwarty.

## 08 · pierwsza przebudowa i znak na drzwiach

**Przed zmianą po lewej, po zmianie po prawej.** Kadry studyjne Godota 4.6.3 przedstawiają model z ukosa, przód, tył, profil i oddalenie kontrolne. Ostatnie ujęcie przybliża skalę RTS. Kontrola podczas jazdy na mapie pozostaje otwarta.

![Porównanie UAZ-a przed przebudową i po niej](baselines/graphics/uaz-08-d01.webp)

W `091d7e6` i `97ec86a` przepis `assets/tools/uaz_body.py` przekształca rozwiązaną recepturę Kuźni dla standardowego `su_uaz`. Zachowano warianty 09 i 11 oraz parametryczne wypieki z własnymi wymiarami. Łuki błotników, maska i płócienny dach korzystają z przekrojów `loft`. Dodano pochyloną ramę, mniejsze tylne okno, pasy, stopnie, lusterka, wycieraczki i zapas. Obręcze i piasty wysunięto poza boki opon. W tej wersji linie drzwi i zawiasy były statyczne, a szyby kryjące.

### Opcjonalny wariant СА

![Z lewej bez oznaczenia, z prawej z oznaczeniem СА](baselines/graphics/uaz-08-sa.webp)

W `8bc6754` dodano własny rysunek wektorowy wzorowany na fotografii Dawida. Cyrylickie СА oznacza Armię Radziecką. [Katalog](../assets/asset-catalog.json) i [projekt jednostek](audits/AW-06_Unit_Design.md) wiążą pojazd z SU106. Zdjęcie i kadr WARNO pozwalają odtworzyć motyw, lecz nie potwierdzają tego malowania w 106. Dywizji WDW w 1985 r. Znak dostępny jest na lewych drzwiach po dodaniu `--uaz-sa` za separatorem `--` na poligonie lub w meczu. Domyślnie wyłączony. W kolejnej wersji znak przeniesiono na lewe skrzydło.

| Wariant | Powierzchnie | Trójkąty |
|---|---:|---:|
| Baza b19959a | 23 | 3272 |
| Nowa bryła | 24 | 5268 |
| Z oznaczeniem | 25 | 5270 |

GLB wzrósł z 288 144 do 539 956 bajtów. Dane wejściowe i wyjściowe dziewięciu animacji porównano bajtowo z bazą. Modele 09 i 11 zachowały swoje GLB, ich ujęcia z oznaczeniem włączonym i wyłączonym są identyczne. Audyt 50 zasobów, osadzenie 50 jednostek, testy materiałów 01, 02 i 14, 21 kontroli meczu i zgodność powtórki 213 klatek przeszły. Po dodaniu znaku powtórzono poligon i test meczu z flagą. Koszt GPU i przejścia do starszych LOD pozostają do sprawdzenia.

### Odtwarzanie

Wypiek jak w [instrukcji dla ciężarówki](GRAFIKA-WALDPASS.md), zamieniając `us_m35` na `su_uaz`. Gotowy GLB jest w repozytorium. Do porównania z bazą użyć tego samego skryptu i starego GLB z `b19959a` w oddzielnej kopii projektu.

```bash
godot --headless --path . --import
for mode in standard sa; do
  flag=""
  if [ "$mode" = sa ]; then flag="--uaz-sa"; fi
  godot --path . --rendering-method gl_compatibility --rendering-driver opengl3 \
    --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/uaz_views.gd \
    -- "/tmp/uaz-$mode" $flag
done
```

## 08 · otwierane przednie drzwi, przeszklenie i wnętrze

**Próba 4.3–4.5, D07.** W `d785c4b` i `1e697be` Kuźnia tworzy osobne węzły `door_front_l` i `door_front_r` z początkiem na linii zawiasów. Po otwarciu widać próg, podłogę, fotele dopasowane do punktów załogi, deskę, kierownicę i dźwignię zmiany biegów. Lusterka i opcjonalny znak СА są mocowane do drzwi. Znak domyślnie pozostaje wyłączony. Materiał `alpen_uaz_window` ma przezroczystość zapisaną w GLB. Tylne okienko w plandece ma otwór.

![Drzwi zamknięte, lewe skrzydło 46 stopni, oba 62 stopnie](baselines/graphics/uaz-08-doors.webp)

**Porównanie z wersją 4a8f1a4.** Po lewej poprzednia kabina, po prawej aktualna. Obie kolumny pokazują wariant z oznaczeniem w świetle studyjnym.

![Przeszklenie przed i po, przód, profil i oddalenie](baselines/graphics/uaz-08-windows.webp)

| Wersja bez znaku | Powierzchnie | Trójkąty |
|---|---:|---:|
| 4a8f1a4 | 24 | 5268 |
| Przednie drzwi i wnętrze | 29 | 6320 |

Znak dodaje jedną powierzchnię i dwa trójkąty. Dane dziewięciu klipów pozostały zgodne bajtowo. Dla 09 i 11 sześć ujęć na wariant dało identyczne obrazy z flagą i bez niej. Przeszły audyt 50 zasobów, osadzenie 50 jednostek, 21 kontroli meczu i powtórka 213 klatek. Pomiar GPU i zachowanie uproszczonych siatek w ruchu pozostają otwarte.

Po imporcie uruchom oba testy. Każdy sprawdza po sześć linii przechodzących przez każde skrzydło przy 0°, 31° i 62°, położenie zawiasu i materiał szyby. Wariant z oznaczeniem kontroluje także obrót znaku. Kadry odtwarza poprzednia procedura. Widoki 6–8 pokazują otwarcie drzwi.

```bash
godot --headless --path . -s godot/tests/uaz_doors.gd
godot --headless --path . -s godot/tests/uaz_doors.gd -- --uaz-sa
```

Otwarcie jest sterowane w podglądzie. Podczas meczu drzwi pozostają zamknięte. Osadzenie kierowcy, tylny rząd, osobne tylne drzwi i połączenie ruchu skrzydeł z wsiadaniem wymagają kolejnych sesji.

## 08 · wykończenie i zamknięcie prac

W `094d92b` dodano pył na progach, błoto przy kołach i na oponach, przetarcia na krawędziach oraz zróżnicowanie płótna. Zgodnie z decyzją Dawida zamykamy ten zakres. Kierowca, drugi rząd, tylne drzwi i automatyczne otwieranie przy wsiadaniu pozostają odłożone.

![UAZ, stan 4784198 po lewej i wykończenie po prawej](baselines/graphics/uaz-08-wear.webp)

Wypiek `.cache/venv/bin/python assets/tools/bake_uaz_wear.py` łączy materiał błota Kuźni, szum i rysy w jednej masce RGB 256 × 256 z mipmapami. Kolejny wypiek dał identyczny plik. Shader odczytuje maskę raz na fragment objętych materiałów. Pozycja lokalna z przesunięciem zawiasu utrzymuje ciągłość przy zamkniętych drzwiach. Na oponach użyto lokalnych współrzędnych koła. Wzór jest statyczny. Geometria bez zmian, 29 powierzchni i 6320 trójkątów bez znaku. Testy drzwi przeszły z oznaczeniem i bez. W 12 kadrach kontrolnych wariantów 09 i 11 uzyskano identyczne obrazy jak przed zmianą.

## 25 · Black Hawk, kabina i podwozie

Pierwsza próba D01, D03 i D07 obejmuje wyłącznie transportowy `us_uh60`. Baza `ee929f7` po lewej, wersja `65e7edf` po prawej. Zbliżenia pokazują nos, podział okien i bok kabiny. Dwa ostatnie kadry porównują profil i czytelność z oddalenia.

![Black Hawk w czterech kadrach przed i po](baselines/graphics/uh60-25-cabin.webp)

W `assets/tools/blackhawk_body.py` Kuźnia buduje osobny dach i dolną część kadłuba. Pomiędzy nimi znajdują się przezroczyste szyby, słupki i oparcia. Dodano obrysy drzwi, prowadnice i stopnie. Drzwi są nadal statyczne. Odłączono zdublowaną geometrię kół automatycznie dodawaną przez przepis osi. Zachowano węzły i dane ruchu. Podpory po obu stronach wyznaczono z odbitych punktów końcowych.

| Transportowy UH-60 | Baza | Po zmianie |
|---|---:|---:|
| Powierzchnie | 24 | 13 |
| Trójkąty | 9380 | 7636 |
| Klipy | 17 | 17 |

Dane ścieżek 17 klipów porównano bajtowo. Pliki GLB 26 i 27 pozostały bez zmian. Sześć z ośmiu kadrów tych wariantów było identycznych, w dwóch kadrach sanitarnych różnice dotyczyły pięciu i jednego piksela. Test materiałów i geometrii, audyt 50 zasobów, osadzenie 50 jednostek, 21 kontroli meczu i zgodność 213 klatek powtórki przeszły. Pomiar kosztu GPU i kontrola animacji w locie pozostają otwarte.

Po imporcie uruchom poniższe polecenia. Ostatnie wymaga ekranu. Do porównań obu modeli używamy wspólnego oświetlenia z `godot/tests/vehicle_studio.gd`.

```bash
godot --headless --path . -s godot/tests/blackhawk_finish.gd
godot --path . --rendering-method gl_compatibility --rendering-driver opengl3 \
  --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/blackhawk_views.gd -- /tmp/uh60
```

## 25 · Black Hawk transportowy — drzwi i przedział pasażerski

![Od lewej u góry kolejno zamknięte, w połowie ruchu, otwarte po stronie wejścia i otwarte obustronnie](baselines/graphics/uh60-25-doors.webp)

W meczu podczas wsiadania otwiera się skrzydło po stronie wejścia. Najpierw odsuwa się od ramy, potem przesuwa ku tyłowi. Pełny ruch trwa 0,85 s czasu gry. Pauza zatrzymuje ruch. Koniec lub anulowanie wsiadania odwraca go z bieżącego położenia. Oba skrzydła otwieramy razem w studiu do kontroli prześwitu. Wysiadanie pozostaje bez animacji drzwi.

W Kuźni obniżyliśmy podłogę, wycięliśmy dwa wejścia i dodaliśmy stopnie. Dwa rzędy po trzy siedzenia zostawiają przejście środkiem. Liczba siedzeń jest umowna. Pojemność i czas załadunku w symulacji pozostały bez zmian. Kolejna sesja obejmie pilotów i kokpit.

| Model 25 | Powierzchnie | Trójkąty |
|---|---:|---:|
| Przed przebudową | 24 | 9380 |
| Po zmianie kabiny i podwozia | 13 | 7636 |
| Po dodaniu drzwi i siedzeń | 20 | 8856 |

Zachowano dane 17 klipów. Skrypt CabinDoor steruje ruchem osobno. Pliki modeli 26 i 27 pozostały bez zmian. Kadry powstały na llvmpipe. Koszt GPU wymaga pomiaru na sprzęcie docelowym.

**Kontrola zmian 45b60d8 i f3f540f.** Test widoku jednostki sprawdza zamknięcie i prześwit obu wejść na dwóch wysokościach, pauzę, anulowanie, pozycję drugiego skrzydła i powrót. Kuźnia 50/50, Poligon bez błędów audytu, autotest meczu zaliczony, powtórka zgodna przez 213 klatek. Poniższe polecenie studia zapisuje też 60 klatek do filmu 24 kl./s.

```bash
godot --headless --path . -s godot/tests/blackhawk_doors.gd
godot --path . --rendering-method gl_compatibility --rendering-driver opengl3 \
  --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/blackhawk_views.gd -- /tmp/uh60 --motion
```

## 25 · Black Hawk transportowy — profil dziobu, szyby i kolor

![Po lewej poprzednia wersja, po prawej zmiany w Godocie. Te same kamery i światło.](baselines/graphics/uh60-25-nose.webp)

Z czterech zdjęć Dawida przyjęliśmy jako wskazówki krótszy, zaokrąglony nos, wysokie szyby czołowe i ciemne, słabo nasycone poszycie. Odcień grafitowy RGB (94, 95, 95) to dobór wizualny do oświetlenia gry. Historyczny wzornik farby pozostaje niezweryfikowany.

Generator Kuźni w `blackhawk_body.py` łączy nos z ramami okien. W kokpicie są trzy szyby przednie oraz po dwie boczne, dolne i dachowe. Każda ma własną uszczelkę. Zmniejszyliśmy połysk deski i podłogi widocznych przez szkło. Warianty 26 i 27 pozostały bez zmian.

Model 25 ma 9208 trójkątów (+352), nadal 20 powierzchni i te same dane 17 animacji. Test `blackhawk_finish.gd` sprawdza dziewięć stref szkła i matowe poszycie. Test drzwi, audyt Kuźni 50/50, Poligon i autotest meczu przeszły. Polecenie studia z poprzedniej sekcji zapisuje też ujęcia `nose`, `profile` i `head`. Do oceny pozostają kolor na mapie i widoczność przyszłej załogi.

## 25 · Black Hawk transportowy — korekta profilu i dachu

![Po lewej a4dcd06, po prawej 27ad0cd. Profil, widok dachu i zbliżenie nosa w tym samym świetle.](baselines/graphics/uh60-25-roof.webp)

Na bocznej ilustracji Alexander’s Artwork od Dawida odcinek od czubka nosa do dolnej krawędzi ramy szyby środkowej zajmuje około 15% odległości od czubka do osi głównego wirnika. W modelu było to 10%. Po wydłużeniu nosa o 14 cm i przesunięciu podstawy ramy o 13 cm w stronę kabiny uzyskaliśmy 15%. To szacunek wizualny z profilu. W studiu Godota ujęcia `silhouette` i `roof` pozwalają powtórzyć porównanie.

Wprowadziliśmy wznoszącą się osłonę nad kabiną, krótsze boczne obudowy z zagłębionymi wlotami, tylnymi osłonami i podziałami oraz detale przy podstawie masztu. Do kontroli skali wykorzystaliśmy [zestawienie dla UH-60M](https://en.wikipedia.org/wiki/Sikorsky_UH-60_Black_Hawk#Specifications_\(UH-60M\)). Średnica wirnika 16,36 m odpowiada modelowi. Długość z wirnikami wynosi w zestawieniu 19,76 m, a obwiednia eksportu ma 19,86 m. Dane późniejszej wersji nie potwierdzają szczegółów maszyny z 1985 r.

Po uproszczeniu siatki kół, oparć, drobnych prętów i przekrojów ogona model ma 9352 trójkąty (+144) i 20 powierzchni. Dane 17 klipów pozostały identyczne. Test importu i drzwi, audyt Kuźni 50/50, Poligon i autotest meczu przeszły. Pozostaje sprawdzić obrys ogona, długość tylnego podwozia i koszt na docelowej karcie graficznej.

## 25 · Black Hawk transportowy — belka ogonowa

![U góry profil z b5e2a2d, na dole po zmianie belki. Kamera i oświetlenie są identyczne.](baselines/graphics/uh60-25-boom.webp)

W generatorze Kuźni 15 przekrojów określa osobno górną i dolną linię belki. Spód biegnie niemal poziomo za kabiną, grzbiet opada i wznosi się przy nasadzie statecznika. Obniżony spód zasłania większą część tylnej goleni. Belka wcześniej przechodzi w nasadę niż na ilustracji, aby zachować istniejące mocowanie podwozia.

Porównanie trójkątów części z b5e2a2d wykazało zmianę tylko w sekcji `hull/fuselage`. Położenie kół, stateczniki, wirniki i 17 klipów pozostały bez zmian. Model nadal ma 9352 trójkąty i 20 powierzchni. Testy importu i drzwi przeszły, audyt Kuźni 50/50. Studio zapisuje też zbliżenia `boom` i `aft`.

## 25 · Black Hawk transportowy — dolny klin belki

![U góry dcc2339, na dole ea80d1d. Widok dokładnie z boku z dziobem w lewo.](baselines/graphics/uh60-25-taper.webp)

Grzbiet opada o 0,22 m niżej, a jego najniższy punkt przesunął się o 0,62 m do tyłu. Spód biegnie za tylne koło i kończy się klinem pod statecznikiem. Na ilustracji załamanie grzbietu wypada tuż za osią koła. W modelu pozostało 0,59 m przed osią, aby połączyć belkę z dotychczasową nasadą statecznika.

Porównanie siatek z dcc2339 wykazało zmianę belki i skrócenie schowanego końca goleni wzdłuż jej osi. Koło, stateczniki i wirniki zachowały położenie. Studio zapisuje profil w ujęciu `level` i zbliżenie w `taper`. Audyt Kuźni 50/50 i testy Godota dla importu oraz drzwi przeszły. Nadal 9352 trójkąty, 20 powierzchni i 17 niezmienionych animacji.

## 25 · Black Hawk transportowy — stateczniki, wirnik i tylne koło

![Po lewej stan z 30d816d, po prawej zmiany w Godocie. Widok ogólny, od tyłu i podwozie.](baselines/graphics/uh60-25-tail.webp)

Grzbiet belki dochodzi teraz do osi tylnego koła. Przesunęliśmy nasadę statecznika pionowego do tyłu i obniżyliśmy statecznik poziomy, który w modelu ma stałe pochylenie. Pod belką widać ukośną goleń, tuleję, widelec i piastę. Oś koła pozostaje 0,22 m nad podłożem. Podniesienie spodu belki nad kołem zwiększa prześwit, a wszystkie trzy opony stykają się z płaszczyzną gruntu.

Po prawej stronie kadłuba w widoku od tyłu osadziliśmy pochyloną piastę, po przeciwnej obłą osłonę z kratką. W meczu UnitView obraca wirniki ogonowe wokół ich lokalnej osi X. Poprzedni obrót w układzie kadłuba zmieniał kierunek osi pochylonej piasty. Dane 17 klipów GLB pozostały identyczne. Geometria wariantów 26 i 27 bez zmian.

Model ma 9292 trójkąty i 22 powierzchnie (wcześniej 9352 i 20). Uprościliśmy podziały siatki głównych łopat. W pozycji eksportowej obwiednia z wirnikami ma długość 20,978 m wobec 19,86 m poprzednio. Wymiary dopasowano wizualnie do zdjęć. Warto ponownie ocenić skalę i rozmiar pierścienia zaznaczenia na mapie. Koszt GPU pozostaje niezmierzony.

Test ogona sprawdza kontakt opon, prześwit łopat względem kadłuba, stałość osi przez 72 kroki pełnego obrotu oraz pauzę. Testy importu, drzwi i meczu, audyt Kuźni 50/50 i Poligon przeszły. Powtórka była zgodna przez 213 klatek. Studio zapisuje ujęcia `rear`, `hub`, `cover`, `wheel`. Opcja `--tail-motion` dodaje 96 klatek z widoku meczowego w studiu, w tempie 1/12 przy 24 kl./s.

```bash
godot --headless --path . -s godot/tests/blackhawk_tail.gd
godot --path . --rendering-method gl_compatibility --rendering-driver opengl3 \
  --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/blackhawk_views.gd -- /tmp/uh60 --tail-motion
```

## 25 · Black Hawk transportowy — malowanie, oznaczenia i zużycie

![Z lewej b198bc7, z prawej wykończenie po 4b5d253. Kokpit, belka i statecznik w tym samym świetle.](baselines/graphics/uh60-25-paint.webp)

- **D08.** Matowy grafit z oliwkowym odcieniem, delikatnie wypłowiały dach, podziały blach i rzędy nitów. Kolor dobrany wizualnie do referencji, bez potwierdzenia historycznego wzornika.
- **D09.** Ciemny napis „UNITED STATES ARMY” po obu stronach, fikcyjny numer gry 23187 i przygaszone znaczniki przy drzwiach. Bez przypisania do konkretnej jednostki. Wszystkie egzemplarze transportowe mają ten sam numer.
- **D10.** Osad za wylotami, pył na spodzie i oponach, przetarcia przy uchwytach, progu i prowadnicy. Położenie wzoru na skrzydłach pozostaje stałe podczas otwierania. Ślady są statyczne.

Wykończenie nakłada Godot w meczu, Poligonie i studiu. Sam GLB pozostaje bez zmian. Cztery współdzielone materiały korzystają z jednej maski RGB 2048 × 512 z mipmapami. Kanały przechowują odpowiednio zmiany powierzchni farby, kurz i szablony. Trzy odczyty tekstury w shaderze. Nadal 9292 trójkąty i 22 powierzchnie. Koszt GPU i ocenę kolorów w plenerze pozostawiono do sprawdzenia.

Po przygotowaniu środowiska Kuźni uruchom `python assets/tools/bake_blackhawk_wear.py`, następnie `godot --headless --path . --import` i `godot --headless --path . -s godot/tests/blackhawk_finish.gd`. Studio `blackhawk_views.gd` zapisuje m.in. ujęcia `paint_l`, `paint_r` i `serial`. Testy materiałów, drzwi, ogona, Poligonu, meczu i powtórki (213 klatek) przeszły. Po 13 ujęć wariantów 26 i 27 pozostało identycznych piksel po pikselu.

## 19 · Mi-24D, próba do oceny

> Wszystkie śmigłowce (Mi-24D, Mi-8T, UH-60A, AH-1S, OH-58A, CH-47C) powstają teraz z Kuźni Replik (`assets/recipes/replicas/vehicles/`), a malowanie nakłada wspólne `ReplicaFinish`. Opisane niżej `mi24_body.py`, `mi8_body.py`, `bake_*_wear.py`, `Mi24Finish`, `Mi8Finish`, `CobraFinish`, `KiowaFinish` i `ChinookFinish` dotyczą poprzednich modeli.

[Porównanie ze stanem 5ed6ad2](baselines/graphics/mi24-19-body.webp). Lewa kolumna pokazuje poprzedni model. Prawa pokazuje nowy model z identycznej kamery. Dwie osłony zachodzą na siebie. Przez górną szybę przedniej kabiny widać załogę. Przebudowa objęła też spód nosa, pionowe burty z czterema małymi oknami, wspólną osłonę z ciemnymi wylotami, belkę, statecznik i podwozie.

| Wymiar w metrach | Kadłub | Średnica wirnika | Długość całkowita wg źródła |
|---|---:|---:|---:|
| [Mi-24D, dane za Altair](https://pl.wikipedia.org/wiki/Mi-24) | 17,51 | 17,30 | 21,35 |
| [UH-60, dane porównawcze](https://en.wikipedia.org/wiki/Sikorsky_UH-60_Black_Hawk#Specifications) | 15,27 | 16,36 | 19,76 |

W Godocie mierzymy długość nieruchomej siatki hull i dwukrotny promień do najdalszego wierzchołka głównego wirnika. Mi-24D daje 17,51 i 17,315 m. UH-60 daje 17,25 i 16,375 m. Obrys siatki uwzględnia wystające detale. Różnicę długości UH-60 trzeba zweryfikować osobno. Obrys z łopatami zależy od fazy obrotu.

Kuźnia buduje geometrię przez assets/tools/mi24_body.py. Skrypt assets/tools/bake_mi24_wear.py generuje wspólną maskę RGB 2048 × 512. W Poligonie i meczu Mi24Finish nakłada na poszycie oliwkowo-piaskowe plamy, niebieski spód, osad za wylotami oraz ślady przy stopniu. Gwiazda, numer 03 i pas ОПАСНО to wariant graficzny na podstawie referencji. Sam GLB zawiera kolory bazowe.

Po imporcie 12 728 trójkątów i 29 powierzchni wobec 11 556 i 33 wcześniej. Dane 18 klipów pozostały identyczne. Kontrola Kuźni 50/50, audyt Poligonu bez błędów. Test meczu i porównanie 213 klatek powtórki przeszły przed ostatnią korektą bryły. Do oceny w ruchu, bez pomiaru GPU. Załoga i drzwi są nieruchome.

```sh
godot --headless --path . -s godot/tests/mi24_finish.gd
godot --path . --rendering-method gl_compatibility --rendering-driver opengl3 --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/mi24_views.gd -- /tmp/mi24
```

## 20 · Mi-8T transportowy

[Porównanie z 3e31531](baselines/graphics/mi8-20-body.webp) pokazuje profil, kabinę i tył. Po lewej jest wersja wyjściowa, po prawej wersję nieuzbrojoną. Punktem odniesienia były trzy ilustracje od Dawida. Proporcje dopasowano wizualnie. Zmiany dotyczą wyłącznie su_mi8. Sanitarny su_mi8_med ma osobną pozycję 21.

Generator Kuźni w assets/tools/mi8_body.py buduje przeszklony nos, sześć otworów z obręczami na każdej burcie i wyższe połączenie tylnej części kabiny z belką. W kabinie są dwie statyczne sylwetki, fotele i ławki. Drzwi mają nieruchome podziały. Własne podwozie zastępuje zdublowane koła. Dalsza ocena powinna objąć czytelność szyb i sylwetki w locie oraz przejścia LOD.

Skrypt assets/tools/bake_mi8_wear.py wypieka maskę RGB 2048 × 512. W Poligonie i meczu Mi8Finish nakłada na poszycie oliwkowo-piaskowy kamuflaż, szaroniebieski spód, gwiazdę i fikcyjny numer 82. Na zużycie składają się osad za wylotami, ślady przy wejściu i przykurzony spód. Podgląd samego GLB pokazuje bazowe kolory.

Po usunięciu uzbrojenia model ma 10 572 trójkąty i 14 powierzchni. LOD1 i LOD2 mają odpowiednio 9772 i 7930 trójkątów. Brak pomiaru czasu GPU. Wszystkie trzy wersje mają 14 klipów. Generator filtruje wspólny przepis po wybraniu wariantu transportowego, bez zmiany modelu sanitarnego.

Karta su_mi8 zachowuje lot, załadunek, wyładunek i dostawy. Profil już wcześniej miał pustą listę uzbrojenia. Silnik odrzuca teraz wskazanie celu dla takiego profilu, a interfejs pomija te jednostki przy rozkazie ataku dla grupy. Testy obejmują Mi-8T i UH-60 w simulation/tests/i5_fire.test.js oraz kontrolę trzech modeli w godot/tests/mi8_finish.gd.

Kontrola po przebudowie bryły przed usunięciem uzbrojenia. Audyt Kuźni 50/50, Poligon bez błędów audytu, test meczu zaliczony, powtórka zgodna przez 213 klatek. Test modelu sprawdza między innymi rozmieszczenie szyb i pominięcie wariantu sanitarnego przez materiał.

```sh
godot --headless --path . -s godot/tests/mi8_finish.gd
godot --path . --rendering-method gl_compatibility --rendering-driver opengl3 --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/mi8_views.gd -- /tmp/mi8
```

## 21 · Mi-8T sanitarny

[Profil, przód i rampa otwarta w Godocie](baselines/graphics/mi8-21-med.webp). Wspólny generator daje obu wariantom Mi-8T ten sam przeszklony kokpit, sześć okien na każdej burcie i podwozie. Model sanitarny otrzymał osobną tylną ramę, rampę z listwami, dwa poziomy noszy, szafkę i torbę. Malowanie odwołuje się do przesłanych zdjęć. Wspólna tekstura zużycia dodaje osad za wylotami i kurz na spodzie. Shader wariantu sanitarnego rysuje białe pola z czerwonymi krzyżami.

Rampa opuszcza się podczas załadunku na ziemi, a punkt wejścia znajduje się przy jej końcu. Punkt podąża za śmigłowcem. Mechanizm korzysta ze stanu trwającego załadunku. Działanie na pochyłym gruncie pozostaje do sprawdzenia.

Po imporcie model ma 10 732 trójkąty i 26 powierzchni. Poziomy szczegółowości LOD1 i LOD2 mają odpowiednio 10 020 i 8002 trójkąty oraz 26 powierzchni każdy. Na wszystkich trzech poziomach sprawdzono rampę, materiał i klipy lotu. Audyt Kuźni przeszedł dla 50 zasobów. Poligon i test meczu zaliczyły kontrolę wariantu przed korektą położenia paneli. Powtórny eksport transportowca dał identyczny GLB. Koszt GPU pozostaje do zmierzenia.

```sh
godot --headless --path . -s godot/tests/mi8_finish.gd
godot --path . --rendering-method gl_compatibility --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/mi8_views.gd -- /tmp/mi8med --medical
```

### Korekta burt obu Mi-8T

[Porównanie przed i po w Godocie](baselines/graphics/mi8-burty-przed-po.webp). Sanitarny jest w górnym rzędzie, transportowy w dolnym. Wspólna siatka łączy pas nad oknami z zaokrąglonym dachem. Za wylotami burta biegnie prawie pionowo. Na sanitarnym znaki są rzutowane na poszycie obu burt w jednym układzie współrzędnych modelu. Białe pola mieszczą się między oknami i wylotami.

Pełne modele mają 10 676 trójkątów dla transportowego i 10 836 dla sanitarnego, po 104 więcej niż przed korektą. Powierzchnie pozostają na poziomie 14 i 26. Ponownie wyeksportowano oba poziomy szczegółowości, sprawdzono 14 klipów każdego z modeli i zaliczono audyt Kuźni 50/50.

### Zaokrąglony tył obu Mi-8T

[Ujęcia w Godocie](baselines/graphics/mi8-tyl.webp). U góry transportowy i sanitarny z zamkniętym wejściem. U dołu rampa i wnętrze sanitarnego. Ciągłe poszycie wygładza przejście od dachu i burt do belki. Zewnętrzną stronę rampy wycięto z tej samej siatki i zachowano wspólne cieniowanie przy zamknięciu. Wnętrze rampy ma płaski pokład i poprzeczne listwy. Zmniejszono kąt otwarcia do 52°, żeby krawędź znajdowała się tuż nad równym podłożem.

Modele transportowy i sanitarny mają odpowiednio 11 170 i 12 052 trójkąty. Najniższe poziomy szczegółowości mają 8540 i 9214 trójkątów. Liczba powierzchni pozostała na poziomie 14 i 26. Test Godota sprawdza wysokość najniższych wierzchołków otwartej rampy na wszystkich trzech poziomach. Audyt Kuźni 50/50 i Poligon przeszły bez błędów. Praca rampy na stoku pozostaje do sprawdzenia.

```sh
godot --path . --rendering-method gl_compatibility --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/mi8_views.gd -- /tmp/mi8med --medical --tail-review
```

### Drzwi transportowego i rampa sanitarnego

[Ujęcia tyłu i otwartej rampy](baselines/graphics/mi8-drzwi-rampa.webp). U góry transportowy po lewej i zamknięty sanitarny po prawej. U dołu dwa widoki otwartego wejścia. Shader transportowego rysuje obrys tylnych drzwi i szczelinę między skrzydłami na obłym poszyciu. Skrzydła są pokazane w pozycji zamkniętej.

W sanitarnym krawędzie wycięcia i rampy dopasowano do zaokrąglonego prostokąta. Pokład z listwami ma około 2 m szerokości także przy końcu. Zamknięta rampa wpisuje się w krzywiznę tylnego poszycia. Kąt otwarcia wynosi 54°. Test sprawdza płaszczyznę pokładu, szerokość przy końcu i prześwit nad równym podłożem na wszystkich poziomach szczegółowości.

Pełne modele zachowały 11 170 i 12 052 trójkąty. Model sanitarny ma 11 322 trójkąty na LOD1 i 9216 na LOD2. Prześwit rampy na stoku pozostaje do sprawdzenia.

Na zakończenie przesunięto gwiazdę transportowego Mi-8T wyżej i w stronę kabiny, przed obrys tylnych drzwi. Zmiana dotyczy maski oznaczenia. [Obie burty po korekcie](baselines/graphics/mi8-gwiazda.webp).

## 26 · UH-60 C2

[Profil, kopułka dziobowa, dach i wnętrze](baselines/graphics/uh60-26-c2.webp). W katalogu jest to wariant zadaniowy UH-60A C2 o identyfikatorze us_uh60_c2. Generator Kuźni korzysta ze wspólnej geometrii transportowego Black Hawka. Wyposażenie wariantu obejmuje kopułkę na nosie, niską osłonę i anteny na dachu, osłonę pod kadłubem oraz prostą konsolę widoczną przy otwartych drzwiach. To interpretacja referencji na potrzeby modelu w grze.

W Godocie wariant ma oliwkowoszarą farbę i fikcyjny numer 22381. Korzysta ze wspólnego atlasu zużycia Black Hawka. Przesuwne drzwi działają przy załadunku. Wygenerowany model ma 14 klipów lotu i uszkodzeń. Z wariantu C2 usunięto odziedziczone efekty i klipy uzbrojenia. Wyposażenie nie zmienia parametrów rozgrywki.

Model ma 9516 trójkątów i 24 powierzchnie. LOD1 i LOD2 mają odpowiednio 8766 i 7004 trójkąty. Sprawdzono wyposażenie, prześwit pod wirnikiem, materiały i obecność klipów na poziomach szczegółowości, a także drzwi C2 i transportowca w Godocie. Audyt Kuźni 50/50 i Poligon przeszły bez błędów. Pozostaje ocena widoczności detali na mapie i pomiar GPU.

```sh
godot --headless --path . -s godot/tests/blackhawk_finish.gd
godot --headless --path . -s godot/tests/blackhawk_doors.gd -- --c2
godot --path . --rendering-method gl_compatibility --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/blackhawk_views.gd -- /tmp/uh60c2 --c2-review
```

## 25 i 26 · Korekta przekroju Black Hawka

[Profil, przód i góra przed korektą i po niej](baselines/graphics/uh60-25-26-bryla.webp). Górny rząd pokazuje model sprzed zmian. Porównanie z rysunkiem użytkownika ujawniło zbyt płaski spód nosa i kanciaste przejścia przy krawędzi dachu oraz u nasady belki. W Kuźni dodano ciągły profil spodu, oblejsze przekroje dachu i belki oraz dodatkowe punkty na zaokrągleniu nosa. Szyby czołowe nadal są płaskie zgodnie z referencją, a rozmieszczenie głównych elementów w profilu zostało zachowane.

Po imporcie 25 ma 9796 trójkątów i 22 powierzchnie, a 26 ma 10 020 i 24. Oba zyskały po 504 trójkąty. Ponownie wyeksportowano oba poziomy szczegółowości. Sprawdzono drzwi, podwozie i odstęp tylnego wirnika.

## 27 · UH-60 MEDEVAC

[Poprzedni model, obie burty i nosze w Godocie](baselines/graphics/uh60-27-med.webp). Wariant sanitarny przejął zaokrąglone poszycie, podwozie i kabinę z 25. Ma cztery nosze na dwóch wysokościach, centralny stojak, torby oraz po jednym wysięgniku z liną i zabezpieczonym hakiem na burtę. Wyciągarki są wyposażeniem wizualnym w położeniu spoczynkowym.

Czerwone krzyże są na nosie, dachu i drzwiach. Oznaczenia korzystają ze współrzędnych zamkniętego modelu i przesuwają się razem z drzwiami. Wariant ma fikcyjny numer 21873, korzysta ze wspólnego atlasu zużycia i odtwarza 14 klipów lotu i uszkodzeń. Model ma 10 196 trójkątów i 25 powierzchni. LOD1 i LOD2 mają odpowiednio 8868 i 7338 trójkątów.

Kontrole modelu, poziomów szczegółowości, drzwi MEDEVAC, Poligonu i audyt Kuźni 50/50 przeszły. Do oceny w grze pozostała czytelność krzyży z kamery RTS. Koszt GPU nie był mierzony.

```sh
godot --headless --path . -s godot/tests/blackhawk_finish.gd
godot --headless --path . -s godot/tests/blackhawk_doors.gd -- --med
godot --path . --rendering-method gl_compatibility --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/blackhawk_views.gd -- /tmp/uh60med --medical-review
```

## 25–27 · Korekta nosa Black Hawka

Wspólna bryła ma pełniejszy spód nosa i gładsze przejście od maski do ram kokpitu. Dolne boczne szyby są szersze, mają zaokrąglone naroża i leżą głębiej w poszyciu. Dopasowano do nich ramy oraz położenie wycieraczek. [Porównanie MEDEVAC przed korektą i po niej](baselines/graphics/uh60-nos-przed-po.webp).

Kopułkę C2 dopasowano do nowej krzywizny. Na nosie MEDEVAC białe pole z czerwonym krzyżem leży na górnej powierzchni maski.

Każdy wariant zyskał 64 trójkąty. Transport ma 9860, C2 ma 10 084, a MEDEVAC ma 10 260 trójkątów. Wygenerowano po dwa poziomy szczegółowości. Sprawdzono drzwi trzech wariantów, podwozie i wirnik ogonowy. Audyt Kuźni przeszedł 50/50 kontroli, a test Poligonu przeszedł dla wszystkich jednostek.

## 23 · CH-47C Chinook

Punktem odniesienia był ten sam egzemplarz US Army z oznaczeniem 15032 sfotografowany z trzech stron w połowie lat 70. Widok boczny pokazuje wyższy tylny pylon, osobne cylindryczne gondole, rząd okrągłych okien i długie zbiorniki nad kołami. Ujęcie od tyłu pokazuje obły okap i szeroką rampę z płaskim pokładem. Ujęcia z przodu pokazują ramy szyby czołowej i dolne szyby policzkowe. Sprawdzono też malowanie egzemplarza 68-15838 z Mildenhall z 1981 r. [Skos od przodu](https://commons.wikimedia.org/wiki/File:Boeing_Vertol_CH-47C_Chinook,_USA_-_Army_AN0141708.jpg) · [Profil](https://commons.wikimedia.org/wiki/File:Boeing_Vertol_CH-47C_Chinook,_USA_-_Army_AN0141710.jpg) · [Rampa](https://commons.wikimedia.org/wiki/File:Boeing_Vertol_CH-47C_Chinook,_USA_-_Army_AN0141709.jpg) · [Mildenhall](https://commons.wikimedia.org/wiki/File:MILDENHALL_23_MAY_1981_U.S_ARMY_CH-47C_CHINOOK_68-15838_(23756561459).jpg).

Model ma po pięć okrągłych okien na burtę, podwójne przednie koła, wklęsłe wyloty silników i podłogę z tylną rampą opuszczaną przy wsiadaniu i wysiadaniu. Boczne drzwi mają obrys i stopień. Wirniki obracają się w przeciwnych kierunkach. Oliwkowa farba ma napisy UNITED STATES ARMY, numer dobrany do gry, osad przy wydechach, kurz przy spodzie i przetarcia w rejonie wejścia. [Te same kadry przed zmianami i po nich](baselines/graphics/ch47c-23-przed-po.webp).

GLB ma 12 600 trójkątów i 18 powierzchni. LOD1 i LOD2 mają odpowiednio 11 188 i 9082 trójkąty. Model zachowuje 14 klipów lotu i uszkodzeń. Test w Godocie potwierdził drożny otwór i około 3 cm prześwitu otwartej rampy na płaskim podłożu na wszystkich poziomach szczegółowości. Sprawdzono reakcję rampy na załadunek, pauzę i lot oraz przeciwbieżny ruch wirników. Audyt Kuźni 50/50, osadzenie jednostek na Poligonie i test meczu przeszły. Koszt GPU i prześwit rampy na pochyłym gruncie pozostają do sprawdzenia.

```sh
godot --headless --path . -s godot/tests/chinook_finish.gd
godot --path . --rendering-method gl_compatibility --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/chinook_views.gd -- /tmp/chinook
```

## 22 · AH-1S Cobra

Punktem odniesienia był kadłub z płaskimi szybami widoczny na zdjęciach egzemplarza US Army 77-22778, pokazanego na kilku zdjęciach muzealnych. Fotografię z ćwiczeń Team Spirit ’87 wykorzystano do sprawdzenia sylwetki i matowej oliwkowej farby. [Kabina](https://commons.wikimedia.org/wiki/File:Bell_AH-1S-BF_Cobra_Us_Army_0-22778_(7182106948).jpg) · [Sylwetka i napisy](https://commons.wikimedia.org/wiki/File:Bell_AH-1S-BF_Cobra_Us_Army_0-22778_(7182817022).jpg) · [Team Spirit ’87](https://commons.wikimedia.org/wiki/File:An_AH-1_Cobra_helicopter_stands_by_to_take_on_fuel_at_a_refueling_point_during_the_joint_US_South_Korean_Exercise_TEAM_SPIRIT_%2787_DA-ST-87-12922.jpg).

W pierwszej rundzie powstały wąski kadłub, kabina z osobnymi szybami obu stanowisk, płozy z podgiętymi końcami, osłona silnika, wylot i wnętrze z załogą. Usunięto nadmiarowe koła generowane z szablonu pojazdu. Pierwszą wersję wyrenderowano z tych samych kamer co model wyjściowy.

Po ponownym porównaniu ze zdjęciami skrócono i zaokrąglono obrys statecznika pionowego, dopasowano osadzenie wirnika ogonowego, masztu i statecznika poziomego oraz zmieniono kształt osłony nosa. Oliwkowa farba ma numer 22783 dobrany do gry, napisy UNITED STATES ARMY, nity, osmalenie przy wylocie, kurz na spodzie i otarcia płóz. Metal masztu, wydechu i okuć ma osobne materiały o różnej szorstkości. [Model wyjściowy i obie rundy](baselines/graphics/ah1s-22-dwie-rundy.webp).

Pełny GLB ma 9592 trójkąty i 30 powierzchni. LOD1 i LOD2 mają odpowiednio 8584 i 6248 trójkątów. W Godocie sprawdzono szyby obu stanowisk, materiały, kontakt płóz z płaszczyzną i obecność 18 klipów na każdym poziomie szczegółowości. Audyty Kuźni 50/50 i Poligonu przeszły. Ocena w ruchu na mapie i pomiar GPU pozostają otwarte.

```sh
godot --path . --rendering-method gl_compatibility --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/cobra_views.gd -- /tmp/cobra
```

### Trzecia runda AH-1S

Na zbliżeniu US Army 77-22778 widać dwie duże boczne szyby z zaokrąglonymi narożnikami oraz pełniejszy nos pod czołową szybą. Zmieniono podział oszklenia po obu bokach, zagłębiono szyby w uszczelkach, dodano klamki i wyrównano poszycie pod przednią szybą. Osłona przekładni ma osobny obrys nad obudową silnika, a tylna część osłony schodzi łagodniej do belki ogonowej. Zacieki skupiono przy łączeniach płyt, osmalenie przy wylocie, a przetarcia przy klamkach i na płozach. [Zbliżenie referencyjne](https://commons.wikimedia.org/wiki/File:Bell_AH-1S-BF_Cobra_Us_Army_0-22778_(7182106948).jpg) · [Rundy druga i trzecia w tych samych kadrach](baselines/graphics/ah1s-22-runda-3.webp).

Po trzeciej rundzie model ma 11 208 trójkątów i 30 powierzchni. LOD1 i LOD2 mają odpowiednio 9960 i 7442 trójkąty. Sprawdzenie obu kabin, materiałów metalowych, osadzenia płóz i 18 klipów przeszło na trzech poziomach szczegółowości. Audyty Kuźni 50/50 i Poligonu przeszły.

### Ogon i osłona silnika AH-1S

Sylwetkę porównano ze zdjęciem US Army 77-22778. Zbliżenia japońskiego AH-1S pokazują połączenie belki ze skośnym statecznikiem, obłą obudowę piasty oraz wylot z jasnym kołnierzem. [Sylwetka US Army](https://commons.wikimedia.org/wiki/File:Bell_AH-1S-BF_Cobra_Us_Army_0-22778_(7182817022).jpg) · [Belka i statecznik](https://commons.wikimedia.org/wiki/File:JGSDF_AH-1S(73465)_tail_boom_right_rear_view_at_Camp_Akeno_October_2,_2016.jpg) · [Wydech](https://commons.wikimedia.org/wiki/File:JGSDF_AH-1S(73465)_T53-K-703_turboshaft_engine_exhaust_left_rear_view_at_Camp_Akeno_October_2,_2016.jpg).

W modelu zwężono tył belki, odchylono krawędź spływu statecznika i dopasowano osłonę piasty oraz podporę ogonową. Osłona pojedynczego silnika ma pełniejsze boki i zagłębione żaluzje. Wydech ma kołnierz ze szczotkowanego metalu, ciemne wnętrze i cieplejszą końcówkę. Numer 22783 dopasowano do nowego obrysu, a napis na belce podniesiono nad statecznik poziomy. [Te same kadry przed zmianą i po niej](baselines/graphics/ah1s-22-ogon-silnik.webp).

Pełny model ma 12 836 trójkątów i 32 powierzchnie. LOD1 i LOD2 mają odpowiednio 11 376 i 8216 trójkątów. W źródłowej siatce sprawdzono prześwit łopat od statecznika. Kontrola eksportów dla trzech poziomów szczegółowości oraz audyty Kuźni 50/50 i Poligonu przeszły.

```sh
godot --path . --rendering-method gl_compatibility --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/cobra_views.gd -- /tmp/cobra-aft --aft
```

## 24 · OH-58A Kiowa

Porównano sylwetkę US Army 68-16687 w locie, profil 72-21375, zbliżenie kabiny 69-16112 oraz rysunek trzech rzutów. Zdjęcia pokazują obły nos z dzieloną szybą czołową, dwa okna drzwi na każdej burcie, płozy na wygiętych wspornikach i statecznik sięgający nad i pod piastę wirnika. [Ujęcie w locie](https://commons.wikimedia.org/wiki/File:OH-58A_Kiowa_US_Army_in_flight.jpg) · [Profil](https://commons.wikimedia.org/wiki/File:0-21375_Bell_206_OH-58A_Kiowa_United_States_Army_(_72-21375_)_(7515757496).jpg) · [Kabina](https://commons.wikimedia.org/wiki/File:69-16112_Bell_OH-58A_Kiowa_United_States_Army_(8747617284).jpg) · [Trzy rzuty](https://commons.wikimedia.org/wiki/File:Bell_OH-58A_Kiowa_3-view_line_drawing.png).

Przebudowana kabina ma panoramiczną szybę, dolne szyby policzkowe i cztery oszklone drzwi z zaznaczonym obrysem oraz klamkami. W środku są pilot, obserwator i tylna ławka. Zmieniono przekrój belki, obudowę silnika, podparcie płóz i osadzenie wirnika ogonowego. Oczyszczono model zwiadowczy z kół i części uzbrojenia odziedziczonych z ogólnego szablonu. Oliwkowa farba ma numer 16827 dobrany do gry, napis UNITED STATES ARMY, kurz przy spodzie, przetarcia na płozach i osad przy wylotach. [Porównanie w tych samych kadrach](baselines/graphics/oh58a-24-przed-po.webp).

Pełny GLB ma 8074 trójkąty i 21 powierzchni. LOD1 i LOD2 mają odpowiednio 6558 i 4130 trójkątów. W Godocie sprawdzono oszklenie, materiały, kontakt płóz z podłożem i 14 klipów na wszystkich poziomach szczegółowości. Sprawdzono też prześwit łopat od statecznika w źródłowej siatce. Audyty Kuźni 50/50 i Poligonu przeszły. Ocena w ruchu na mapie i pomiar GPU pozostają otwarte.

```sh
godot --path . --rendering-method gl_compatibility --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/kiowa_views.gd -- /tmp/kiowa
```

### Korekta dziobu OH-58A

Instrukcja US Army TM 55-1520-228-10, rys. 2-5, poz. 16, podaje 8 stóp i 10,1 cala od czubka nosa do osi wirnika głównego, czyli 2,695 m. W poprzednim modelu było to 3,079 m. Instrukcja mierzy też 9,804 m od nosa do końca płozy ogonowej. Pima Air & Space Museum podaje 9,500 m jako długość kadłuba. Do ustawienia czubka w modelu wykorzystano odległość od osi wirnika. [Instrukcja US Army, strony 2-11–2-12](https://www.liberatedmanuals.com/TM-55-1520-228-10.pdf) · [Dane Pima Air & Space Museum](https://pimaair.org/museum-aircraft/bell-oh-58a/).

Zdjęcia 69-16168 i 68-16687 pokazują wypukły dziób wysunięty przed panoramiczną szybę oraz wąskie, ciemniejsze dolne szyby po bokach. Obniżono i cofnięto czubek, odtworzono pas poszycia przed dolną krawędzią szyby czołowej i zaokrąglono dolne szyby. Osłona tablicy przyrządów jest niższa i dopasowana do łuku szyby. [Ujęcie 69-16168](https://commons.wikimedia.org/wiki/File:69-16168_Bell_Kiowa_OH-58A.jpg) · [Ujęcie 68-16687](https://commons.wikimedia.org/wiki/File:Bell_OH-58A-BF_(c-n_40001,_s-n_68-16687)_1995-01-02_Andre_Gerwing_Collection_ID_032167.jpg) · [Profil i dwa ujęcia przed zmianą i po niej](baselines/graphics/oh58a-24-dziob.webp).

Pełny GLB ma 8264 trójkąty i 22 powierzchnie. LOD1 i LOD2 mają odpowiednio 6734 i 4280 trójkątów. W Godocie potwierdzono odległość 2,695 m i widoczność obu połówek szyby czołowej na wszystkich trzech poziomach szczegółowości.

```sh
godot --path . --rendering-method gl_compatibility --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/kiowa_views.gd -- /tmp/kiowa-nose --nose
```

### Osłona silnika i ogon OH-58A

Sylwetkę sprawdzono na rys. 2-1 instrukcji US Army TM 55-1520-228-10 i zdjęciach egzemplarzy 68-16687 oraz 69-16112. Rozdzielono osłonę przekładni od tylnej osłony silnika, odtworzono grupę żaluzji i dwa wyloty z metalowymi kołnierzami. Dodano ciemne wnętrza wylotów, ślady osmalenia i podziały paneli. [Instrukcja, rys. 2-1 i 2-5](https://www.liberatedmanuals.com/TM-55-1520-228-10.pdf) · [Zdjęcie boczne w locie](https://commons.wikimedia.org/wiki/File:OH-58A_Kiowa_US_Army_in_flight.jpg) · [Zdjęcie osłony z bliska](https://commons.wikimedia.org/wiki/File:69-16112_Bell_OH-58A_Kiowa_United_States_Army_(8747617284).jpg).

Dopasowano przejście tylnej osłony do belki, pokrywę na jej grzbiecie, dwuczęściowy statecznik pionowy, piastę, podporę ogonową i światła pozycyjne. Według rys. 2-5 statecznik poziomy ma 6 stóp i 5,2 cala rozpiętości, a szczyt statecznika pionowego jest 8 stóp i 1,5 cala nad podłożem przy standardowych płozach. W siatce zmierzono odpowiednio 1,961 i 2,477 m. [Te same kadry przed zmianą i po niej](baselines/graphics/oh58a-24-silnik-ogon.webp).

Pełny GLB ma 10 244 trójkąty i 24 powierzchnie. LOD1 i LOD2 mają odpowiednio 8238 i 5134 trójkąty. Sprawdzono w siatce prześwit łopat nad wydechami i przy ogonie. Import modeli na wszystkich poziomach szczegółowości, audyt Kuźni 50/50 i Poligon przeszły.

```sh
godot --path . --rendering-method gl_compatibility --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/kiowa_views.gd -- /tmp/kiowa-aft --aft
```

### Maszt wirnika głównego OH-58A

Przy standardowych płozach instrukcja US Army podaje 9 stóp i 7 cali (2,921 m) od podłoża do szczytu zbiorniczków głowicy. W modelu podniesiono łopaty o 5,5 cm, spłaszczono głowicę i obniżono osłonę przy nasadzie masztu. Odstęp między osłoną a spodem głowicy na osi masztu wzrósł z 14 do 28 cm. [Instrukcja, rys. 2-5, poz. 4](https://www.liberatedmanuals.com/TM-55-1520-228-10.pdf) · [Te same kadry przed zmianą i po niej](baselines/graphics/oh58a-24-maszt.webp).

Pełny GLB ma 10 644 trójkąty i 24 powierzchnie. LOD1 i LOD2 mają odpowiednio 8424 i 5122 trójkąty. Sprawdzono prześwit łopat nad wydechami, import wszystkich poziomów szczegółowości, 14 animacji, audyt Kuźni 50/50 i Poligon.

Po porównaniu ze zdjęciem egzemplarza 68-16687 w locie i rys. 2-1 obniżono kabinę i osłony o 32 cm w rejonie masztu. Odstęp od osłony do spodu głowicy wynosi teraz 60 cm, a prześwit pod kabiną 35 cm. Oznaczenia i linie paneli przesunięto razem z poszyciem. LOD1 i LOD2 po tej korekcie mają odpowiednio 8426 i 5132 trójkąty. [Fotografia US Army, domena publiczna](https://commons.wikimedia.org/wiki/File:OH-58A_Kiowa_US_Army_in_flight.jpg) · [Zdjęcie i rendery](baselines/graphics/oh58a-24-maszt-proporcje.webp).

```sh
godot --path . --rendering-method gl_compatibility --resolution 1280x720 --audio-driver Dummy --disable-vsync -s godot/tests/kiowa_views.gd -- /tmp/kiowa-mast --mast
```

### Profil osłony i belki OH-58A

Po obniżeniu kabiny nasada belki tworzyła łuk widoczny z boku. Odtworzono prostą linię grzbietu od kadłuba do przekładni ogonowej i stopniowe zwężenie od spodu. Osłona silnika ma dłuższy, prawie poziomy grzbiet, łagodniejsze przejście w belkę i wspólną oprawę żaluzji. Sprawdzono prześwit przy obu wirnikach. [Rysunek boczny, rys. 2-1](https://www.liberatedmanuals.com/TM-55-1520-228-10.pdf) · [Porównanie przed zmianą i po niej](baselines/graphics/oh58a-24-profil-silnik-ogon.webp).

Pełny GLB ma 10 776 trójkątów i 24 powierzchnie. LOD1 i LOD2 mają odpowiednio 8466 i 5078 trójkątów.

### Wlot przed masztem OH-58A

Na zdjęciach egzemplarzy 68-16687 i 69-16112 wlot jest cofnięty pod zaokrąglonym daszkiem przed osią wirnika. W modelu odtworzono ciemne wnętrze wlotu i podniesiono łopaty wraz z głowicą o 21 cm. Wysokość szczytu głowicy w tej korekcie sylwetki wynosi około 3,13 m nad płozami. [Zdjęcie w locie](https://commons.wikimedia.org/wiki/File:OH-58A_Kiowa_US_Army_in_flight.jpg) · [Zbliżenie osłony](https://commons.wikimedia.org/wiki/File:69-16112_Bell_OH-58A_Kiowa_United_States_Army_(8747617284).jpg) · [Porównanie przed zmianą i po niej](baselines/graphics/oh58a-24-wlot-i-wirnik.webp).

Pełny GLB ma 11 196 trójkątów i 24 powierzchnie. LOD1 i LOD2 mają odpowiednio 8880 i 5370 trójkątów.
