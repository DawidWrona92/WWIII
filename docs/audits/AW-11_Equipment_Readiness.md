# AW-11 — sprawność sprzętu i kontrakty OPL ALPENFRONT: 1985

Data: 2026-12-05. Baza AW-10 23de1b0d4ec53148359c37dbda31099320ed7453, obecność na main potwierdzona. Status: opcjonalny moduł domenowy fikcyjnego RTS, nie zintegrowany silnik walki. Zachowany katalog AW-05/06 i wszystkie przydziały AW-08. Nie dodano żadnych platform, egzemplarzy, profili uzbrojenia, wartości uszkodzeń, parametrów balansu ani realnych modeli fizycznych.

## Katalog i stan

Generator compile-aw11 rozszerza sześć manifestów AW-10 o equipment:{schema:1}. Konstruktor sprawdza kanoniczne karty oraz zgodność każdej platformy vehicle/air z primary/admit i vehiclePool w zamrożonym katalogu. Nie przywraca hold/exclude. Każdy istniejący kit z asset != null, także sprzęt zespołowy, ma jeden rekord equipment:<kitId>. To nie nowy egzemplarz i nie zmiana asset. Trzy niezależne flagi logiczne mobility, operation, communication (początkowo true) oraz rewizja. Flagi są wyłącznie umownymi kanałami dostępności funkcji gry; nie reprezentują konkretnych części pojazdu, stref trafienia, podatności, fizyki, skuteczności ani prawdopodobieństw. Nie każda karta posiada akcję wykorzystującą każdy kanał. Host przekazuje abstrakcyjne zdarzenie fault; domena nie wylicza przyczyny. Usterka nie zmienia automatycznie kitu, personelu, RP, cargo ani zapasu. Terminalna strata nadal rozliczana przez AW-03/09/10, stan equipment pozostaje jako zapis historyczny. Brak respawnu.

## Integracja

- LogisticsDomain.action sprawdza bramkę sprzętową przed istniejącym evaluateAction. Dotyczy również wewnętrznych wywołań przez TransportDomain, więc stare API transferu lub ruchu nie pomija flag.
- CommandDomain.crew uwzględnia flagę communication; utrata gotowości C2 rozliczana przez reconcile w tej samej transakcji. Naprawa nie aktywuje samoczynnie dowództwa.
- Naprawa wymaga aktywnego egzemplarza, nieaktywnej flagi, potwierdzenia hosta, własnego aktywnego aktora z istniejącą akcją repair, stanu stationary i zgodnego abstrakcyjnego site obu kitów, aktualnej rewizji stock aktora oraz braku aktywnego job aktora. Zużywa kredyt B zgodnie z AW-06. Nie wytwarza materiałów, osób lub sprzętu. Natychmiastowa naprawa domenowa jest uproszczeniem; czas, fizyczne wykonanie i naprawy częściowe pozostają otwarte. Brak auto-naprawy.
- Zatwierdzony przez hosta koniec bieżącego ruchu może nastąpić po zmianie flagi mobility, aby nie pozostawić kitu w stanie bez wyjścia. Nie jest to fizyczna symulacja awarii lotu. Następny ruch wymaga gotowości. Brak automatycznego modelu przerwania misji.
- Projekcja equipmentView pokazuje warunki konieczne akcji z istniejących kart: dostępność flag, kwalifikowaną obsadę, stock i właściwy stan transportu. Nie stanowi autoryzacji wszystkich operacji: nie sprawdza np. wybranego odbiorcy, miejsca dostawy, końcowej aktywacji C2, geometrii czy konkretnego celu. Oblicza indeks obsad raz na odczyt, zamiast skanować wszystkich ludzi dla każdej akcji.

## OPL

Zachowane trzy dotychczasowe karty z akcją air_defense (us_aa, vdv_aa, vdv_zu). Nie dodano nowych kart ani nie zmieniono alokacji. Gotowość w projekcji jest tylko wynikiem istniejącego kontraktu obsady, zasobów, umownego stanu sprzętu i stanu transportu. Nie zaimplementowano oddziaływania na samoloty/śmigłowce, wykrywania, efektów, trajektorii, zasięgu, modelu trafień, uszkodzeń ani procedur użycia. Dotychczasowy abstrakcyjny debit akcji AW-09 pozostaje. AW-11 zaliczony jedynie w zakresie ogólnej sprawności i bramki gotowości, nie modelu interakcji OPL ani balansu. Efekty pozostają bramkami przyszłej abstrakcyjnej integracji gry.

## API i ograniczenia

equipmentView() zwraca projekcję hosta lub null w manifestach opt-out. equipmentEvent(side,id,revision,event,args) przyjmuje fault/repair, potwierdzenie confirmed:true, unitId, revision, event, channel; repair dodatkowo actor i actorRevision. Zdarzenia przechodzą przez ten sam VersionedStore. Nie jest to API nieufnego klienta ani autoryzacja sieciowa. Stare manifesty AW-10 pozostają opt-out. Brak fizycznej mapy, animacji, rzeczywistej diagnostyki, wieloetapowych napraw i pełnego symulatora. Nie zmieniono reguł historycznych, cen, liczebności, stock, kwalifikacji czy pojemności. Flagi oraz natychmiastowa naprawa to decyzje eksperymentalne, nie finalny balans.

## Weryfikacja

9/9 grup AW-11 w izolowanym JS na dokładnych źródłach repo i nowych blobach: sześć manifestów, dopuszczone platformy, brak zmian kitu/personelu/RP przy usterce, koszt naprawy i zgodność miejsca, blokada transferu, utrata i przywrócenie funkcji C2, gotowość trzech kart OPL, koniec bieżącej misji po usterce, odrzucanie niepoprawnych zdarzeń i legacy opt-out. Pierwsze uruchomienie rozszerzonego zestawu przekroczyło limit czasu; zoptymalizowano odczyt gotowości, ponowiono AW-11. Dodatkowo zaliczone AW-06 1137/1137, AW-07 24/24, AW-10 12/12. Nie potwierdzono ponownie AW-08/09 w końcowej wersji ani pełnego npm test w checkout Node. Nie uruchomiono meczów. Nie jest to dowód pełnej integracji ani balansu.

Reprodukcja: node simulation/design/compile-aw11.js generuje 6 manifestów w generatedAW11; node simulation/tests/aw11.test.js wykonuje testy. Rozszerzono npm build/test, ale nie wykonano pełnego build/test w Node w tej sesji.

AW-12 następny: indywidualny transport rannych, medycyna i ewakuacja w granicach skończonego personelu, pojemności oraz zapasów. AW-13: kwalifikacje, doświadczenie i załogi. Pozostałe efekty abstrakcyjnej walki i integracja otwarte.
