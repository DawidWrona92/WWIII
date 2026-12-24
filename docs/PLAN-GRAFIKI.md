# ALPENFRONT 1985 — grafika, ruch i wydajność

**Kierunek.** Z wysokości kamery RTS gracz od razu rozpoznaje drogę, skraj lasu, położenie drużyny i kierunek jej ruchu. Po zbliżeniu widzi ciężar pojazdu, pracę nóg i różnice materiałów. Inspiracją jest czytelność WARNO. Własny charakter gry budujemy wokół alpejskiej doliny pod koniec września 1985 roku.

## Gdzie wrócić po przerwie

- [Plan poprawy grafiki Waldpass](PLAN-GRAFIKI-WALDPASS.md) obejmuje oświetlenie, gęstość roślinności i pola uprawne na gałęzi `codex-graphic-enchantment`.
- **24 · OH-58A Kiowa zaakceptowana.** Dopracowano dziób, osłonę silnika, wlot przed masztem, belkę i stateczniki według zdjęć i rysunków OH-58A. [Porównanie dziobu](baselines/graphics/oh58a-24-dziob.webp) · [Profil osłony i belki](baselines/graphics/oh58a-24-profil-silnik-ogon.webp) · [Wlot i wirnik](baselines/graphics/oh58a-24-wlot-i-wirnik.webp).
- **22 · AH-1S Cobra do oceny.** Po korekcie nosa i kabiny dopracowano nasadę statecznika, piastę, osłonę silnika i wydech. [Porównanie ogona i wydechu](baselines/graphics/ah1s-22-ogon-silnik.webp).
- **23 · CH-47C Chinook.** Dawid zaakceptował wygląd po przebudowie kadłuba, oszklenia, pylonów i rampy na podstawie zdjęć US Army. [Porównanie w Godocie](baselines/graphics/ch47c-23-przed-po.webp).
- **25–27 · Nos Black Hawków.** Dawid zaakceptował wspólną korektę bryły i szyb oraz dopasowanie kopułki C2 i krzyża MEDEVAC w `ba36f4a`. [Porównanie przed korektą i po niej](baselines/graphics/uh60-nos-przed-po.webp).
- **20 i 21 · Mi-8T transportowy i sanitarny.** Wygląd zaakceptowany po korekcie drzwi, rampy i położenia gwiazdy. [Końcowe ujęcie transportowego](baselines/graphics/mi8-gwiazda.webp).
- **19 · Mi-24D.** Dawid zaakceptował [wygląd](baselines/graphics/mi24-19-body.webp). Drzwi i załoga pozostają statyczne.
- **27 · UH-60 MEDEVAC do oceny.** [Wariant i nosze](baselines/graphics/uh60-27-med.webp). Ma wspólną, zaokrągloną bryłę z 25 i 26, boczne wysięgniki oraz krzyże na obu drzwiach, nosie i dachu.
- **26 · UH-60 C2 do oceny.** [Ujęcia w Godocie](baselines/graphics/uh60-26-c2.webp). Sprawdzić czytelność osłon w locie i z kamery RTS.
- **25 · UH-60 transportowy.** Dawid zaakceptował [malowanie, znaki i zużycie](baselines/graphics/uh60-25-paint.webp). Otwarte pozostają piloci i kokpit, szkło w locie, wysiadanie, ocena koloru na mapie i obrysu w RTS. [Korekta wspólnej bryły 25 i 26](baselines/graphics/uh60-25-26-bryla.webp).
- **08 zamknięty w uzgodnionym zakresie.** Po akceptacji wyglądu Dawid wybrał zabrudzenia jako ostatni krok. [Kadry przed i po](baselines/graphics/uaz-08-wear.webp). Kierowca, drugi rząd i tylne drzwi odłożone.
- **Poprzednia sesja do `b19959a`.** [Porównanie modeli 01 i 08 z WARNO](DETAL-FLOTY.md). Przebudowa **01 BMD-1** i **02 BMD-1K** do poziomu WARNO + wykończenie materiałowe wzorowane na M35 (6 dedykowanych materiałów Kuźni, wypieczona maska `bmd_grime.png` z błotem/sadzą/2-tonowym polowym przebarwieniem, mikro-bump stali, obicia krawędzi, białe szablony WDW `900`/`901` na burtach i tyle; [PRZED/PO](baselines/graphics/flota-01-warno.webp), [Waldpass: słońce, cień domu, tył, RTS](baselines/graphics/flota-01-waldpass.webp), `bmd_wheels.gd` + `truck_finish.gd` + `Match --selftest` + `bridge_replay_test.gd` PASS, czeka na ocenę Dawida; brak pomiaru GPU).
- [Dokumentacja zmian i instrukcja testów](GRAFIKA-WALDPASS.md)
- **Baza —** WWIII `1c097ad`, Skills `07a90392`, Godot 4.6.3. Gałąź `graphics/visual-quality-performance`. [Stan integracji](PLAN-INTEGRACJI.md) opisuje grę do I5c.
- **Sprawdzone na bazie —** wypiek mapy, zgodność powtórki z Lab, 21 kontroli sceny meczu i osadzenie 50 jednostek. Pomiaru płynności na sprzętowym GPU jeszcze brakuje.

