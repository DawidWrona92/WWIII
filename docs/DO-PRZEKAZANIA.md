# Do przekazania sesji Kuźni

Zebrane wiadomości, które czekają na przekazanie. Usuwać dopiero po potwierdzeniu, że dotarły. Gałąź: `claude/magical-fermat-xym88s`.

## Decyzje

- **Wieś w Waldpass** jest opuszczona w pośpiechu i po nawale artyleryjskiej, przed bitwą. To nie pobojowisko: kilka domów trafionych wprost, reszta z wybitymi szybami.
- **Podział:** gra rysuje wszystko, co jest samym obrazem. Kuźnia bierze to, co daje osłonę lub blokuje przejście.

## Dla Kuźni, po audycie

1. **Skała:** `godot/landscape_look/rock_look.gdshaderinc`, opis w `godot/landscape_look/README.md`. Bardzo ważna: Kuźnia ma z niej korzystać.
2. **Ślady ludzi i ostrzału:** `godot/war_wear/`, opis w README modułu. Shadery dróg, ścian, dachów i okien nie potrzebują tekstur.
3. **Wiatr i powietrze:** `godot/air_life/`, opis w README modułu. Wspólny wiatr drzew i upraw, kurz, mgła, dym. Działa na każdej roślinie z korzeniem w punkcie 0.
4. **Krzywo porzucone auta,** też z otwartymi drzwiami lub bagażnikiem. Dziś stoją równo i to najmocniejszy zgrzyt w opuszczonej wsi. Do tego traktor w połowie bruzdy, rusztowanie, jedna lub dwie zawalone szopy, meble przed domem.
5. **Ogólna reguła „stan miejsca”:** zamieszkane, opuszczone, ostrzelane. Przyda się w następnych grach.
6. **Dane budynków:** `finishWear` ma 31 z 84 budynków, przydałby się każdemu. Pole `damage` 0–1 pozwoliłoby Kuźni wybierać uszkodzone domy; dziś liczy to gra.
7. **Kształt głazu `outcrop`:** szeroka czapa na wąskiej nodze, jak grzyb. Fakturę ma już ze skały ścian (`boulder.gdshader`), a w Waldpass bryłę zastępuje `crag.gd`. Generator `build_outcrop` warto poprawić tak samo: bloki ścięte płaszczyznami, szersze u dołu.
8. **Potoki zakryte terenem:** na nowym wypieku teren wystaje ponad lustro w 75 z 1041 odcinków, najwięcej o 0,39 m przy (1010, 552) i 0,25 m przy (388, 616). Nurt znika tam na kilka metrów.
9. **Łąka:** atlas `landscape_look/meadow.png` z ośmioma roślinami i skrypt `make_meadow.py`. Nadaje się na wspólny zasób Kuźni. Kolejne pory roku i gatunki to nowe pola atlasu.
10. **Uprawy:** `landscape_look/field_rows.gd` z atlasem `fields.png` zastępuje modele `crop_*`. Kępa ma do 84 trójkątów zamiast 1600–3500. Warto przenieść do Kuźni razem z łąką.
11. **Krzewy z daleka:** `bramble` i `sapling` nie mają modeli dalekich. Gra przerzedza je sama (`PROP_FIELD.thinned`), a lepiej, żeby Kuźnia wypiekała `-far`.
12. **Błąd na `main`:** po wypieku z Kuźni 576ab65a `--selftest` zawisa, bo `wp-west-staging` leży teraz w zasięgu wroga i oddział ginie. Na gałęzi `claude/magical-fermat-xym88s` drugi odcinek prowadzi do bazy i test przechodzi.
13. **Dach z blachy:** faktura składu ma jasne kropki rozrzucone losowo. Z bliska wyglądają jak śnieg, nie jak wkręty.

## Uzgodnienia techniczne

- **Karty drzew:** 96 px i `cells` 3 potwierdzone na nowych drzewach w 1440p. Różnica do 128 px to średnio 1 na 255, oszczędność 16 MB.
- **Jasność kart:** gra koryguje ją w `crown_card.gdshader` i stałych `*_CARD_TONE`. Po poprawce w Kuźni trzeba to cofnąć, żeby nie poprawiać dwa razy.
- **Minimapa** liczy się przy starcie z danych mapy, więc nowy las pojawi się na niej sam.
- **Koszt lasu:** liście na kartach obciążają kartę graficzną przy każdym pikselu korony, więc trzeba mierzyć czas klatki, nie same trójkąty.
- **Scalanie:** gałąź zawiera `main`, `forge/krajobraz-gra` i `codex-graphic-enchantment`. Wypiek i symulacja bez zmian.

## Pytania

- Czy leje mogą kiedyś trafić do danych mapy jako zagłębienia z osłoną? Pozycje liczy `war_wear.gd` (`craters`).
