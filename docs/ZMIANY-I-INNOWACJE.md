# Zmiany i innowacje, 22–25 grudnia 2026

Przegląd 62 commitów, od `8659d53` do `b9c8cf8`. Praca innych sesji i Codexa nie jest tu wliczona. Stan gałęzi z 26 grudnia.

## Gdzie to jest

| Gałąź (repo WWIII) | Co zawiera |
|---|---|
| `main` | 56 commitów: wszystko do `efe037c`, czyli krajobraz, walka, interfejs, modele, transport, obsługa broni |
| `claude/magical-fermat-xym88s` (robocza) | to samo oraz 6 nowszych: **postój z życiem, płynność ruchu i Kuźnia Ruchu** |

**W repozytorium Kuźni (Skills) nie ma żadnego mojego commita.** Narzędzia dla Kuźni leżą w WWIII i czekają na przeniesienie; lista jest w [DO-PRZEKAZANIA.md](DO-PRZEKAZANIA.md).

W dalszej części wszystko jest na `main`, chyba że przy punkcie stoi **[robocza]**.

## Najważniejsze innowacje

Rozwiązania, które przydadzą się także w następnych grach.

1. **Kuźnia Ruchu [robocza].** Poza powstaje ze zdjęcia prawdziwego człowieka: program sam ją dopasowuje, sprawdza stawy, chwyt i równowagę, a pamięć miar blokuje pogorszenie. Opis: [KUZNIA-RUCHU.md](KUZNIA-RUCHU.md).
2. **Warstwa póz nad klipami.** Jeden zestaw ruchów działa na każdym żołnierzu i z każdą bronią, bez ponownego wypieku modeli. Kod: `SoldierPose.gd`, `SoldierActs.gd`, `SquadLife.gd`.
3. **Obsługa broni w rytmie symulacji.** Ruch ładowniczego wynika z czasu do następnego strzału, więc pocisk jest na miejscu przy każdym tempie gry i w pauzie. Kod: `GunCrew.gd`, `WeaponTeam.gd`.
4. **Droga z Kuźni Replik do gry.** Model o 168 tys. trójkątów staje się postacią o 36 tys., z jednym atlasem tekstur i kompletem klipów. Kod: `bake_replica_soldier.py`, `replica_pack.py`, `replica_vehicle.py`.
5. **Leje jako zagłębienia terenu.** Wypiek mapy się nie zmienia, a gęsta siatka powstaje tylko pod lejem. Lej daje osłonę także w symulacji. Kod: `terrain_mesh.gd`, `war_wear/pits.gd`.
6. **Niszczenie bez osobnych modeli zniszczonych.** Płot rozpada się na własne deski, murek na własne kamienie. Kod: `war_wear/ruin.gd`.
7. **Rośliny z atlasu gałązek.** Drzewa, krzewy, łąka i uprawy są ładniejsze i lżejsze. Kępa zboża ma do 84 trójkątów zamiast 1600–3500. Kod: `landscape_look/crowns.gd`, `field_rows.gd`.
8. **Ślady wojny i użytkowania liczone w shaderach.** Tynk, dachy, drogi i okna niszczeją bez dodatkowych tekstur. Kod: `war_wear/`.
9. **Minimapa z danych mapy.** Podkład powstaje przy starcie, więc nowa mapa nie wymaga rysowania go ręcznie. Kod: `MapPicture.gd`.
10. **Jeden wspólny wiatr.** Porusza drzewami, łanami, dymem i chmurami. Kod: `air_life/`, `combat_fx/`.

## Zmiany w grze

### Krajobraz Waldpass
- Niebo z płynącymi chmurami i ich cieniami na dolinie, głębia powietrza, mozaika pól za granicą mapy.
- Łąka z ośmiu gatunków roślin, uprawy w rzędach, drzewa w każdym wieku, gęste zarośla.
- Potoki z nurtem i pianą, jeziora z falą i odbiciem nieba, mgła nad wodą.
- Skały z ławicami i pęknięciami, murki z polnych kamieni o wysokości osłaniającej klęczącego.
- Wieś porzucona w pośpiechu po ostrzale: leje, gruz, uszkodzone domy i drogi, porzucone rzeczy.

### Walka i niszczenie
- Nowe smugacze, rakiety, wybuchy, zasłony dymne, płonące wraki i kurz. Dym rozwiewa lekki wiatr.
- Pociski haubic zostawiają leje, rozrywają płoty i murki, przewracają drzewa i odrzucają auta. Moździerze zostawiają tylko osmalenie.