### Jak korzystać z planu

Jeden podpunkt to propozycja na jedną sesję. Możemy zmienić kolejność, podzielić zadanie lub je skreślić, jeśli porównanie obrazów albo pomiar wskazuje lepszy kierunek. Przy zmianie priorytetu wystarczy poprawić „Teraz” i dopisać powód. Jeśli zadanie rośnie, kończymy najpierw jeden kadr, jeden materiał lub jeden klip.

1. Na starcie sprawdź `git status -sb` i `git log -5 --oneline`. Po odtworzeniu środowiska sprawdź także gałąź na origin. Zachowaj lokalne zmiany.
2. Zrób mały commit po pierwszym odtwarzalnym wyniku, kolejny po poprawce i sprawdzeniu. Przed długim wypiekiem zabezpiecz źródła. Wysyłaj postęp na gałąź roboczą i sprawdzaj zgodność skrótów lokalnego i zdalnego commita. Przy braku dostępu zaznacz, że kopia jest tylko lokalna.
3. Na koniec zaktualizuj „Teraz” i dopisz przy zadaniu krótki wynik, sposób odtworzenia oraz co zostało. Odhaczaj wykonane prace. Ocenę Dawida, pomiar GPU i testy zapisuj osobno. Przy przerwanej pracy oznacz commit jako WIP i podaj pierwszą czynność po powrocie.
4. Przy zmianie obrazu pokaż PRZED/PO w tym samym kadrze. Dla ruchu użyj krótkiej sekwencji. Po ocenie wybieramy, co warto przenieść na kolejne zasoby.

### Co porównujemy

- Najpierw typowe oddalenie RTS na średnich ustawieniach. Zbliżenie służy do oceny detalu, szeroki plan do wychwycenia migotania, nagłego zanikania i utraty orientacji.
- Porównujemy ten sam sprzęt, rozdzielczość, ustawienia, trasę kamery i moment meczu. Po rozgrzaniu sceny zapisujemy medianę i 95. percentyl czasu klatki w ms, liczbę wywołań rysowania oraz, jeśli dostępne, zużycie pamięci GPU. Przy dużym rozrzucie powtarzamy próbę.
- Budżet ustalimy po pomiarze na słabszym komputerze. Do tego czasu pilnujemy kosztu względem wersji wyjściowej. W chmurze bez GPU można sprawdzić geometrię, import i logikę. Wynik FPS z takiej sesji nie określa wymagań gry.
- Kuźnia dostarcza generatory, przepisy i eksport. Zaczynamy od [źródeł Waldpass](../godot/waldpass/README.md) lub [przepisów modeli](../assets/README.md). Zmianę wspólnego generatora sprawdzamy też na drugim przykładzie. Godot odpowiada za prezentację, a MatchEngine za stan meczu. Przy zmianie samej grafiki oczekujemy niezmienionej powtórki.

## 1. Powtarzalne porównania

- [x] **1.1 Kadry.** Wykorzystać istniejące widoki Waldpass i poligonu. Zapisać ustawienia kamery dla wioski z góry, skraju lasu z drogi i drużyny przy pojeździe. Po ponownym uruchomieniu odtworzyć ujęcia i porównać położenie punktów orientacyjnych.
- [x] **1.2 Ruch kamery.** Zapisać krótki przejazd od zbliżenia do widoku strategicznego nad wioską. Powtórzyć go dwukrotnie i oznaczyć miejsca widocznych przeskoków detali.
- [ ] **1.3 Pomiar.** Rozszerzyć istniejące statystyki F9 w `godot/scripts/Graphics.gd` o zapis próbek z jednego przejazdu. Sprawdzić obliczenia na znanym zestawie czasów klatek.
- [ ] **1.4 Punkt odniesienia.** Na dostępnym komputerze z GPU zmierzyć ten sam przejazd na niskich i średnich ustawieniach. Zapisać konfigurację sprzętu, wyniki i wstępny cel płynności. Bez GPU można równolegle pracować nad 2.1.

## 2. Roślinność i koszt dużych widoków

- [x] **2.1 Trawa.** W `grass_field.gd` porównać obecną siatkę 112 × 112 z jednym lżejszym wariantem na średnich ustawieniach. Zachować zasięg widocznej łąki. Policzyć kępki i trójkąty oraz sprawdzić, czy podczas ruchu nie widać regularnej kratki.
- [x] **2.2 Oddalanie.** Wygasić trawę płynnie przed wyłączeniem całej warstwy. W przejeździe 1.2 sprawdzić, czy łąka nie zmienia nagle jasności i czy po oddaleniu znika koszt rysowania.
- [x] **2.3 Las.** Wybrać jeden gatunek z wypieku Kuźni. Dopasować kolor i obrys drzewa między modelem 3D, kartami i najdalszym obrazem. Porównać przejścia przy obrocie kamery.
- [x] **2.4 Cienie.** Na jednym skraju lasu porównać dwa zasięgi cieni. Zachować wariant, który ogranicza koszt i pozostawia czytelny kontakt drzew z gruntem.

## 3. Teren, tekstury i światło

