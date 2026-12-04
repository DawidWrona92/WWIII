# AW-08 — ekonomia i zakupy ALPENFRONT: 1985

Data: 2026-12-04. Baza 056b388314f3c26fbaa88eb0ed870abefae70650 (AW-07 zweryfikowany na main). Status: eksperymentalny model ekonomii i działający generator manifestów domenowych, nie gotowa rozgrywka. Priorytet USA/ZSRR; ČSLA i ALPINE odłożone.

## Zasady i decyzje robocze

RP ograniczają tempo wzywania istniejących przydziałów, nie produkcję. Stały dochód nie zależy od liczby dowództw ani punktów mapy. Zachowano odziedziczoną różnicę początkowych RP 175 na rzecz VDV; nie jest to nowy handicap ani potwierdzona korzyść doktrynalna. Wspólny dochód i cap dla obu stron w danej skali. Rozliczenie całkowitoliczbowe, cap, refund przed wysłaniem i permanentna strata wykorzystują FormationLedger i VersionedStore. Nie zmieniono ich kodu. Nie zmieniono statystyk walki, profili uzbrojenia, logiki celów, map ani AI. Wartości są hipotezami projektowymi, nie dobierano ich do wyniku meczu.

| Skala | Start USA / ZSRR | RP/min | Cap | Conquer | Extraction |
|---|---:|---:|---:|---:|---:|
| company | 500 / 675 | 35 | 900 | 35 min | 30 min |
| reinforced | 750 / 925 | 65 | 1500 | 45 min | 40 min |
| battalion | 1000 / 1175 | 115 | 2400 | 55 min | 50 min |

Punktem wyjścia była zbyt mała przepustowość poprzedniego modelu 22 RP/min. Czasy są limitami meczu, nie gwarantowaną długością rozgrywki. Nie wprowadzono osobnych cen per tryb ani przychodów za konkretne jednostki. Dochód nie tworzy zapasów fizycznych. Koszt uzupełnienia 18 RP pozostaje referencyjny. Podstawowe wejścia C2 pozostają abstrakcyjne, rozstawienie 10 s to testowa wartość AW-07.

## Skończone przydziały i koszty

Generator wychodzi od sześciu manifestów AW-05.1, mapuje typy legacy na kanoniczne karty AW-06 i zachowuje identyfikatory istniejących kitów oraz ich assetów, początkową aktywną obsadę jednostek jako listę kitów, ceny bazowe i odblokowania. Przekonfigurowuje tylko wskazane egzemplarze rezerwowe na etapie tworzenia manifestu. Brak automatycznej zmiany konfiguracji w trakcie meczu. Pula fizyczna jest skończona i statyczna; identyfikator assetu występuje raz. Konfiguracje korzystają z tych samych kadłubów UH-60A, M35, UAZ, GAZ, BTR-D, Mi-8. Dodatkowe stanowiska to +18 RP za każdy dodatkowy etat w konfiguracji w stosunku do karty bazowej, bez ujemnego kosztu. To uproszczona reguła cenowa, nie wycena specjalistycznego sprzętu.

Osobne dodatkowe przydziały (liczby kumulatywne):
| Karta | Kompania | Wzmocniona | Batalion | Cena robocza RP |
|---|---:|---:|---:|---:|
| CH-47C | 1 | 2 | 3 | 450 |
| BMD-1K | 1 | 1 | 2 | 364 |
| UAZ-452A | 1 | 1 | 2 | 145 |
| D-30 holowana | 0 | 1 | 2 | 340 |

To jawne przydziały projektowe, nie potwierdzone historyczne etaty. D-30 nie zastępuje automatycznie Nony ani BMD-2. BMD-1K jest osobną dopuszczoną pulą z AW-05.3, a nie darmowym zwykłym BMD-1. Ceny tymczasowe oparte o robocze punkty odniesienia; CH-47C 450 jako oddzielna hipoteza, BMD-1K 310 + 3*18, UAZ-452A 145 według lekkiego transportu, D-30 340 według M102. Ceny nie są cenami zakupu realnego sprzętu. Holowane aktywa reprezentowane w ledgerze jako team; nadal nie są samobieżne i wymagają późniejszego adaptera transportu. Planistyczne przydziały spoza mapy zachowane, niewykonywalne.

Ponownie wygenerowano stanowiska AW-06, zachowano tożsamość w pasujących stanowiskach i liczby rezerwistów AW-05.1. Zmiany obsad przed rozpoczęciem meczu nie są tworzeniem ludzi podczas meczu. Kwalifikacje są nadal ogólne (kind:role), nie potwierdzono wyszkolenia konkretnego typu pojazdu ani historycznych etatów. Nie modyfikowano wcześniejszych manifestów referencyjnych.

