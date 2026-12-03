# AW-01 — neutralność techniczna, iteracja A

Data: 2026-12-03. Status: **częściowo zaliczony, pozostaje otwarty**. Referencja AW-00/v0.8. Nie zatwierdzać balansu. Archiwum robocze ALPENFRONT_AW01_Neutrality_Update.zip (163 pliki), SHA-256 `6076c56ed0c2178f3eb4220c432ce7e0d60ec9ff70abb0f1dc71a0a67e78b6d2`. Archiwum i kod dostarczono osobno, nie przesłano ich do repozytorium. `game-data.json` pozostaje bajtowo identyczny z AW-00: `a5d140c96fc10d60dfabcee4692233a4f2ca33d913bdd49f870919c73171f656`. Brak zmian kart, cen, rezerw, ekonomii, ukrytych handicapów. Silnik: `7250d17efbc639a0f0c96ad8dc15225e3880d37bad9148f527c9ba0a285dd37a`.

## Poprawki
- Kwalifikacja uczestników sporu o odbiór skrzyni; tylko rzeczywiście uprawnione jednostki mogą wstrzymać odbiór.
- FIFO ekstrakcji wg rozpoczęcia pracy i lokalnego numeru jednostki; jedna kwalifikująca się praca na strefę i tick, brak blokowania przez niesprawny/przygnieciony pojazd.
- Wyładunek niezależny od globalnego ID, orientacja na LAB, dobór eskorty wg distanceOrder; unikalne lokalne numery wydzielonych załóg i zdobytych kadłubów.
- Przełączniki swapRngStreams i reverseIdAllocation, niezależne od pozycji startowej. Replay v9.
- Zachowano wspólne zasady Extraction, w tym pojazd naziemny.

## Dowody
90/90 regresji, 8/8 P0, 9/9 nowych testów; Chromium PASS. Pełne pary na seedach 300–303, obie mapy, mirror P0: po 8/8 zgodności pozycji, ID, RNG, zamiany etykiet (pozycja+RNG+ID) i reverse planowania. 40/40 zgodnych wyników, czasu, punktów i telemetrii. Reverse 8/8 zgodnych SHA-256. To nie dowód pełnej transakcyjności commitów. Dodatkowo w starej wersji v0.8 na seedach 100–105 zamiana wyłącznie RNG dała 6/6 odwróconych wyników wraz z telemetrią; nie dowodzi przyczyny całego dawnego wyniku 76:24.

## Niezależne seedy
Plan 300–399/mapę, przerwany limitem wykonania; wszystkie ukończone próby zachowane. 67 bazowych meczów + 40 kontrolnych = 107; dodatkowo 6 prób starej wersji. Sparowanych meczów nie liczymy jako nowych seedów.

| Mapa | N | USA | VDV | Remis | Wynik USA (remis 0,5) | Wilson 95% dla W/N |
|---|---:|---:|---:|---:|---:|---|
| LAB City | 33 | 20 | 13 | 0 | 60,6% | 43,7–75,3% |
| LAB Extraction | 34 | 21 | 12 | 1 | 63,2% | 45,0–76,1% |

Oba przedziały dla proporcji wygranych obejmują 50%; próba niewystarczająca do potwierdzenia neutralności, punktowa bramka 45–55% niezaliczona. Nie wykonywano nowej serii rzeczywistych frakcji.

## Potwierdzony blokujący błąd
remaining_conflicts.js: dwie jednostki różnych frakcji równocześnie pobierają ostatnią jednostkę A z neutralnej skrzyni. Przy pierwszym przydziale ID USA uzyskuje 1 A, VDV 0; po zmianie kolejności USA 0, VDV 1. To negatywny test, nie zaliczona bramka. Pozostałe współdzielone operacje także wymagają audytu, w tym konflikty rezerwacji budowy, przejmowanie obiektów i szkody obszarowe.

## Następny zakres AW-01
1. Wspólne planowanie i arbitraż konkurujących operacji bez preferencji globalnego ID.
2. Testy odwróconej kolejności faktycznego commitu oraz porównanie znormalizowanego stanu.
3. Nowa, kompletna seria N>=100 niezależnych seedów/mapę po finalizacji kodu. Nie mieszać wyników wersji.
4. Utrzymać plan asymetrii; AW-02/AW-03 można projektować na papierze, bez zatwierdzania balansu. Fixed-point, PCG32, pełna transakcyjność i determinizm międzyplatformowy nadal otwarte.

Pełny raport, kod, CSV/JSONL, logi testów i skrypty reprodukcji są w dostarczonym ZIP. `run_matrix.sh work-plan.txt` pomija ukończone wyniki i umożliwia odtworzenie serii w tym samym wydaniu. Nie trwają obliczenia w tle.