- [x] **3.1 Łąki.** Na jednym polu połączyć drobny wzór gruntu z większymi plamami koloru z masek Kuźni. Sprawdzić powtarzalność z góry i ostrość z bliska.
- [x] **3.2 Pobocza.** Na jednym zakręcie dopracować przejście asfalt–żwir–trawa w materiale terenu. Porównać kadr z dwóch wysokości i potwierdzić zachowanie przebiegu drogi.
- [x] **3.3 Wieś.** Przygotować w przepisie jednego domu wariant tynku i dachu z subtelnym zużyciem. Sprawdzić, czy ten sam materiał działa na drugim budynku bez kolejnej dużej tekstury.
- [x] **3.4 Światło.** Porównać dwa ustawienia ekspozycji i światła nieba przy stałej porze dnia. Wybrać wariant, w którym widać jednostkę w cieniu i detale jasnej elewacji.
- [ ] **3.5 Głębia doliny.** Wypróbować delikatną perspektywę powietrzną na dalekim planie. Sprawdzić widok grzbietów i kontrast znaczników przy maksymalnym oddaleniu.

## 4. Flota · audyt i przebudowa wszystkich 27 modeli

**Etap otwarty. Zamknięto 1/27 w uzgodnionym zakresie.** [Tabela braków i wykonanych prac](FLOTA-ETAP-4.md) obejmuje 18 modeli lądowych i 9 śmigłowców. Wstępne oględziny są zapisane. Dawne prace 4.1 i 4.2 przy ciężarówce figurują jako próby M i K w wierszu 14. Nie zaliczają żadnego z poniższych punktów.

Każdy punkt stosujemy do wszystkich 27 wierszy. Jedna sesja to jeden model i jeden problem, np. „05 · tylna burta”. Po sesji w odpowiedniej komórce zostaw wynik, skrót commita i następny krok. Element niepasujący do konstrukcji oznacz „—” z powodem. Kolejność zależy od wyników porównań. Przy zmianie wspólnej receptury Kuźni sprawdź drugi wariant. Punkt zamknij dopiero po rozliczeniu wszystkich wierszy.