### Interfejs
- Minimapa z rozkazami i alarmami, panel rozkazów w kolumnach, komunikaty o stratach, skróty pod F1.
- Symbole jednostek rozsuwają się, zamiast się zasłaniać.

### Modele z Kuźni Replik
- 51 postaci w 23 drużynach USA i WDW, bez powtórzeń w drużynie: różne twarze, wzrost, nakrycia głowy, buty i zabrudzenie.
- 27 pojazdów, śmigłowców i dział, budowanych z rysunków i zdjęć, ze wspólnym kamuflażem, kurzem i zaciekami.
- Broń strzelecka i zespołowa, w tym RPG-16 noszony przez jednego strzelca w drużynie.
- Auta cywilne, ciągnik, przyczepy i wystrój 28 typów budynków, a do tego nowe ikony jednostek.

### Żołnierze
- **Strach:** kulenie się po wybuchu, padanie, panika, czołganie. Każdy ma własną odwagę, więc nie robią tego samego naraz.
- **Osłona:** siadanie plecami do muru, wyglądanie nad nim i zza rogu.
- **Ranni:** kolega odciąga rannego spod ognia i opatruje.
- **Transport:** wsiadanie przez burtę, siedzenie na ławkach, zeskok, bieg do śmigłowca, broń na plecach.
- **Obsługa broni:** działa, moździerze, TOW i Fagot. Po stracie celowniczego broń przejmuje następny.
- **Postój [robocza]:** papieros, rozmowa, jedzenie, drzemka, mapa i inne drobne czynności; reszta oddziału trzyma wartę.
- **Płynność [robocza]:** ślizganie stóp w biegu spadło z 1,93 do 0,49 m/s, w chodzie z 1,01 do 0,02 m/s.

### Zasady gry i symulacja
- **Holowanie dział:** nowa zasada, wcześniej jej nie było. Pojazd z działem jedzie z 75% prędkości, a działo na haku nie strzela.
- **Broń zespołowa w pojazdach:** moździerze, wyrzutnie i przeciwlotnicy mogą teraz wsiadać.
- **Leje:** duże dają piechocie osłonę, tak samo obu stronom.
- **AI:** w trybie Conquer holuje działa i dowozi zespoły broni.
- **Balans:** w 8 meczach kontrolnych AI kontra AI wygrywała ta sama strona co przed zmianą AI. To mała próba.

### Naprawione błędy
- „Jedź i wysadź" wysadzało ludzi w bazie, a pojazd odjeżdżał pusty; ginęły też kolejne punkty trasy.
- Drużyna po wysiadce stała w środku pojazdu.
- Zniesienie rannego z pola kończyło się błędem gry.
- Broń zostawała w dłoni poległego; teraz spada na ziemię.
- Manierka i granat dymny siedziały w nadgarstku, a papieros przed twarzą **[robocza]**.

## Technika w Godocie

- **Osobne moduły:** `combat_fx`, `landscape_look`, `war_wear` i `air_life`, każdy z własnym README.
- **Wydajność:** kadr lasu 3,43 → 2,00 mln trójkątów, cienie w kadrze pól 12,8 → 1,7 mln, start mapy 42,5 → 24,6 s (na programowym Vulkanie).
- **Porównania obrazu:** kadry z tych samych kamer przed zmianą i po niej, w `docs/baselines/graphics`.
- **Testy:** obsługa dział i broni, transport także w prawdziwej rozgrywce, życie oddziału, holowanie, leje, transport AI. Na gałęzi roboczej także postój i anatomia.

## Dla Kuźni

Wszystko poniżej jest w WWIII, a nie w Skills.

| Co | Gdzie | Gałąź |
|---|---|---|
| Wypiek żołnierza, pojazdu, śmigłowca, nakrycia głowy i rekwizytu z repliki | `assets/tools/replica_*.py`, `bake_replica_soldier.py` | `main` |
| Przepisy modeli | `assets/recipes/replicas/` | `main` |
| Skała, łąka, uprawy, drzewa, murki | `godot/landscape_look/` | `main` |
| Ślady ludzi, leje, niszczenie | `godot/war_wear/` | `main` |
| Wiatr, kurz, mgła, cienie chmur | `godot/air_life/` | `main` |
| Kuźnia Ruchu | `godot/tests/pose_*.gd`, `godot/wzory/`, `godot/tools/sprawdz_ruch.sh` | robocza |

## Czego jeszcze nie wiadomo

