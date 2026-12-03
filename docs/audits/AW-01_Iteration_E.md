# AW-01E — kwalifikacja neutralności i nowy rdzeń transakcyjny

Data: 2026-12-03. **Kwalifikacja punktowa LAB zaliczona. Gotowość do rozpoczęcia AW-02 jako izolowanego modelu. Pełny historyczny zakres AW-01 niezamknięty; integracja z legacy zablokowana do migracji.**

## Zmiany
- Wspólny scheduler operacji z jawnymi odczytami/zapisami i grupami konfliktu; precyzyjne footprinty transferów, konserwatywne `*` dla pozostałych starych operacji.
- Kolejka zewnętrzna per strona i tick, odizolowane wykonanie na kopii grafu, brak częściowych zmian odrzuconych rozkazów. Replay v13, kanoniczne dane przed zmianą orientacji mapy, status kolejki w UI.
- Nowy `VersionedStore`: niezmienne migawki, wersjonowane rekordy, kontrola preconditions i deklaracji, atomowa publikacja, niezmienniki i przejścia, jawny arbitraż konkurujących operacji. Jest niezależnym rdzeniem dla przyszłych AW-02/03, nie przemigrowanym stanem legacy.
- W tym commicie zapisano także dokładne, sprawdzone źródła `simulation/core/transaction.js` i `simulation/core/versioned_store.js`. Pełny symulator, testy, raporty i wyniki dostarczono osobnym ZIP-em; nie przesłano całego archiwum do repozytorium.

## Identyfikatory
- Pakiet `ALPENFRONT_AW01E_Transaction_Core.zip`: 742 pliki, SHA-256 `b356ba29663da188ce2172ce2d1328da0faa7b796bc39898a31ac5618bc151a8`. CRC ZIP i manifest zgodne.
- Silnik `96fc3b010d78666bd69c84d898700d031998a7fb4efa2e008f74690cc63cd36c`.
- Scheduler `ef8f09da2a043025949af3e0ca84697736c4f019408d8224d4f1b99845a11825`.
- Magazyn `36f5c659f55fddb3af2693014f772fae470d343a140e738a9c4cdb4c29294850`.
- Dane kanoniczne identyczne z AW-00: `a5d140c96fc10d60dfabcee4692233a4f2ca33d913bdd49f870919c73171f656`. Brak zmian 43 kart, 31 profili uzbrojenia, ekonomii, rezerw i reguł punktacji.
- Plan kwalifikacji zamrożony przed uruchomieniem: `27439e22a7313a280cc7eb604946a4a073804ced7ea203bd3c90fda8c7104a20`.

## Kwalifikacja
P0 mirror, 200 niezależnych seedów/mapę (400–599), wszystkie zaplanowane wyniki opublikowane. 400–499 to odtworzona referencja D, 500–599 to nowa kohorta. Nie stosowano sztucznych korekt, selekcji seedów ani zatrzymania po korzystnym wyniku.

| Mapa | Seedy | N | USA | VDV | Remis | Score | 45–55% |
|---|---|---:|---:|---:|---:|---:|---|
| City | 400–499 | 100 | 43 | 57 | 0 | 43% | NIE |
| City | 500–599 | 100 | 58 | 42 | 0 | 58% | NIE |
| City | 400–599 | 200 | 101 | 99 | 0 | 50,5% | TAK |
| Extraction | 400–499 | 100 | 43 | 52 | 5 | 45,5% | TAK |
| Extraction | 500–599 | 100 | 44 | 52 | 4 | 46% | TAK |
| Extraction | 400–599 | 200 | 87 | 104 | 9 | 45,75% | TAK |

Score=(W+0,5D)/N. 95% Wilson W/N: City 43,63–57,35%, Extraction 36,82–50,43%. Bootstrap score: City 43,5–57,5%, Extraction 39,0–52,5%. Przedziały obejmują 50%, lecz nie mieszczą się w całości w paśmie 45–55%. Punktowe kryterium całej zaplanowanej serii jest spełnione, kohorta holdout miasta nie spełnia go osobno. Nie dowodzi to równoważności statystycznej ani balansu rzeczywistych frakcji.

## Testy
- 200/200 wierszy D odtworzone dokładnie (hash i telemetria).
- 24/24 pełne pary kontroli pozycji, ID, RNG, etykiet, planowania i transferów; 4/4 diagnostyczne odwrócenie faktycznego commitu AI.
- 40/40 znormalizowane projekcje P0 mirror, dwie mapy, pięć wariantów, ticki 0/300/1800/6000; wyłączono globalne ID/PID i logi oraz normalizowano geometrię. Nie jest to pełny hash po transformacji.
- 159 testów automatycznych: 125 odziedziczonych, 16 E, 3 kolejki P1, 15 magazynu. Dwa testy Chromium PASS. 428 pełnych meczów finalnych/diagnostycznych. Kontroli sparowanych nie liczyć jako niezależnych seedów.
- Środowisko Node 22.16.0, Python 3.13.5. Wszystkie obliczenia zakończone.

## Bramka AW-02
Rekomendowana decyzja techniczna: rozpocząć AW-02 na niezależnym magazynie wersjonowanym, z manifestem skończonych egzemplarzy oraz niezmiennikami puli. AW-03 korzysta z tego samego rdzenia. Nie rozszerzać starej struktury stock/pop/people przez dopisywanie kolejnych wyjątków. Jedno autorytatywne źródło prawdy dla nowych rekordów; integracja wymaga zastąpienia starych ścieżek zamiast synchronizacji dwóch zapisowalnych kopii. Klucze przykładowe: kit:<id>, person:<id>, account:<side>, shipment:<id>, warehouse:<id>. Rezerwacja i debit RP jednym atomowym zapisem, strata trwała. Nie zmieniono składu batalionu.

## Niezamknięte i blokujące integrację
Wspólny scheduler nie jest jednolitym atomowym magazynem dla wszystkich subsystemów legacy. Rozliczenie konfliktujących szkód/wsparcia pozostaje sekwencyjne wg jawnej kolejki, szczegółowe footprinty poza transferem nie są wdrożone. Pełna walidacja P1, produkcyjny serwer rozkazów, fixed-point, PCG32, modularność i cross-runtime otwarte. Nie oznaczać oryginalnego pełnego AW-01 jako ukończonego; nie zatwierdzać asymetrycznego balansu. Można rozpocząć izolowany AW-02, lecz nie wolno podłączać go do legacy bez migracji i testów. VersionedStore jest reference kernel dla zaufanych funkcji, nie sandboxem ani gotowym serwerem; batch to seria atomowych operacji, nie globalna transakcja. Wymaga benchmarków przed produkcją.

Pełny kontrakt i skrypty w ZIP: TRANSACTION_CONTRACT_E.md, AW01E_REPORT.md, README.md, qualification-plan.txt, SHA256SUMS.txt. 
