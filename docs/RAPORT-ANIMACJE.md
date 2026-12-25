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

## Zmiana zasad gry

Holowania wcześniej nie było w symulacji. Nowe zasady: jeden pojazd ciągnie jedno działo, obsługa zajmuje miejsca w środku, holowane działo
nie strzela, a przeciwnik widzi je za pojazdem. Zniszczenie ciągnika niszczy też działo. AI jeszcze z tego nie korzysta.
Balans bez zmian; test `simulation/tests/i6_towing.test.js`.
