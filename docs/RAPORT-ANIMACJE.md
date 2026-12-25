# Raport z pracy nad animacjami

Lista z zaznaczonymi pozycjami: `LISTA-ANIMACJI.md`. Wszystko na gałęzi `claude/magical-fermat-xym88s`.

## Zrobione

**Strach i osłona.** Skulenie po wybuchu, rzut na ziemię, dłonie na głowie pod ogniem zaporowym, atak paniki, czołganie, siad za murkiem,
wychylanie, plecy do ściany. Na postoju: rozglądanie, lornetka, sygnały ręką, odpoczynek na kolanie. Każdy ma własną odwagę, więc ludzie
w oddziale nie robią tego samego naraz.

**Transport.** Do ciężarówki przez burtę, parami, z karabinem na plecach; potem widać ich na ławkach pod plandeką. Wysiadanie to zeskok
i rozbiegnięcie. Do śmigłowca biegiem w pochyleniu, w Chinooku po rampie. Mi-8 ma teraz otwarte drzwi przy załadunku.

**Holowanie.** Działo można zaczepić do M35, GAZ-66 albo BTR-D (PPM działem na pojeździe, U odczepia). Obsługa podpycha je do haka, wsiada,
działo jedzie jak przyczepa. D-30 składa łoża pod lufę, więc jej model ma teraz osobne ogony i zaczep.

**Obsługa broni.** Przy moździerzu jeden wrzuca granat w chwili strzału, zatyka uszy i bierze następny od kolegi, który wyjmuje je ze skrzynki.
Przy TOW i Fagocie ładowniczy podnosi rurę ze stosu i zakłada na wyrzutnię. Tempo bierze się z czasu ładowania w symulacji.
Gdy celowniczy padnie, broń i ładowanie przejmuje kolega.

**Osłona, dym, ranni.** Ludzie przy końcu ściany wychylają się zza rogu. Dym z oddziału rzuca konkretny człowiek, granat leci łukiem.
Ranny zwija się na ziemi, a najbliższy kolega (w sekcji sanitarnej sanitariusz) klęka i go opatruje.
Jeśli oddział jest pod ogniem, najpierw odciąga go o 3,5 m do tyłu, trzymając za szelki.

**Granatnik i wyrzutnia.** RPG-16 z Kuźni Replik niesie jeden desantnik w drużynie i tylko on z niego strzela, reszta strzela z karabinów.
Do ciężarówki rurę wkłada się w ręce, pod plandekę, a w drodze leży ona na podłodze.

**Postój.** Po 25 s spokoju część oddziału pilnuje, reszta odpoczywa: pali, rozmawia w parach, je, siada, wiąże buty, drzemie.
Co 150 s warta się zmienia. Pod ostrzałem papieros leci na ziemię, a karabin wraca do rąk. Test `godot/tests/idle_life_test.gd`.

**Płynność.** Poślizg stopy na ziemi (mediana): bieg 1,93 → 0,49 m/s, chód 1,01 → 0,02 m/s, marsz 2,15 → 0,91 m/s.
Człowiek nie przekręca się już w jednej klatce, tylko najwyżej 7 rad/s w biegu i 4,5 rad/s stojąc.

**Mundury.** Buty i nogawki są zakurzone i ubłocone, materiał spłowiały, u każdego inaczej. Kto leży, ma kurz na całym mundurze.

## Naprawione błędy

Rozkaz „jedź i wysadź tam" wysadzał ludzi w bazie, a pojazd odjeżdżał pusty; tak samo przepadały kolejne punkty trasy (Shift).
Gra uznawała jadący pojazd za stojący. Test: `godot/tests/live_transport_test.gd`.

Po wysiadce drużyna stała w środku pojazdu. Teraz staje 9 m za nim, a przy śmigłowcu z boku.

Po zniesieniu rannego z pola ustawianie jego oddziału na postoju kończyło się błędem, bo widok sięgał do usuniętego modelu.

Ludzie przysunięci do ściany na pochyłym terenie mogli wisieć nad ziemią. Teraz przesunięcie idzie po terenie.

Leżący i czołgający się trzymali prawą dłoń na hełmie zamiast na karabinie.

## Do sprawdzenia w grze

FPS na prawdziwej karcie. Ruchy liczone są tylko do 120 m od kamery i dla najwyżej 44 ludzi naraz.
Jeden człowiek to 0,07 ms procesora na klatkę z daleka i 0,09 ms bliżej niż 40 m (wcześniej 0,13 ms; pomiar na maszynie testowej).

**Broń na plecach.** Karabin wędruje na plecy przy wsiadaniu i wysiadaniu, przy rannym, lornetce i manierce, a po 25 s spokoju także
na postoju i w marszu u części ludzi. Pod ostrzałem od razu wraca do rąk.

## Zmiana zasad gry

Holowania wcześniej nie było w symulacji. Nowe zasady: jeden pojazd ciągnie jedno działo, obsługa zajmuje miejsca w środku, holowane działo
nie strzela, pojazd jedzie 75% swojej prędkości, a przeciwnik widzi je za pojazdem. Zniszczenie ciągnika niszczy też działo.
AI (Conquer) holuje działa na najbliższe spokojne miejsce przy drodze na własnej połowie mapy i tam je zostawia. Gdy takiego miejsca nie ma,
działo strzela z bazy. Jeśli straci ciągnik, dokupuje nowy; po 5 minutach czekania obsługa pcha działo sama.
Wolna ciężarówka dowozi moździerze, wyrzutnie i karabiny maszynowe do drużyn. Test `simulation/tests/ai_transport.test.js`.
Balans: 8 meczów AI kontra AI w skali wzmocnionej, w każdym wygrywa ta sama strona co przed zmianą AI (mała próba, wyniki punktowe się różnią).
W batalionie AI samo holuje M102. Test holowania `simulation/tests/i6_towing.test.js`.
Moździerze, wyrzutnie, karabiny maszynowe, snajperzy i przeciwlotnicy wsiadają do pojazdów jak piechota.
