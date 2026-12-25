# Plan animacji pojazdów

Lista braków jest w `LISTA-ANIMACJI.md` (punkty 8 i 9). Tu jest kolejność, sposób i sprawdzanie. Bez zmian w źródłach wypieku, umowie mapy i siatce widoczności.

## Dlaczego

Koła robią dziś zawsze jeden obrót na 1,6 s, czyli około 2 m/s, niezależnie od prędkości. Pojazd jadący szybciej ślizga się po ziemi, a cofający kręci kołami do przodu. Widać to przy każdym ruchu, więc od tego trzeba zacząć.

## Etap 1. Koła i gąsienice

- **Co:** obrót z przebytej drogi, cofanie, skręt przednich kół, różna prędkość gąsienic w zakręcie i obrocie w miejscu.
- **Z czego:** węzły `wheel_*`, `hub_f_l/r`, ogniwa `link_*`, klipy `turn` i `track_cycle_l/r`. `UnitView._loop("drive")` zastępuje ruch liczony z drogi, tak jak już działa w `TowedGun`.
- **Sprawdzenie:** test porównuje drogę obwodu koła z drogą pojazdu; poślizg do 5%, przy cofaniu znak ujemny, w zakręcie zewnętrzna gąsienica szybsza.

## Etap 2. Zawieszenie

- **Co:** każde koło trzyma się gruntu osobno, przysiad przy ruszaniu, nurkowanie przy hamowaniu, przechył w zakręcie.
- **Z czego:** wysokość terenu pod węzłami `hub_*`, sprężyna z tłumieniem na kadłubie. Bez silnika fizyki.
- **Sprawdzenie:** koło nie dalej niż 3 cm od gruntu w zakresie skoku, brak drgań na postoju.
- **Uwaga:** próbkowanie terenu tylko dla pojazdów w ruchu i blisko kamery.

## Etap 3. Załoga

- **Co:** kierowca z dłońmi na kierownicy, dowódca w otwartym włazie, który chowa się pod ostrzałem.
- **Z czego:** gniazda `socket_driver` i `socket_passenger`, wsiadanie z `Boarding`, pozy przez Kuźnię Ruchu: ze zdjęciem, kartą i audytem.
- **Sprawdzenie:** audyt anatomii i kontrola, czy głowa i łokcie nie przechodzą przez dach ani drzwi.

## Etap 4. Drzwi, silnik, dym

- **Co:** drzwi UAZ-a, burty i tylne włazy przy wsiadaniu, drżenie silnika i spaliny, granaty dymne.
- **Z czego:** `door_front_l/r`, `exhaust_puff`, `socket_exhaust`, klip `smoke_grenade`, `smoke_can_l/r`. Burty ciężarówek i włazy BTR-D oraz BMD trzeba najpierw sprawdzić w modelach; bez osobnej części czekają na nowy model.
- **Sprawdzenie:** drzwi są otwarte, gdy przechodzi przez nie człowiek, i zamknięte podczas jazdy.

## Etap 5. Uszkodzenia

- **Co:** przebita opona, zerwana gąsienica, wybuch amunicji. Dziś każdy pojazd ginie tak samo.
- **Z czego:** `damage`, `destroy`, rozrywanie modelu na części z `war_wear/ruin.gd`. Rodzaj wynika ze stanu z symulacji; gra nie zmyśla usterki, której symulacja nie zna.
- **Sprawdzenie:** ten sam stan symulacji daje ten sam obraz, także po powtórce.

## Etap 6. Śmigłowce

- **Co:** upadek z obrotem i odłamaną belką, strzelec w drzwiach, ugięcie podwozia przy lądowaniu.
- **Sprawdzenie:** wrak kończy na ziemi tam, gdzie wskazuje symulacja; strzelec przechodzi audyt anatomii.

## Zasady wspólne

- Ruch liczy się z drogi i czasu gry, więc zgadza się przy każdym tempie.
- Każdy etap ma test liczbowy i film poklatkowy obejrzany przed zatwierdzeniem.
- Koszt procesora mierzony przed i po, na pełnej mapie. Daleko od kamery zostaje tylko obrót kół. Wydajność na karcie graficznej trzeba sprawdzić na prawdziwym komputerze.
- Wzorem są nagrania prawdziwych pojazdów: przysiad, przechył i skok zawieszenia.
