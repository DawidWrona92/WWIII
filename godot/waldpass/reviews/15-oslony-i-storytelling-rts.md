# Etap 5 — osłony dla piechoty i storytelling w skali RTS

Osłony nie są już wpisywane współrzędnymi. `source/tactical.json` opisuje je regułami, a `source/tactical.py` rozmieszcza je przy każdym wypieku:

- **`chains`**: łańcuchy wzdłuż 20 tras pojazdów i szlaków. Co 32 m stoi odcinek muru, krawężnika, kłód, stosu drewna albo płotu, na przemian po obu stronach drogi. Za każdym odcinkiem rośnie pas krzewów.
- **`yards`**: ogrodzenia podwórzy Riedhofu, Sattelhofu, składu wschodniego, gospodarstwa leśnego i obu leśniczówek, wraz ze stosami drewna i paletami przy ścianach. Bramy zostają tam, gdzie linię przecina droga, dojazd albo dojście do drzwi.
- **`scenes`**: cztery sceny zakotwiczone na trasach, które dają jednocześnie osłonę: porzucona kolumna ewakuacyjna na zachodnim wjeździe, zapora z kłód na południowym wjeździe, opuszczony punkt przeładunkowy przed składem, Postbus na przystanku pod Sattelhofem.

Wszystkie elementy przechodzą te same reguły: poza jezdnią i dojazdami, z dala od budynków, drzwi, lądowisk, wież i wody. Element trafia na ziemię tylko tam, gdzie leży płasko pod całą podstawą.

## Osadzanie na stokach

Godot osadza pojazdy, przyczepy, mury, płoty i kłody na płaszczyźnie dopasowanej do czterech narożników podstawy (`_ground_fit`). Wcześniej obiekt przechylał się według normalnej w jednym punkcie. Wypiek przesuwa takie obiekty najwyżej o 6 m albo 12° tam, gdzie teren pod nimi jest płaski. Pojazd stoi przy nachyleniu do 25%, a mur lub kłoda do 45% (`settle`). Audyt sceny mierzy szczelinę pod każdym narożnikiem 804 osadzanych obiektów. Najgorszy wynik to 0,083 m przy limicie 0,12 m.

## Audyt osłon na podejściach

`tests/audit_tactical.py --check` przerywa wypiek, gdy osłona na podejściach nie spełnia limitów:

- sprawdza wszystkie 21 tras piechoty co 10 m;
- osłoną liczy się mur, drewno, pojazd, skała, budynek lub las (3 pnie w promieniu 12 m) w zasięgu 25 m od osi trasy, a trawa i krzewy tylko ukrywają;
- limity: najdłuższa luka do 80 m, co najmniej 85% osłoniętych próbek.

| | Przed etapem | Po etapie |
|---|---:|---:|
| Osłonięte próbki | 79,7% | 91,3% |
| Najdłuższa luka | 380 m (miedza Riedweg) | 70 m |
| Trasy z luką ponad 80 m | 5 z 21 | 0 z 21 |

Wynik „przed” dotyczy stanu z ręcznie wpisanymi kłodami (`88e2e0c`). Poprzedni audyt liczył kępy trawy i pomijał szlaki piesze.

## Uruchomienie

```bash
OPENBLAS_NUM_THREADS=1 python godot/waldpass/source/bake.py --skills ../Skills --tactical-only
python godot/waldpass/tests/audit_tactical.py --out /tmp/waldpass-taktyka --check
godot --path . res://godot/waldpass/waldpass.tscn -- --tour /tmp/waldpass-etap5 --tour-views scena-1,scena-2,scena-3,scena-4,obejscie-1,lancuch-1
```

Widoki `scena-*`, `obejscie-*` i `lancuch-*` liczy wypiek z kamerą uniesioną na wysokość RTS (17–34 m).

## Słabe strony

- Rowy przydrożne nie są wycięte w terenie. Wzdłuż dróg stoją murki, kłody i krzewy, ale nie ma rowów.
- Osiem płotów polnych z etapu 4 przy Riedhofie i jeden porzucony samochód w lesie stoją na stoku powyżej limitu nachylenia. Nie dało się ich przesunąć o 6 m, choć mieszczą się w limicie szczeliny.
- Przy bazach i lądowiskach zostają celowo odsłonięte pasy, bo lądowisko musi mieć 33 m wolnej przestrzeni.
- Obiekty z `assets.prop` są cache'owane tylko według istnienia pliku. Po zmianie modelu trzeba usunąć jego GLB albo użyć `--rebuild-models`.
