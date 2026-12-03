# AW-01 — iteracja D: arbitraż i neutralność techniczna

Data: 2026-12-03. **Status: konkretne konflikty naprawione; pełna bramka AW-01 nadal otwarta.** Nie zatwierdzać balansu i nie zmieniać statystyk w celu osiągnięcia 50:50.

## Referencja
- Pakiet `ALPENFRONT_AW01_Transactional_Arbitration.zip`, 347 wpisów, SHA-256 `daaa1b05fa1f3926968212ebd6eb3e9bfb2fdeecd815917eda552d68d3d3bd11`. Dostarczony jako osobne archiwum; nie przesłano ZIP ani źródeł do repozytorium.
- Silnik D, replay v12, SHA-256 `051984c64881df878e27bb0801c9887a20ea33abd090cb7d507f1c2238b45a60`.
- Dane kanoniczne `a5d140c96fc10d60dfabcee4692233a4f2ca33d913bdd49f870919c73171f656`, identyczne z AW-00; bez zmian 43 kart, 31 profili uzbrojenia, cen, rezerw i ekonomii.
- Node 22.16.0, Python 3.13.5.

## Naprawy
1. FIFO współdzielonych zapasów, seedowany priorytet równoczesnych żądań niezależny od globalnego ID. 479/1000 rozstrzygnięć dla USA w predefiniowanym teście remisu.
2. Odwracalny commit rozłącznych komponentów transferów; jawny arbitraż konkurujących żądań, zachowanie zasobów i pojemności.
3. Arbitraż przybycia i rezerwacji budowy, ponowna walidacja piętra i holowania; odległość i seedowane remisy przy wyborze celów obszarowych, kolejka wsparcia i efektów walki bez globalnego ID jako priorytetu.
4. Odroczenie anulowania prac i zwrotu B do fazy commit; migawka HP/modułów bez referencji do mutowalnych pól.
5. Pełny serwis lotniczy wraz z flarami, kredyty rezerw medycznych i walidacja awaryjnego lądowania przeniesione do commit.
6. Guard fazy ruchu dla frakcji, struktur, skrzyń, celów i przydziałów; 50 zapisów commit w złożonym teście, zero zakazanych w fazie odczytu, identyczny SHA-256 przy odwróceniu planowania.

## Weryfikacja D
125/125 testów (90 regresji, 8 P0, 9 A, 12 B, 2 C, 3 D, 1 guard), Chromium PASS. Pełna seria 200 meczów bazowych na seedach 400–499/mapę, mirror P0. Dodatkowo 24/24 kontrole pozycji, ID, RNG, etykiet, odwróconego planowania i faktycznego commitu niezależnych transferów na seedach 400–401 obu map. Osobna kopia diagnostyczna z odwróconym rzeczywistym commitem AI: 4/4 identycznych hashy pełnych meczów. Nie liczymy kontroli sparowanych jako nowych niezależnych seedów.

| Mapa | N | USA | VDV | Remis | Score USA | Wilson 95% W/N | Bramka punktowa |
|---|---:|---:|---:|---:|---:|---|---|
| LAB City | 100 | 43 | 57 | 0 | 43% | 33,7–52,8% | niezaliczona |
| LAB Extraction | 100 | 43 | 52 | 5 | 45,5% | 33,7–52,8% | zaliczona |

Score = (W + 0,5D)/N, Wilson dotyczy W/N; bootstrap score zapisany w CSV. Przedziały obejmują 50%, co nie dowodzi równoważności. Punktowego progu nie zmieniono po obejrzeniu danych.

B: 200 bazowych + 12 kontrolnych, C: 105 bazowych + 12 kontrolnych (przerwana po dalszych poprawkach), D: 200 bazowych + 24 kontrolne. D–B: 212/212 identycznych hashy; D–C: 117/117. Wyników iteracji nie łączono. Warm worker: 3/3 porównań z osobnymi procesami. Brak nowej serii rzeczywistych frakcji, ponieważ AW-01 dotyczy neutralności narzędzia.

## Bramka i pozostałe zadania
Pełna transakcyjność wszystkich subsystemów nie została potwierdzona. Rozliczenie konkurujących szkód i wsparcia nadal jest sekwencyjne wg jawnej kolejki. Brak jednolitego rejestru zbiorów odczytu/zapisu, odwracania commitów wszystkich rozłącznych operacji oraz autorytatywnej kolejki poleceń graczy przypisanych do ticka. Scenariusze P1 nie zastępują pełnej walidacji P1. Należy stworzyć jednolity mechanizm transakcji zamiast kolejnych lokalnych wyjątków. Punktowy próg miasta również niezaliczony; nie jest to podstawa do wymuszenia 50:50. Fixed-point, PCG32, modularność, cross-runtime pozostają AW-33. Nie przechodzić do implementacji nowych systemów rezerw bez jawnego rozstrzygnięcia tych bramek. Projektowanie AW-02 na papierze pozostaje możliwe.

Pakiet zawiera kod D, wcześniejsze źródła B/C, surowe wyniki, testy, logi, SHA256SUMS, kontrakt faz `TRANSACTION_CONTRACT.md`, raport `AW01_REPORT.md` oraz instrukcję reprodukcji. Wszystkie obliczenia tej iteracji zakończono, brak pracy w tle.