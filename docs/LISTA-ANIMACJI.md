# Animacje, które robią z makiety życie

Lista robocza. Ruchy żołnierzy powstają jako wspólna warstwa póz nad klipami z Kuźni (`SoldierPose.gd`, `SquadLife.gd`),
więc działają na wszystkich modelach bez ponownego wypieku. Symulacja decyduje o postawie, ogniu i strachu; widok tylko to pokazuje.

## 1. Strach i ostrzał

- [x] odruch: skulenie i dłoń na hełmie, gdy pocisk pada blisko
- [x] rzut na ziemię z biegu
- [x] przyduszeni ogniem: twarz w ziemi, dłonie na głowie
- [x] atak paniki: skulenie na boku, kołysanie, broń obok
- [x] nerwowe wyglądanie z leżenia i powrót głową w dół
- [x] czołganie zamiast marszu, gdy oddział jest przyduszony

## 2. Osłona

- [x] siad plecami do osłony między strzałami
- [x] wychylenie nad osłonę i schowanie
- [x] wychylenie zza boku osłony (skrajni żołnierze)
- [x] przytulenie do osłony pod ostrzałem

## 3. Transport

- [x] wsiadanie do ciężarówki przez burtę
- [x] siedzący żołnierze na pace
- [x] zeskok z ciężarówki i rozbiegnięcie na miejsca
- [x] wsiadanie do śmigłowca: bieg w pochyleniu z dłonią na hełmie, wejście do kabiny
- [x] wysiadanie ze śmigłowca
- [x] BTR-D i BMD przez tył na pancerz, jeep i UAZ przez drzwi

## 4. Działa i broń zespołowa

- [x] zaczepienie działa do ciężarówki, holowanie, odczepienie
- [x] ładowniczy moździerza wrzuca granat w rytmie strzałów, drugi podaje
- [x] ładowniczy TOW i Fagota zakłada nową rurę
- [x] D-30: składanie łóż pod lufę do marszu, rozstawianie na stanowisku
- [x] uchwyty rąk i pochylenie przy pchaniu działa

## 5. Życie oddziału

- [x] dowódca: lornetka, sygnały ręką
- [x] rzut granatem dymnym
- [x] ranny zwija się z bólu na ziemi
- [x] sanitariusz przy rannym
- [x] postój: rozglądanie, odpoczynek na kolanie, poprawienie hełmu, łyk z manierki
- [x] papieros na stojąco i w kucki, z zapalaniem w osłonie dłoni, wydechem, strząsaniem popiołu i gaszeniem butem
- [x] rozmowa w parach, twarzą do siebie; konserwa łyżką, drzemka, siad, wiązanie buta
- [x] zegarek, przeciąganie się, grzanie dłoni, drapanie, pas, przegląd karabinu, patrzenie w niebo; dowódca z mapą
- [x] ładowanie na leżąco
- [x] wyciąganie rannego spod ognia

## 6. Broń na plecach

- [x] wsiadanie, wysiadanie, bieg i kolejka do pojazdu; na ławce karabin stoi między kolanami, bo plecy opierają się o plandekę
- [x] postój i marsz po 25 s spokoju: śmielsza połowa oddziału, reszta ubezpiecza
- [x] lornetka, manierka, ranny
- [x] moździerze, wyrzutnie i przeciwlotnicy w pojazdach; ciężka broń leży na podłodze skrzyni

## 7. Płynność

- [x] gest idzie łukiem przez pozy, bez zatrzymań; głowa wyprzedza tułów
- [x] oddech, przenoszenie ciężaru, kołysanie; klęczący i leżący też oddychają
- [x] nowy ruch zaczyna się od pozy, w której człowiek właśnie jest
- [x] stopy idą w tempie prawdziwej prędkości; rozpędzanie, hamowanie, obrót w miejscu krokami

Wszystkie ruchy ludzi sprawdza Kuźnia Ruchu (`KUZNIA-RUCHU.md`). Doszły kucki z karabinem (`squat_watch`), a mapa i kucki z papierosem są odwzorowane ze zdjęć.

## 8. Pojazdy

Kolejność i sposób: `PLAN-ANIMACJI-POJAZDOW.md`.

Stan z przeglądu kodu i modeli. „Jest w modelu" oznacza gotowy klip albo ruchomą część, której gra nie używa.

- [x] jazda: koła i gąsienice się kręcą, kadłub lekko buja, antena się kołysze; kurz spod kół
- [x] kadłub układa się do terenu, przechył przy hamowaniu
- [x] wieża i lufa celują, odrzut przy strzale
- [x] reakcja na trafienie i usterkę, zniszczenie, wrak z ogniem
- [x] holowane działo skręca za ciągnikiem, a jego koła toczą się zgodnie z drogą
- [ ] koła i gąsienice w tempie prawdziwej prędkości; dziś zawsze jeden obrót na 1,6 s, czyli około 2 m/s
- [ ] cofanie: koła kręcą się do tyłu
- [ ] skręcanie przednich kół (jest w modelu) i gąsienice o różnej prędkości w zakręcie (jest w modelu)
- [ ] zawieszenie: każde koło osobno na dołku, przysiad przy ruszaniu, przechył w zakręcie
- [ ] silnik na postoju: drżenie i spaliny
- [ ] drzwi UAZ-a (są w modelu), burta ciężarówki, tylne włazy BTR-D i BMD
- [ ] kierowca za kierownicą, dowódca w otwartym włazie, chowa się pod ostrzałem
- [ ] granaty dymne z pojazdu (klip jest w modelu)
- [ ] rodzaje zniszczenia: przebita opona, zerwana gąsienica, wybuch amunicji

## 9. Śmigłowce

- [x] rozkręcanie i zwalnianie wirnika, pochylenie przy ruszaniu i hamowaniu, przechył w zakręcie, kołysanie w zawisie
- [x] drzwi UH-60, rampy, kurz pod wirnikiem, wieżyczka celuje, strzały, upadek po zestrzeleniu
- [ ] upadek z obrotem i odłamaną belką zamiast prostego opadania
- [ ] strzelec pokładowy w drzwiach
- [ ] ugięcie podwozia przy lądowaniu

## Decyzje

- drużyny z bronią ciężką wsiadają do pojazdów: tak
- pojazd z działem na haku jedzie wolniej (75%): tak
- działo na linie pod śmigłowcem: nie
