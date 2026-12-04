# AW-09 — asymetryczna logistyka ALPENFRONT: 1985

Data: 2026-12-04. Baza AW-08: 7d48db11a3b14dbf082e5d29eeceaa66814dc446, zweryfikowana na main. Status: działający opcjonalny moduł domenowy; nie zintegrowany symulator fizyczny. Cztery frakcje pozostają w planie, USA/ZSRR priorytet. Katalog 50 kart, koszty, przydziały, personel, czas i RP z AW-08 bez zmian.

## Model zasobów

Wszystkie wartości są abstrakcyjnymi kredytami akcji RTS z AW-06 (A/X/F/B/M), nie liczbą pocisków, litrami, masą ani danymi realnego sprzętu. Stock organiczny jednostki to skończony zapas w granicach startingResources. Cargo to odrębna wektorowa pula przewożona, w ramach wspólnej przestrzeni AW-06. Magazyn bazowy jest abstrakcyjnym skończonym źródłem; FOB przechowuje tylko dostarczone zasoby, nigdy ich nie wytwarza. Nie ma połączenia RP z generowaniem zasobów fizycznych.

Przyjęte robocze parametry:
- Początkowy magazyn bazowy = 2 × suma organicznych kredytów wszystkich kitów przydzielonych danej stronie (w tym rezerwowych). Jest to dodatkowa, jawnie alokowana pula przed meczem. Łączna początkowa ilość każdego rodzaju = 3 × organiczne kredyty. Nie dobierano mnożnika według zwycięstw.
- FOB: 2/4/6 skończonych slotów na stronę dla kompanii/wzmocnionej/batalionu, po 48 umownych jednostek magazynowych. Wszystkie początkowo niewybudowane i puste. Budowa wymaga akcji build AW-06, właściwej obsady, kredytów B i potwierdzenia hosta. Zniszczonego slotu nie odtwarza się; to uproszczenie projektowe, nie ostateczny balans. Brak automatycznej budowy.
- Transfer trwa co najmniej 5 s w abstrakcyjnym modelu, niezależnie od ilości. Każdy punkt ładunku zajmuje 1 jednostkę przestrzeni; pasażer 1, ranny 2, cel 2 (AW-06). Nie są to dane rzeczywistych pojazdów. Pasażerowie i ranni nie są tu przenoszeni; occupancy jest bieżącym potwierdzeniem zaufanego hosta, bez identyfikatorów osób i celów.

| Skala | Magazyn USA | Magazyn ZSRR | Nośniki cargo USA | Nośniki cargo ZSRR | Sloty FOB / strona |
|---|---:|---:|---:|---:|---:|
| company | 436 | 600 | 6 | 5 | 2 |
| reinforced | 1000 | 1344 | 12 | 11 | 4 |
| battalion | 1880 | 2544 | 20 | 21 | 6 |

Wszystkie kity, również odwód, mają stock organiczny zarezerwowany od początku. Zasoby rezerwowych i w transporcie są niedostępne dla operacji logistycznych; wraz z aktywacją kit zachowuje własny stock. Utrata kitu w transporcie rozliczana przez ten sam reconcile co utrata aktywnego. Wycofany stock księgowany oddzielnie, nie wraca automatycznie do magazynu.

## Wspólny rdzeń

LogisticsDomain korzysta z dokładnie tego samego VersionedStore co personel, kity, RP i C2. Każdy record log:* ma rewizję. Inwariant dla każdej strony i każdego kredytu: początek = stock organiczny + cargo + magazyny + zużycie + straty + wycofanie. Weryfikowany przy każdej transakcji. Limity stock wynikają z kontraktów AW-06, cargo ze wspólnej przestrzeni. Utrata i wycofanie zerują stock/cargo oraz aktywne zlecenie w tej samej transakcji, bez dodatkowego ledger. Zniszczenie FOB rozlicza zawartość jako lost, a slot pozostaje utracony.

## API i granica zaufania

Manifest logistics:{schema:1,homeMultiplier,fobCount,fobCapacity,transferSeconds}. Wymaga personelu i kanonicznych kart AW-06, w tym dokładnej obsady. Stare manifesty nie włączają automatycznie logistyki.