- [ ] **4.1 Wierność wyglądu.** Zbierz podpisane źródła dla wariantu z epoki. Zestaw widok boczny i po skosie w tej samej perspektywie. Sprawdź proporcje, obrys, rozstaw okien i kół, kształt dachu, zabudowę oraz oznaczenia. Rozstrzygnij znaki zapytania w tabeli. Bez wzorca zostaw ocenę otwartą.
- [ ] **4.2 Bryła i części nadwozia.** Popraw najpierw obrys widoczny z kamery RTS. Rozdziel właściwe dla modelu części, np. kabinę, maskę, błotniki, nadkola, kadłub, dach i podwozie. Sprawdź profil, prześwity i kontakt z podłożem.
- [ ] **4.3 Drzwi i dostęp.** Wymodeluj właściwe skrzydła, klapy, rampy lub pokrywy z grubością, szczelinami, uchwytami i osiami ruchu. W podglądzie sprawdź otwarcie lub przesunięcie bez przenikania. Animacje wejścia w meczu rozlicza 5.5.
- [ ] **4.4 Otwory i szyby.** Zweryfikuj, czy za drzwiami i oknami jest przestrzeń. Wykonaj ościeża, słupki, progi i ramy. Sprawdź przezierność, odbicia oraz widok przez dwie szyby w słońcu i cieniu.
- [ ] **4.5 Wnętrza i obsada.** Dopasuj widoczne podłogi, fotele, deskę i kierownicę lub kokpit. Sprawdź pozycję siedzących postaci, kontakt dłoni i stóp oraz widoczność w czasie ruchu. Skontroluj zgodność z obsadą w grze i unikaj podwójnego wyświetlenia.
- [ ] **4.6 Burty, plandeki i zabudowa.** Wybierz wersję ze źródeł. Sprawdź podłogę, osobne burty, słupki i tył skrzyni. Dla tkanin dopasuj zwis, szwy, załamania i mocowania. Dla sztywnych zabudów oceń panele, wnęki i połączenia. Obejrzyj także od tyłu.
- [ ] **4.7 Wykończenie każdego pojazdu i wariantu.** Przed odbiorem sprawdź kolor i malowanie dla epoki, oznaczenia oraz zabrudzenia typowe dla pojazdu. Zapisz wynik D08–D10 w [macierzy floty](FLOTA-ETAP-4.md). [Kryteria dla śmigłowców i pojazdów naziemnych](DETAL-FLOTY.md#wykończenie-każdego-pojazdu). Po zmianie geometrii powtórz ocenę.
- [ ] **4.8 Ruch, LOD i koszt.** Zestaw automatyczny LOD Godota z oddzielnym GLB podczas jazdy lub lotu. W 23 zestawach obie uproszczone wersje nie mają klipów. Sprawdź ciągłość pozy i obracających się części oraz znikanie wnętrza. Scalaj nieruchome detale na eksporcie. Porównaj grupę na niskich i średnich ustawieniach według „Co porównujemy”.
- [ ] **4.9 Detal w zbliżeniu i w RTS.** [Lista dwunastu kryteriów D01–D12](DETAL-FLOTY.md) rozwija zadania 4.1–4.8. Każde kryterium sprawdzamy osobno. Wynik wpisujemy w [macierzy floty](FLOTA-ETAP-4.md). Jedna sesja to np. D03 dla 01. Zmiana wspólnego materiału wymaga kontroli na drugim wariancie.
- [ ] **4.10 Odbiór.** Dla każdego numeru zapisz kadry przed i po, wynik próby ruchu, koszt i ocenę Dawida. Odśwież galerię z trzech stron. Sprawdź audyt zasobów, osadzenie, test meczu i zgodność powtórki. Odnotuj brakujące pomiary GPU. Zamknięcie etapu wymaga 27 odebranych wierszy.

### Osobne zadanie graficzne poza licznikiem floty

- [ ] **Piechota.** Wybrać po jednej postaci US i VDV. Dopracować czytelność sylwetek i materiału munduru na tle łąki oraz lasu. Sprawdzić obie w skali gry i na poligonie.

## 5. Animacje i zachowanie w ruchu

- [ ] **5.1 Krok.** Na jednej postaci dopasować tempo klipu marszu do przemieszczenia. W Kuźni Animacji sprawdzić znaczniki kontaktu stóp. Porównać przesuwanie się podeszwy na płaskim odcinku.
- [ ] **5.2 Zmiany tempa.** W jednej drużynie wygładzić przejście postój–marsz–bieg–postój. Porównać krótkie przestawienie i długi ruch. Sprawdzić, czy członkowie drużyny nie maszerują idealnie równo.
- [ ] **5.3 Daleka piechota.** Zestawić obecną pauzę animacji powyżej 280 m z rzadszą aktualizacją pozy. Zmierzyć czas CPU i sprawdzić powrót kamery bez skoku pozy.
- [ ] **5.4 Pojazdy.** Na jednym pojeździe dopasować obrót kół do przebytej drogi. Sprawdzić ruszanie, skręt i zatrzymanie na tym samym fragmencie powtórki.
- [ ] **5.5 Wsiadanie.** Przejrzeć jeden cykl podejścia, wejścia i przerwania wsiadania. Poprawić najbardziej widoczny przeskok i porównać liczbę widocznych osób ze stanem symulacji.

## 6. Czytelność sterowania i efektów

- [ ] **6.1 Zaznaczenie.** Porównać obrys grupy na jasnej drodze i w cieniu lasu. Upewnić się, że nie zasłania sylwetek przy zbliżeniu.
- [ ] **6.2 Ruch.** Ujednolicić podgląd celu i kolejki ruchu na jednym przykładzie grupowym. Porównać zapowiedź z miejscem zatrzymania i sprawdzić anulowanie.
- [ ] **6.3 Symbole.** Dostroić przejście od widocznego modelu do symbolu przy zmianie zoomu. Sprawdzić nakładanie się etykiet w zatłoczonej wiosce.
- [ ] **6.4 Kurz.** Przetestować krótki efekt za jednym pojazdem na suchej drodze. Ograniczyć liczbę cząstek, sprawdzić zanik na mokrej nawierzchni i koszt przy kilku pojazdach.

## 7. Sprawdzenie całości po większej zmianie

- [ ] **7.1 Ustawienia.** Powtórzyć trasę 1.2 na dwóch sąsiednich poziomach jakości. Sprawdzić przełączanie w obie strony i skorygować jeden najbardziej kosztowny parametr.
- [ ] **7.2 Eksport.** Sprawdzić w wyeksportowanej scenie odczyt `surface-index.png` oraz `hydrology.png` z `environment_query.gd`. Godot zgłaszał ostrzeżenia przy uruchomieniu ze źródeł. Porównać próbki podłoża w tych samych punktach mapy.
- [ ] **7.3 Mecz kontrolny.** Uruchomić test sceny Match i porównanie powtórki z Lab według [README](../README.md). Po zmianach modeli dołączyć audyt poligonu. Zapisać wyniki przy ocenianym zadaniu.
- [ ] **7.4 Odbiór.** Zestawić trzy kadry z 1.1 i koszt klatki z 1.4. Odnotować, co zostaje, co wymaga korekty i który pojedynczy problem najbardziej przeszkadza w następnej rozgrywce.

## Odtwarzanie kadrów 1.1

Z katalogu WWIII po wypieku i imporcie. Ustaw `GODOT` na Godota 4.6.3, np. `export GODOT="$PWD/.cache/godot46/godot"`. Do zapisu PNG potrzebny jest ekran. Poniższe polecenie odtwarza bazę OpenGL. Do osobnego pomiaru Forward+ zamień `--rendering-method gl_compatibility --rendering-driver opengl3` na `--rendering-driver vulkan`. Stały krok 30 Hz stabilizuje czas animacji i nie służy do mierzenia FPS.

```bash
set -e
out=$(mktemp -d)
for run in A B; do
  "$GODOT" --path . --rendering-method gl_compatibility --rendering-driver opengl3 --audio-driver Dummy --fixed-fps 30 --disable-vsync --single-window --resolution 1280x720 \
    -s godot/tests/graphics_frames.gd -- --graphics srednie --frames "$out/$run"
done
.cache/venv/bin/python godot/tests/compare_frames.py "$out/A" "$out/B" --repeat --sheet "$out/porownanie.png"
echo "$out"
```

- Skrypt korzysta z poligonu, terenu i kamery Waldpass. Zapisuje trzy PNG i `cameras.json`. W trybie `--headless` powstaje tylko JSON. Dla każdej kamery śledzimy rzut trzech punktów gruntu w logicznych współrzędnych widoku Godota.
- Do porównania dwóch wersji uruchom skrypt Pythona bez `--repeat`. Podaj katalogi przed zmianą i po niej. Przy celowej zmianie geometrii terenu sprawdź najpierw, czy nadal pasują punkty odniesienia.
- Kuźnia dostarcza odczyt obrazu, luminancję i filtr różnic 3×3 z `Skills/modern-pixel/tools/check_shaders_godot.py`. Przy powtórzeniu tego samego ujęcia sygnalizujemy średnią różnicę powyżej 2/255 lub ponad 1% powierzchni z różnicą powyżej 10/255 po odfiltrowaniu cienkich krawędzi. To wstępne progi dla tej sceny.
- Przy ocenie sprawdź, czy kontur pojazdu pozostaje czytelny na łące i pod drzewami ([WARNO](https://store.steampowered.com/app/1611600/)) i czy z góry widać odstępy w drużynie oraz ślady ruchu na gruncie ([Company of Heroes 3](https://store.steampowered.com/app/1677280/)).

### Wynik 1.1 — 14 grudnia 2026

[Wieś](baselines/graphics/village.webp) · [Skraj lasu](baselines/graphics/forest.webp) · [Drużyna i transport](baselines/graphics/squad.webp) · [Projekcje](baselines/graphics/cameras.json)

Godot 4.6.3, Compatibility, Mesa llvmpipe, ustawienia średnie, okno 1280 × 720, obraz gry 1152 × 720. Dwa niezależne uruchomienia dały identyczne pliki PNG (SHA-256) dla wszystkich trzech kamer. Dziewięć rzutów punktów gruntu zgadza się też z próbą bez okna. WebP służą do oglądania. Do pomiarów generuj PNG z tego samego renderera.

W trybie zgodności Godot zastępuje FSR2 skalowaniem dwuliniowym. Przerwano próby programowego Vulkan przed pierwszym zapisem PNG. Na sprzętowym GPU sprawdzić osobno jasne plamy na łące i ciemne cienie przy ciężarówce. Ocena wizualna Dawida pozostaje otwarta.

### Wynik 2.1 — trawa i mokry grunt

[Porównanie PRZED/PO](baselines/graphics/grass-2-1.webp) z ustawieniami 1.1. Baza `46889c9`, wynik `ab360b0`. Na średnich ustawieniach zachowaliśmy 7 źdźbeł na kępkę i rozstaw 1,85 m. Okrągły obszar zamiast kwadratu usuwa narożniki. Uproszczone źdźbła i poprawione osadzenie wykorzystują ten sam teren. Dodatkowo ograniczyliśmy refleksy na suchych łąkach.

| Ustawienia | Kępki | Trójkąty całej warstwy |
|---|---:|---:|
| Baza, wszystkie | 12 544 | 263 424 |
| Niskie | 9 856 | 49 280 |
| Średnie | 9 856 | 68 992 |
| Wysokie i ultra | 9 856 | 206 976 |

Test `"$GODOT" --headless --path . -s godot/tests/grass_budget.gd` sprawdza zmianę jakości w obie strony, geometrię, wypełnienie obszaru do 102 m, kotwiczenie i ukrycie w szerokim planie. Przeszedł też test Match i porównanie Godot–Lab (213 klatek w obu przebiegach, zgodny SHA-256). Redukcja o 73,8% dotyczy trójkątów trawy na średnich ustawieniach. Pomiar GPU i ocena na Vulkanie pozostają otwarte.

[Przesunięcie kamery](baselines/graphics/grass-pan.webp) obejmuje sześć kadrów drużyny co 0,65 m w osi X przy odległości 15 m. W tej próbie nie widać regularnej kratki. Pełny przejazd ze zmianą zoomu pozostaje w 1.2.

### Wynik 1.2 i 2.2 — oddalenie nad wioską

[Porównanie z maską zmian](baselines/graphics/zoom-2-2.webp). Poprzednio cała trawa znikała przy 320 m. Teraz od 160 do 320 m płynnie zmniejszamy źdźbła, zachowując pozycje korzeni. MultiMesh znika przy 320 m. Dystans oznacza odległość kamery od punktu skupienia.

W 14 ujęciach porównaliśmy warstwę trawy z identycznym przejazdem bez niej, korzystając z odczytu i luminancji Kuźni oraz progu RGB z jej testu zanikania. W bazie `f3a04a6` przy 319 m trawa zmieniała 1105 pikseli powyżej progu 12/255. Po zmianie przy 319 m cały obraz odpowiada próbie bez trawy. Przy 320, 321, 360 i 420 m różnica liczników wynosi zero wywołań i zero prymitywów. Przy 319 m pozostaje jedno wywołanie i 68 992 trójkąty. Do 160 m zachowano obraz bazowy. Oba nowe przebiegi dały identyczne obrazy w 14 punktach. Test budżetu sprawdził również przybliżanie. Match i porównanie z Lab przeszły (213 klatek).

Warunki jak w 1.1, OpenGL i średnie ustawienia. Liczniki dotyczą widocznej geometrii. Pomiar czasu GPU, ocena Vulkan i płynności ruchu na sprzęcie pozostają otwarte.

Z katalogu WWIII z ustawionym `GODOT` i ekranem jak w 1.1:

```bash
set -e
out=$(mktemp -d)
zoom() {
  "$GODOT" --path . --rendering-method gl_compatibility --rendering-driver opengl3 --audio-driver Dummy \
    --fixed-fps 30 --disable-vsync --single-window --resolution 1280x720 \
    -s godot/tests/graphics_frames.gd -- --graphics srednie "$@"
}
zoom --zoom --frames "$out/A"
zoom --zoom --frames "$out/B"
zoom --zoom --without-grass --frames "$out/off"
.cache/venv/bin/python godot/tests/check_grass_zoom.py "$out/A" "$out/off" --repeat "$out/B"
"$GODOT" --headless --path . -s godot/tests/grass_budget.gd
```

Dla obrazu sprzed zmian można dodać do testu Pythona `--before KATALOG` z przebiegiem bazowym. Do oglądania trasy zamiast zapisu PNG służy `zoom --zoom-play --frames "$out/play"` (195 pozycji od 32 do 420 m co 2 m, zapisuje kamery). Pełną trasę sprawdzono bez okna, a renderowane próby wykorzystały 14 punktów kontrolnych.

### Wynik 2.3 — lipy na skraju lasu

[Skraj lasu przed i po](baselines/graphics/forest-2-3.webp) · [Trzy poziomy szczegółowości przy 0°](baselines/graphics/linden-2-3.webp)

W generatorze Kuźni przenieśliśmy część budżetu z drobnych gałązek na liście. Mniejsze skupiska liści podążają za gałęziami. Dla obu wariantów osobno dopasowaliśmy jasność do atlasu. Świerki zachowały poprzednią recepturę.

| Lipa | Trójkąty z bliska | Trójkąty na średnim dystansie | Jasność 3D / karty / atlas po zmianie | Największa różnica między poziomami przy tym samym kącie |
|---|---:|---:|---:|---:|
| Letnia | 10 036 → 9391 | 7172 → 3807 | 30,9 / 31,7 / 31,3 | 16,8 → 6,4 |
| Jesienna | 9976 → 9511 | 7012 → 3587 | 56,7 / 56,0 / 56,1 | 22,8 → 7,6 |

Atlas nadal kosztuje dwa trójkąty. Jasność w skali 0–255 uśredniamy po całym drzewie bez tła i po czterech kierunkach (0°, 45°, 90°, 135°). Kamera ortograficzna utrzymuje tę samą skalę. To próbki obrotu, więc między nimi wciąż mogą wystąpić skoki. Z bliska pozostają widoczne kanciaste skupiska. Większy obrys korony może zwiększać koszt cieniowania pikseli. Pomiar FPS na GPU i kontrola w Forward+ pozostają otwarte.

Z katalogu WWIII wykonaj pierwszy pomiar na `31be315` z odpowiadającym mu wypiekiem, drugi na `afe4a37` lub późniejszym. Przy istniejącej mapie wypiek roślinności odświeża pierwsza komenda. Dla kolejnego pomiaru zmień katalog wyjściowy na `/tmp/lipy-po`.

```sh
python godot/waldpass/source/bake.py --vegetation-only --skills ../Skills
godot --rendering-method gl_compatibility --rendering-driver opengl3 --audio-driver Dummy --fixed-fps 30 --disable-vsync --single-window --path . --resolution 640x400 -s godot/tests/tree_views.gd -- /tmp/lipy-przed tree6 tree7
python godot/tests/compare_trees.py /tmp/lipy-przed /tmp/lipy-po --sheet /tmp/lipy.webp --angle 0
```

Godot 4.6.3, OpenGL przez llvmpipe. Po ponownym wypieku obu lip wszystkie 24 obrazy były identyczne. Kolejny eksport wykorzystał zapisane modele. Test meczu przeszedł, a powtórka zgadzała się z Lab przez 213 klatek.

### Wynik 2.4 — zasięg cieni przy skraju lasu

[Porównanie czterech ujęć](baselines/graphics/shadows-2-4.webp). Dawid zaakceptował etap 2.3. W Waldpass na średnim poziomie cieni dwie kaskady obejmują 160 m przy odległości kamery od celu do 65 m. Pomiędzy 65 a 100 m funkcja `smoothstep` wydłuża zasięg do dotychczasowych 220 m. Zmiana działa również po przełączeniu jakości w menu. Pozostałe poziomy zachowują swoje ustawienia.

| Kamera | Zasięg | Prymitywy w przebiegu cieni przed → po | Zmiana |
|---|---:|---:|---:|
| 62 m | 160 m | 6 689 466 → 5 212 630 | −22,1% |
| 82,5 m | 190 m | 6 331 727 → 5 891 819 | −6,9% |
| 100 m | 220 m | 5 079 472 → 5 079 472 | 0% |
| 145 m | 220 m | 3 881 308 → 3 881 308 | 0% |

Dla każdej pozycji kamery zapisujemy pięć klatek porównawczych obejmujących ustawienie gry, zasięgi 220, 190 i 160 m oraz wyłączone cienie. Dla każdego piksela mierzymy dodatni spadek luminancji względem ujęcia bez cieni narzędziem Kuźni. Sumę mniejszych wartości z pary przed i po dzielimy przez sumę dla 220 m. Przy 62 m w tych samych miejscach zostało 93,2% przyciemnienia, przy 82,5 m 88,4%. Na zbliżeniu wciąż widać cienie przy pniach i na drodze. Przy 100 m skrócony zasięg 190 m zachowywał tylko około jednej czwartej przyciemnienia w tych samych pikselach, dlatego pełny zasięg wraca już przy 100 m.

Godot 4.6.3, OpenGL przez llvmpipe. Licznik obejmuje geometrię przebiegu cieni. Pomiar czasu klatki na sprzętowym GPU i kontrola migotania przy ciągłym ruchu kamery w Forward+ pozostają otwarte. Przeszły testy zmiany ustawień, odległości kamery, meczu i zgodności powtórki z Lab (213 klatek).

```sh
godot --headless --path . -s godot/tests/shadow_range.gd
godot --rendering-method gl_compatibility --rendering-driver opengl3 --audio-driver Dummy --fixed-fps 30 --disable-vsync --single-window --path . --resolution 1280x720 -s godot/tests/graphics_frames.gd -- --graphics srednie --shadow-test --frames /tmp/cienie
python godot/tests/compare_shadows.py /tmp/cienie --sheet /tmp/cienie.webp
```

### Wynik 3.1 — łąka i mokry grunt

[Porównanie z bliska, z góry i przy leśnej drodze](baselines/graphics/meadow-3-1.webp). Dawid zaakceptował etap 2.4. Na polu wokół (1090, 781) maska działki moduluje teraz barwę istniejącej faktury trawy. Wzór gruntu w skali 31 m oraz drobniejsze plamy 4,2 i 1,8 m różnicują suche miejsca i pasy koszenia. Maska wilgotności ogranicza żółknięcie. Materiał jest wspólny dla działek na mapie.

W narzędziu porównawczym użyliśmy luminancji Kuźni. W stałych wycinkach pola rozstęp między 10. a 90. percentylem jasności wzrósł z 12,8 do 19,4 przy 22 m oraz z 11,2 do 19,6 przy 185 m w skali 0–255. Z góry nadal można rozpoznać kierunek koszenia.

W wycinku leśnej drogi policzyliśmy piksele o jasności powyżej 65 z przewagą niebieskiego nad czerwonym powyżej 12. Baza dała 2344, próba z wyłączoną warstwą kałuż 613, a wersja z bardziej szorstkimi odbiciami na porowatym gruncie 706. Wskaźnik obejmuje również inne chłodne fragmenty kadru. Na asfalcie i w najbardziej mokrych miejscach pozostały dotychczasowe odbicia.

W obu wersjach kod shadera zawiera 18 wywołań `texture()`. Nie dodaliśmy tekstur ani geometrii. Test budżetu trawy, test meczu i porównanie 213 klatek z Lab przeszły. Obrazy pochodzą z Godota 4.6.3 na llvmpipe. Na sprzętowym GPU pozostaje sprawdzić czas renderowania i kolorystykę w Forward+.

Pierwszy kadr zestawu pochodzi z wersji `bdf3734`. Uruchom polecenie renderowania raz dla tej wersji z katalogiem `/tmp/laka-przed`, potem dla `b4a4a4f` z katalogiem `/tmp/laka-po`. Porównanie wykonaj na nowszej wersji.

```sh
godot --rendering-method gl_compatibility --rendering-driver opengl3 --audio-driver Dummy --fixed-fps 30 --disable-vsync --single-window --path . --resolution 1280x720 -s godot/tests/graphics_frames.gd -- --graphics srednie --meadow --frames /tmp/laka-przed
python godot/tests/compare_frames.py /tmp/laka-przed /tmp/laka-po --sheet /tmp/laka.webp
```

### Wynik 3.2 — żwirowe pobocza

[Zakręt z dwóch wysokości i droga kontrolna](baselines/graphics/shoulder-3-2.webp). Dawid zaakceptował etap 3.1. Na zakręcie (1477, 1009) sprawdziliśmy zasięg żwiru w ujęciach z odległości 14 i 74 m. Pierwszy wariant tworzył jasną obwódkę. W wybranej wersji bliżej trawy pas rozpada się na nieregularne plamy. Detal zanika wraz z oddaleniem kamery.

Materiał terenu korzysta z istniejącej maski żwiru i sprawdza sąsiedztwo asfaltu dodatkowym odczytem drugiego poziomu mipmapy w części pikseli. Zmiana obejmuje wspólny materiał mapy. Przy asfalcie dochodzi obliczenie drobnego szumu. Bez nowych tekstur i geometrii. Środek przejścia asfaltu pozostaje na wartości maski 0,5. Porównanie SHA-256 przed i po potwierdziło identyczność plików `world.json`, `terrain-mask.png`, `surface-index.png` oraz `heights.f32` w katalogu wypieku. Test zgodności kontraktu, test meczu i 213 klatek powtórki z Lab przeszły.

W trzech stałych wycinkach zbliżenia średnia luminancja według narzędzia Kuźni zmieniła się odpowiednio z 52,7 na 52,6 na asfalcie, z 64,6 na 75,5 na poboczu i z 46,8 na 45,9 w trawie. Kontrolne ujęcia drogi gruntowej są identyczne bajt po bajcie. Godot 4.6.3, OpenGL przez llvmpipe. Koszt na GPU i stabilność detalu podczas jazdy kamery w Forward+ pozostają do sprawdzenia.

Powtórz renderowanie na `8ba80ae` i `26a1d6d`, zmieniając katalog drugiego przebiegu na `/tmp/zakret-po`. Uruchom porównanie na nowszej wersji.

```sh
godot --rendering-method gl_compatibility --rendering-driver opengl3 --audio-driver Dummy --fixed-fps 30 --disable-vsync --single-window --path . --resolution 1280x720 -s godot/tests/graphics_frames.gd -- --graphics srednie --shoulder --frames /tmp/zakret-przed
python godot/tests/compare_frames.py /tmp/zakret-przed /tmp/zakret-po --sheet /tmp/zakret.webp
python godot/waldpass/source/contract_sync.py --check
```

### Wynik 3.3 — tynk, dachówki i gont

Dawid zaakceptował etap 3.2. [Porównanie domów](baselines/graphics/houses-3-3.webp) obejmuje Haus an der Linde i Passmeisterhaus z 19 m oraz wspólny widok z 42 m. Wersje `8b3205b` i `5ba860a`. Test `house_finish.gd` potwierdził zachowanie liczby powierzchni, trójkątów i tekstur koloru scalonych modeli. Odświeżenie fasad zmieniło w manifeście wyłącznie profile wykończenia tych domów. Kontrakt, test meczu i powtórka 213 klatek przeszły. Ocena Dawida i pomiar GPU pozostają otwarte. [Dokumentacja zmian](GRAFIKA-WALDPASS.md) zawiera sposób wypieku i porównania przez `--houses`.

### Wynik 3.4 — światło rozproszone

Dawid zaakceptował etap 3.3. [Porównanie oświetlenia](baselines/graphics/lighting-3-4.webp) obejmuje drużynę przy Haus an der Linde, boczną ścianę w słońcu i skraj lasu. Z dwóch prób wybraliśmy B. Mediana jasności gruntu w cieniu wzrosła z 0 do 18,9, a tynku w słońcu zmieniła się z 194,7 na 194,9. Pozycja i energia słońca są takie same. W [dokumentacji](GRAFIKA-WALDPASS.md) zapisano oba warianty i pomiary.

Porównaj `ca33aaa` i `708bb0c` zgodnie z procedurą 1.1, dodając `--lighting` po `--graphics srednie` i pomijając `--repeat` przy porównaniu różnych wersji. Na sprzętowym GPU sprawdź w Forward+ cienie pod balkonem i fakturę tynku. Ocena Dawida pozostaje otwarta.

### Archiwum · próba M — materiały ciężarówki

Dawid zaakceptował etap 3.4. [Porównanie ciężarówki](baselines/graphics/truck-4-1.webp) obejmuje zbliżenie w słońcu, częściowy cień domu oraz wysokość kamery RTS. Model zachował 32 powierzchnie, 9384 trójkąty i dane dziewięciu animacji. Warianty serwisowy i dowódczy pozostały bez zmian. Test materiałów, audyt zasobów, osadzenie na poligonie, test meczu i powtórka 213 klatek przeszły. Na GPU pozostaje sprawdzić koszt shadera i stabilność detalu podczas jazdy.

Porównaj `5fa21ca` i `3ce76be` według procedury 1.1 z parametrem `--truck`. Przed każdym przebiegiem zaimportuj model przez `godot --headless --path . --import`. [Dokumentacja](GRAFIKA-WALDPASS.md) zawiera parametry materiałów i przepis na samodzielny wypiek ciężarówki.

### Archiwum · próba K — kurz na ciężarówce

Dawid zaakceptował wygląd materiałów próby M. [Trzy kadry przed zmianą i po niej](baselines/graphics/grime-4-2.webp) pokazują efekt wspólnej maski z Kuźni na lakierze, listwie i chlapaczach. Model zachował 32 powierzchnie i 9384 trójkąty. Po filtracji różnic próg testu przekroczyło 1,40% kadru w słońcu, 0,79% w cieniu i 0,11% z kamery RTS. Test materiałów, osadzenie 50 jednostek, 21 kontroli meczu i powtórka 213 klatek przeszły.

Porównaj `e18a913` i `7400be1` z parametrem `--truck` po imporcie zasobów. [Dokumentacja](GRAFIKA-WALDPASS.md) zawiera przepis na wypiek maski. Pozostają ocena Dawida i pomiar kosztu na sprzętowym GPU.

### Etap 14 — jednostki z Kuźni Replik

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

Kolejność dalej: działa (D-30, ZU-23, haubica USA), reszta WDW, żołnierze USA z bronią, pojazdy i śmigłowce, cywilne auta.

