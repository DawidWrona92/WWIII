# Iteracja I — Audyt urbanistyki, architektury i dostępności (Eisenbrück 1985)

Data: 2026-12-17 | Gałąź: `eisenbruck-3d` | Kontrakt: `simulation/design/maps/eisenbruck.json` (bez zmian balansu/sektorów)

## 1. Wyniki audytu działek i skrzyżowań (`source/audit_city.py`)

Sprawdzono wszystkie **972** budynki (poza taborowymi), **168** żywopłotów/ogrodzeń i **66** ulic w scenie.

| Kategoria nieprawidłowości | Przed (`iter1-audit-before.json`) | Po (`iter1-audit-after.json`) | Status |
|---|---:|---:|---|
| `building_road_overlap` (budynek zachodzi na jezdnię/skrajnię) | 9 | **0** | ✅ naprawione |
| `building_no_access` (brak dostępu do ulicy ≤ 36 m) | 35 | **0** | ✅ naprawione |
| `building_building_overlap` (przenikanie OBB budynków) | 0 | **0** | ✅ czyste |
| `hedge_blocks_access` (żywopłot/mur blokuje jezdnię lub wjazd) | 35 | **0** | ✅ naprawione |
| `monotonous_grid_rows` (sztywne rzędy siatki w dzielnicach mieszkaniowych) | 2 | **0** | ✅ naprawione |
| **Łącznie** | **81** | **0** | ✅ **100% usuniętych** |

## 2. Rejestr naprawionych obiektów i kwartałów

### A. Naprawione kolizje landmarków z ulicami (9 obiektów)
- `Ostmarkt_Uhrturm` — przesunięty na północ od `Ostallee` (`2142, 726`), z zachowaniem roli wieży zwiadowczej bazy VDV.
- `Hochhaus_Oststadt` — odsunięty od skrzyżowania `Oststadt_EW_645` (`1365, 666`).
- `Getreidesilo_Bahnhof`, `Lokschuppen`, `Gueterhalle_1`, `Gueterhalle_2` — cofnięte w głąb placu manewrowego stacji towarowej z zachowaniem pełnego dostępu od `Suedbrueckenstrasse`.
- `Rathaus_Eisenbrueck` — wyrównany do pierzei `Marktplatz` (`978, 722`).
- `Volksschule_Ost` — cofnięta za linię zabudowy przy boisku szkolnym (`1470, 768`).
- `Hauptbahnhof` — odsunięty o 5 m na północ od `Ringstrasse_Sued` (`886, 889`, `d=13 m`).

### B. Nowe ulice dojazdowe i likwidacja martwych działek (35 obiektów)
- Dodano funkcjonalne drogi lokalne: `Hangarweg` (dojazd do hangarów i wieży lotniska), `Werksstrasse_Sued` (południowa brama i place składowe huty `Eisenwerk`), `Westwerk_Nord` i `Westwerk_Sued` (dziedziniec tartaku `Altes Werk West`), `Ostmarkt_Ring` (pętla targowa bazy wschodniej).

### C. Zastąpienie szachownicy naturalnymi pierzejami ulicznymi (`_populate_street_frontage`)
- Dzielnice **Villenviertel** i **Arbeitersiedlung** zostały przebudowane z regularnej siatki na zabudowę podążającą za geometrią każdej ulicy:
  - zmienna głębokość cofnięcia działki, zróżnicowane typy domów i delikatna rotacja dopasowana do stycznej ulicy;
  - wygenerowane jawne **podjazdy / dojścia** (`driveway`) od jezdni do wejścia każdej posesji (wypiekane na `ground_albedo.png`);
  - wolnostojące **garaże i budynki gospodarcze** na zapleczu działek willowych i robotniczych (łączna liczba struktur wzrosła z 747 do **1086**).

### D. Żywopłoty i ogrodzenia (`eb_dressing.py`)
- Dodano kontrolę skrajni drogowej oraz przerw na podjazdy — żaden żywopłot/mur nie przecina jezdni ani wjazdu na posesję (`35 → 0`).

### E. Horyzont alpejski (`eisenbruck.gd`)
- Dodano `CULL_DISABLED` na materiale `AlpineHorizon`, dzięki czemu otaczające pasmo górskie jest widoczne ze wszystkich kamer RTS i ulicznych.

## 3. Rendery porównawcze PRZED / PO (`reviews/`)
- `iter1-porownanie-wille.webp` — Villenviertel (siatka bez podjazdów → pierzeje z podjazdami, garażami i pasmem Alp)
- `iter1-porownanie-starowka.webp` — Altstadt i Alte Brücke (0 kolizji z drogami, czyste pierzeje)
- `iter1-porownanie-panorama.webp` — Panorama zachodu doliny (81 → 0 błędów audytu + widoczne góry)
- Komplet 8 widoków po Iteracji I: `iter1-01-overview-west.webp` .. `iter1-08-street-bridge.webp`.

## 4. Słabe strony do kolejnych iteracji (uczciwa lista)
- **Iteracja II (teren, rzeka, huta, kolej):** dno doliny w centrum jest nadal dość płaskie (brakuje subtelnego mikroreliefu i wilgotnych obniżeń/oczek przy brzegach rzeki), pasmo `AlpineHorizon` ma zbyt gładką sylwetkę, a torowisko stacji i rozjazdy wymagają dokładniejszego połączenia i wykończenia przejazdów.
- **Iteracja III (geometria, PBR, zieleń):** kościół St. Barbara wciąż ma schodkowy dach (do zamiany na gładki pryzmat), auta cywilne i drzewa w `MultiMesh` są uproszczone z bliska, a zieleń miejska wymaga dodatkowej warstwy krzewów, żywopłotów i dzikich chwastów przy torach/hucie.
- **Iteracja IV (audyt krawędzi i pustych przestrzeni):** krawędzie mapy na północy (przy A9) i na południu mają jeszcze rzadsze pasy przejściowe; brakuje również fizycznych kolizji budynków (`StaticBody3D`).