| Skala | USA start/odwód | ZSRR start/odwód | USA personel (rezerwiści) | ZSRR personel (rezerwiści) |
|---|---:|---:|---:|---:|
| Kompania | 8/13 | 8/18 | 114 (19) | 123 (22) |
| Wzmocniona | 9/41 | 10/49 | 266 (40) | 278 (46) |
| Batalion | 11/84 | 12/99 | 508 (75) | 521 (86) |

W największej skali wszystkie 50 kart AW-06 są reprezentowane; status combatReady=false dla każdego kitu. Są wzywalne wyłącznie w eksperymentalnym modelu ledger, nie w walce legacy. Nie przywrócono żadnego hold/exclude. W obu trybach tej samej skali identyczny przydział i personel.

## Próby ekonomii bez walki

Budżet teoretyczny = początkowe RP + dochód do limitu czasu, bez overflow, kosztów uzupełnień i strat. Najtańsze maksimum: sortowanie skończonej puli po cenie, bez uwzględnienia czasu odblokowań/dostaw. Próba zamówień: niezależny ledger dla każdej strony, co 60 s kupuje dostępne i opłacalne kity w kolejności unlock, ID (pomija aktualnie zbyt drogie), rezerwuje je przez HOME. Nie wysyła ich ani nie potwierdza przybycia w tej próbie; nie ma walki, logistyki ani zużycia personelu. To nie strategia AI ani wynik meczu.

| Skala / tryb | Budżet USA / ZSRR | Wartość odwodu USA / ZSRR | Najtańsze maksimum | Zamówienia w próbie |
|---|---:|---:|---:|---:|
| Kompania Conquer | 1725/1900 | 3249/3645 | 9/11 | 8/11 |
| Kompania Extraction | 1550/1725 | 3249/3645 | 8/11 | 8/10 |
| Wzmocniona Conquer | 3675/3850 | 9688/10032 | 21/25 | 21/23 |
| Wzmocniona Extraction | 3350/3525 | 9688/10032 | 19/23 | 19/21 |
| Batalion Conquer | 7325/7500 | 19680/20222 | 43/49 | 42/42 |
| Batalion Extraction | 6750/6925 | 19680/20222 | 40/46 | 38/39 |

Równa liczba zamówień w jednym wierszu jest wynikiem deterministycznej próby, nie kryterium strojenia. Rzeczywista siła, liczba przybyłych jednostek, tempo walki, koszt zaopatrzenia i przydatność kart pozostają niezmierzone. Duży odwód daje wybór, nie obowiązek wezwania wszystkich jednostek. Nie ma gwarancji 50:50.

## Weryfikacja i reprodukcja

13/13 grup testów wykonanych w izolowanym JS na dokładnych źródłach repozytorium, z prostym CommonJS loaderem i odpowiednikiem assert. Sprawdzono sześć manifestów, cały katalog, pochodzenie, zachowanie puli, brak powielonych osób i assetów, zachowanie listy startowej i liczebności rezerw, addytywne skale, deterministyczne przydziały dla obu trybów, dodatni przyrost przepustowości, 50/50 cykli call/dispatch/arrival/loss z potwierdzeniami C2, trwałość straty, zachowanie RP, cap, anulowanie, koniec meczu, odrzucanie niepoprawnej konfiguracji. Początkowa próba końca meczu użyła nieaktualnej rewizji, poprawiono test. Nie uruchomiono pełnej regresji Node ani meczów symulacyjnych. Przejście testów nie oznacza zatwierdzenia balansu.

- node simulation/design/compile-aw08.js — generuje 6 manifestów i summary.json w simulation/generatedAW08.
- node simulation/tests/aw08.test.js — powtarza próby.
- npm run build w simulation generuje także AW-05.1; npm test rozszerzony o AW-08. W tym wykonaniu nie uruchamiano poleceń Node z rzeczywistego checkoutu.
- Konfiguracja w economy-aw08.json; kompilator nie zmienia rdzenia. Limity wspólnych pul są wyliczane i kontrolowane podczas generowania manifestu, nie ma jeszcze runtime refit. Host nadal odpowiada za fizyczne dostawy i ruch.

## Bramka AW-09

AW-08 zaliczony jako eksperyment domenowy. AW-09: skończone magazyny, źródła i odbiorcy zasobów, wspólne przestrzenie ładunkowe, transakcje transferu, stany załadunku i rozładunku oraz bezpowrotna utrata przewożonego zaopatrzenia. C2 i przydziały z AW-07/08 powinny korzystać z jednego rejestru. W następnych etapach zmierzyć tempo zakupów przy kosztach logistycznych i faktycznych dostawach. Pełna integracja, profil bojowy, historyczna certyfikacja i walidacja balansu pozostają otwarte.