- **Płynność na prawdziwej karcie graficznej** nie była mierzona. Wszystkie liczby pochodzą z maszyny testowej bez GPU.
- **Naturalność ruchów:** ze zdjęciem porównano 9 z 99. Pozostałe są poprawne anatomicznie.
- **Pojazdy:** koła nie trzymają jeszcze tempa jazdy, nie skręcają i nie cofają. Kolejność prac: [PLAN-ANIMACJI-POJAZDOW.md](PLAN-ANIMACJI-POJAZDOW.md).

## Commit po commicie

„`main`" oznacza, że zmiana jest na obu gałęziach.

| Nr | Data | Commit | Zmiana | Gałąź |
|---:|---|---|---|---|
| 1 | 22.12 | [`8659d53`](https://github.com/DawidWrona92/WWIII/commit/8659d53) | Scalenie pól i zarośli z gałęzią oświetlenia i trawy; stałe kadry do porównań | `main` |
| 2 | 22.12 | [`19a52f6`](https://github.com/DawidWrona92/WWIII/commit/19a52f6) | Niebo z chmurami, głębia powietrza, wrześniowe barwy, gęsta darń | `main` |
| 3 | 22.12 | [`894ab49`](https://github.com/DawidWrona92/WWIII/commit/894ab49) | Cienie dalszych drzew z prostej bryły, porównanie przed i po | `main` |
| 4 | 22.12 | [`2f0d7f5`](https://github.com/DawidWrona92/WWIII/commit/2f0d7f5) | Scalenie równych brzegów łanów z `forge/krajobraz-gra` (praca Kuźni) | `main` |
| 5 | 22.12 | [`873e95e`](https://github.com/DawidWrona92/WWIII/commit/873e95e) | Efekty walki od nowa, skały z fakturą rzutowaną na ściany, łany bez cienia | `main` |
| 6 | 23.12 | [`06b23a2`](https://github.com/DawidWrona92/WWIII/commit/06b23a2) | Słaby wiatr, rozwiewanie dymu, fale na trawie zgodne z wiatrem | `main` |
| 7 | 23.12 | [`5afab9a`](https://github.com/DawidWrona92/WWIII/commit/5afab9a) | Liście na dalekich koronach, prosty cień żywopłotów | `main` |
| 8 | 23.12 | [`c7617fc`](https://github.com/DawidWrona92/WWIII/commit/c7617fc) | Interfejs meczu: minimapa, panel rozkazów, symbole bez nakładania | `main` |
| 9 | 23.12 | [`e900063`](https://github.com/DawidWrona92/WWIII/commit/e900063) | Wieś opuszczona w pośpiechu po nawale artyleryjskiej | `main` |
| 10 | 23.12 | [`4aec109`](https://github.com/DawidWrona92/WWIII/commit/4aec109) | Wiatr w drzewach i łanach, kurz z dróg, mgła nad wodą, dym nad domami | `main` |
| 11 | 23.12 | [`ee89983`](https://github.com/DawidWrona92/WWIII/commit/ee89983) | Woda z nurtem i falą, głazy w skale ścian, liście na krzewach | `main` |
| 12 | 23.12 | [`3c108b0`](https://github.com/DawidWrona92/WWIII/commit/3c108b0) | Łąka z ośmiu gatunków roślin | `main` |
| 13 | 23.12 | [`3d6db09`](https://github.com/DawidWrona92/WWIII/commit/3d6db09) | Uprawy na płatach, lżejsze krzewy, nowe skałki, strefa ostrzału liczona z zabudowy | `main` |
| 14 | 24.12 | [`0a4e2d1`](https://github.com/DawidWrona92/WWIII/commit/0a4e2d1) | Drzewa i krzewy z gałązek, gęste zarośla | `main` |
| 15 | 24.12 | [`3e0b1ef`](https://github.com/DawidWrona92/WWIII/commit/3e0b1ef) | Drzewa w każdym wieku, murki z polnych kamieni | `main` |
| 16 | 24.12 | [`cdafcb3`](https://github.com/DawidWrona92/WWIII/commit/cdafcb3) | Cienie chmur, płynące niebo, szybsze wczytywanie mapy | `main` |
| 17 | 24.12 | [`04819c2`](https://github.com/DawidWrona92/WWIII/commit/04819c2) | Leje jako prawdziwe zagłębienia i osłona, pociski niszczą otoczenie | `main` |
| 18 | 24.12 | [`9e0e830`](https://github.com/DawidWrona92/WWIII/commit/9e0e830) | Scalenie wcześniejszego śmigłowca Kiowa, którego brakowało na `main` (cudza praca) | `main` |
| 19 | 24.12 | [`ae900f1`](https://github.com/DawidWrona92/WWIII/commit/ae900f1) | Pierwsi trzej strzelcy WDW z Kuźni Replik i droga z repliki do gry | `main` |
| 20 | 24.12 | [`0a1cf44`](https://github.com/DawidWrona92/WWIII/commit/0a1cf44) | Porządek w planie | `main` |
| 21 | 24.12 | [`31e4089`](https://github.com/DawidWrona92/WWIII/commit/31e4089) | Buchanka UAZ-452A, lista wszystkich replik | `main` |
| 22 | 24.12 | [`195ddc9`](https://github.com/DawidWrona92/WWIII/commit/195ddc9) | Przepisy żołnierzy USA i WDW, broń, własne nakrycia głowy | `main` |
| 23 | 24.12 | [`1fe8d58`](https://github.com/DawidWrona92/WWIII/commit/1fe8d58) | Działa D-30, ZU-23-2 i M102 | `main` |
| 24 | 24.12 | [`f635994`](https://github.com/DawidWrona92/WWIII/commit/f635994) | UAZ-469B w trzech odmianach, M151A2 | `main` |
| 25 | 24.12 | [`4425e62`](https://github.com/DawidWrona92/WWIII/commit/4425e62) | GAZ-66 i M35A2, po trzy odmiany | `main` |
| 26 | 24.12 | [`1632026`](https://github.com/DawidWrona92/WWIII/commit/1632026) | BMD-1, BMD-1K, BTR-D; gąsienice liczone z rozstawu kół | `main` |
| 27 | 24.12 | [`b02bda9`](https://github.com/DawidWrona92/WWIII/commit/b02bda9) | Wspólne wykończenie pojazdów, kamuflaż MERDC, drzwi UAZ-a jako ruchome części | `main` |
| 28 | 24.12 | [`83dde05`](https://github.com/DawidWrona92/WWIII/commit/83dde05) | Wnęka z tyłu BMD-1 i BTR-D | `main` |
| 29 | 24.12 | [`3261e95`](https://github.com/DawidWrona92/WWIII/commit/3261e95) | UH-60A w trzech odmianach, naprawione śmigło ogonowe | `main` |
| 30 | 24.12 | [`4199f98`](https://github.com/DawidWrona92/WWIII/commit/4199f98) | Mi-24D i Mi-8T, radziecki kamuflaż | `main` |
| 31 | 24.12 | [`e39ae05`](https://github.com/DawidWrona92/WWIII/commit/e39ae05) | AH-1S, OH-58A, CH-47C | `main` |
| 32 | 24.12 | [`cdb5d13`](https://github.com/DawidWrona92/WWIII/commit/cdb5d13) | Poprawiony dziób AH-1S | `main` |
| 33 | 24.12 | [`ed62bdf`](https://github.com/DawidWrona92/WWIII/commit/ed62bdf) | Auta cywilne i ciągnik, kolory rozdzielane po miejscu | `main` |
| 34 | 24.12 | [`b208ece`](https://github.com/DawidWrona92/WWIII/commit/b208ece) | Wystrój 28 typów budynków: rynny, okna, belki, detale kościoła i szkoły | `main` |
| 35 | 24.12 | [`53ec391`](https://github.com/DawidWrona92/WWIII/commit/53ec391) | Przyczepa rolnicza z drewnem i ze słomą | `main` |
| 36 | 24.12 | [`13e82dd`](https://github.com/DawidWrona92/WWIII/commit/13e82dd) | Ikony pojazdów i śmigłowców z nowych modeli | `main` |
| 37 | 25.12 | [`351f743`](https://github.com/DawidWrona92/WWIII/commit/351f743) | Przepisy wszystkich żołnierzy, broń zespołowa rozstawiana i niesiona | `main` |
| 38 | 25.12 | [`7ac68ed`](https://github.com/DawidWrona92/WWIII/commit/7ac68ed) | Obsługa rozstawionej broni nie trzyma karabinu | `main` |
| 39 | 25.12 | [`2ca70b2`](https://github.com/DawidWrona92/WWIII/commit/2ca70b2) | Tynk domów bez powtarzających się plam | `main` |
| 40 | 25.12 | [`4eeb2f8`](https://github.com/DawidWrona92/WWIII/commit/4eeb2f8) | Obsługa dział: ładowanie i celowanie w rytmie strzałów | `main` |
| 41 | 25.12 | [`7270331`](https://github.com/DawidWrona92/WWIII/commit/7270331) | Nowi żołnierze: pierwsza partia i skład drużyn | `main` |
| 42 | 25.12 | [`1c5aa9d`](https://github.com/DawidWrona92/WWIII/commit/1c5aa9d) | Wszyscy żołnierze USA i WDW w drużynach, nowe ikony | `main` |
| 43 | 25.12 | [`65919af`](https://github.com/DawidWrona92/WWIII/commit/65919af) | Celowniczowie TOW, Fagota i moździerzy, przejęcie broni po poległym | `main` |
| 44 | 25.12 | [`a0ea1f9`](https://github.com/DawidWrona92/WWIII/commit/a0ea1f9) | Stinger, Strzała-3 i Dragon na barku | `main` |
| 45 | 25.12 | [`36076e4`](https://github.com/DawidWrona92/WWIII/commit/36076e4) | Strach, osłona i postój: warstwa póz ponad klipami | `main` |
| 46 | 25.12 | [`7c52a65`](https://github.com/DawidWrona92/WWIII/commit/7c52a65) | Wsiadanie i wysiadanie człowiek po człowieku, holowanie dział | `main` |
| 47 | 25.12 | [`f884322`](https://github.com/DawidWrona92/WWIII/commit/f884322) | Ładowniczy moździerzy i wyrzutni, rzut dymem, ranny i sanitariusz, zza rogu | `main` |
| 48 | 25.12 | [`e4f88ff`](https://github.com/DawidWrona92/WWIII/commit/e4f88ff) | Wyciąganie rannego spod ognia | `main` |
| 49 | 25.12 | [`b2e4be8`](https://github.com/DawidWrona92/WWIII/commit/b2e4be8) | Broń na plecach, broń zespołowa w pojazdach | `main` |
| 50 | 25.12 | [`a20bab0`](https://github.com/DawidWrona92/WWIII/commit/a20bab0) | RPG-16 i strzelec granatnika w drużynie | `main` |
| 51 | 25.12 | [`04f09e7`](https://github.com/DawidWrona92/WWIII/commit/04f09e7) | Karabiny siedzących nie przebijają plandeki | `main` |
| 52 | 25.12 | [`3a0f130`](https://github.com/DawidWrona92/WWIII/commit/3a0f130) | Wysiadka u celu i obok pojazdu, naprawiony rozkaz „jedź i wysadź" | `main` |
| 53 | 25.12 | [`730f586`](https://github.com/DawidWrona92/WWIII/commit/730f586) | Kurz, błoto i spłowienie mundurów | `main` |
| 54 | 25.12 | [`e25fa47`](https://github.com/DawidWrona92/WWIII/commit/e25fa47) | Obsługa pcha działo za koła, ogony i dyszel | `main` |
| 55 | 25.12 | [`271a229`](https://github.com/DawidWrona92/WWIII/commit/271a229) | AI holuje działa i dowozi zespoły broni | `main` |
| 56 | 25.12 | [`efe037c`](https://github.com/DawidWrona92/WWIII/commit/efe037c) | Raport z porównania balansu | `main` |
| 57 | 25.12 | [`7495a23`](https://github.com/DawidWrona92/WWIII/commit/7495a23) | Postój z życiem: papieros, rozmowa, jedzenie, mapa; stopy bez poślizgu | tylko robocza |
| 58 | 25.12 | [`e13682c`](https://github.com/DawidWrona92/WWIII/commit/e13682c) | Tańsze liczenie póz, poprawiony chwyt przy leżeniu | tylko robocza |
| 59 | 25.12 | [`2e85d6d`](https://github.com/DawidWrona92/WWIII/commit/2e85d6d) | Lista animacji pojazdów i śmigłowców | tylko robocza |
| 60 | 25.12 | [`9a1b5e3`](https://github.com/DawidWrona92/WWIII/commit/9a1b5e3) | Kuźnia Ruchu, plan animacji pojazdów | tylko robocza |
| 61 | 25.12 | [`fa45e29`](https://github.com/DawidWrona92/WWIII/commit/fa45e29) | Tańsze odsuwanie łokcia od tułowia | tylko robocza |
| 62 | 25.12 | [`b9c8cf8`](https://github.com/DawidWrona92/WWIII/commit/b9c8cf8) | Sześć ruchów ze zdjęć, rzeczy w dłoni zamiast w nadgarstku | tylko robocza |