- logisticsView(): projekcja wszystkich kitów, magazynów, rewizji, zleceń i kont zasobów; dla hosta, nie gotowa autoryzacja widoczności gracza.
- logisticsEvent(side,id,revision,type,args): zaufane zdarzenia hosta, zablokowane po końcu meczu.
- begin: direction load/unload, other (endpoint ID), amount (pełny wektor A/X/F/B/M), otherRevision. Kontroluje właściciela, aktywność, obsadę, zapas i pojemność. Zapisuje zlecenie, nie pobiera jeszcze zasobów. Jeden job na nośnik.
- complete: confirmed, unitId, revision, token, other, direction, amount. Powtarza sprawdzenia, wymaga minimum czasu i zgodnej rewizji końca. Atomowo przenosi zasoby i zamyka job. Przy konflikcie nie wykonuje retry; przegrany job trzeba anulować i jawnie ponowić. Nie jest to rezerwacja materiału w magazynie na etapie begin. Zmiana zajętości lub zużycie zasobu anuluje lokalny job; zmiana stock odbiorcy może anulować jego lokalny job. Polityka kolejkowania i priorytety współdzielonych magazynów pozostają przyszłym zadaniem.
- load: magazyn → cargo, unload: cargo → magazyn lub stock aktywnej jednostki własnej strony, także własny stock nośnika. Brak darmowego transferu z bazy do jednostki poza tym cyklem.
- occupancy: confirmed, unitId, revision, occupancy:{passengers,wounded,objectives}; waliduje wspólną przestrzeń. Nie implementuje rzeczywistego załadunku ludzi.
- consume: confirmed, unitId, revision, action; evaluateAction sprawdza aktualny kwalifikowany personel i stock. Rozlicza wyłącznie koszt abstrakcyjnej akcji, nie wykonuje ruchu, walki, naprawy ani leczenia.
- build: jak consume z action=build, depotId, depotRevision, siteId; utworzenie pustego FOB w skończonym slocie. Host potwierdza abstrakcyjne miejsce, czas budowy, jeśli potrzebny, pozostaje adapterem.
- destroy: potwierdzenie depotId i revision; wyłącznie aktywny FOB, nie baza. Stan terminalny.
- cancel: usuwa job bez zmiany zasobów.

Potwierdzenia są zaufanymi danymi silnika, nie dowodem fizycznej obecności. Brak geometrii, rzeczywistej trasy, zasięgu, położenia transportu, autoryzacji sieciowej, limitu czasu przebywania na mapie, pełnego systemu transportu ludzi/celów, capture i przejmowania zapasów, obsługi rozdzielania mieszanych ładunków poza pojedynczym wektorem, fizycznej naprawy i ewakuacji. Baza nie podlega zniszczeniu w tym modelu. Żadna akcja nie produkuje sprzętu ani personelu. Współdzielone reguły bez ukrytych mnożników frakcji; asymetria z katalogu, pojemności i przydziałów. AW-10/11/12/15 dostarczają adaptery; AW-26 testuje ekonomię i logistykę w zintegrowanym środowisku.

## Weryfikacja

W izolowanym JS na dokładnych źródłach repozytorium i nowych blobach: 15/15 grup AW-09. Sześć manifestów; zachowanie RP; puste FOB; opóźnienie transferu, potwierdzenia i rewizje, konflikt dwóch pobrań, odrzucenie przekroczenia wspólnej przestrzeni, wyczerpanie, transfer własny, utrata cargo, wycofanie, trwała utrata FOB, utrata obsady, brak dostępu wroga i rezerwy, transport lotniczy/opancerzony, legacy opt-out, koniec meczu. Regresja AW-06: 1137/1137 prób; AW-07 24/24 grup; AW-08 13/13 grup, w tym 50 cykli. Nie wykonano pełnej regresji Node w checkout ani meczów. Nie twierdzimy, że nowy moduł jest zintegrowany z fizycznym symulatorem lub że liczby zapasów są zbalansowane.

Reprodukcja: node simulation/design/compile-aw09.js generuje 6 manifestów wraz z początkową projekcją logistyki w generatedAW09. node simulation/tests/aw09.test.js uruchamia testy. npm build/test rozszerzone, zachowują wcześniejsze generatory i testy. Kolejny etap AW-10: misje transportowe i dostawy z zachowaniem skończonych egzemplarzy oraz wspólnej puli, bez dodawania nowego wyposażenia.
