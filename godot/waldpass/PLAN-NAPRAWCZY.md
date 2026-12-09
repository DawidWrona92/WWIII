# Plan naprawczy Waldpass — stan

Źródło: plan naprawczy z 2026-12-09 (sześć etapów) i decyzje Dawida. Każdy etap kończy się audytem i obrazami PRZED/PO do oceny.

| Etap | Zakres | Stan |
|---|---|---|
| 1 | Pipeline, wydajność, białe modele, MultiMesh | ✅ `960c6b6` |
| 2 | Skala 2000 × 1300 m, rzeźba, hydrologia | ✅ `e25ba70` |
| 3 | Naturalna sieć dróg i skrzyżowań | ✅ `5fa1fb8` |
| 4 | Przysiółki, lasy, miedze | ✅ `6e49b41` |
| 5 | Osłony dla piechoty i storytelling RTS | ✅ przyjęty 2026-12-09 ([przegląd](reviews/15-oslony-i-storytelling-rts.md)) |
| 6 | Mapa 3D spięta z symulacją i AI + resztki etapu 5 | 🔶 do oceny ([przegląd](reviews/16-mapa-symulacja-ai.md)) |

## Etap 6 — spięcie mapy 3D z symulacją i AI

- Dane symulacji z wypieku: długości tras, wysokości miejsc, osłona i ukrycie miejsc liczone z terenu i rozmieszczonych obiektów; kontrola zgodności `waldpass.json` z wypiekiem.
- Balans: równa liczba celów Extraction po obu stronach, porównanie czasów dojazdu do lasu z obu baz.
- AI: wybór bocznych tras piechoty pod ogniem i przy flankowaniu.
- Weryfikacja: neutralność w Simulation Lab dla Conquer i Extraction, odbiór w Godocie.
- Resztki etapu 5: rowy przydrożne wycięte w terenie, obiekty, których nie da się osadzić, pierścień osłon poza strefami lądowisk, cache modeli obiektów liczony z treści.

Etap 7 (późna górska jesień) skreślony decyzją Dawida z 2026-12-09: priorytetem jest mapa i rozgrywka; datę kanonu można zmienić później.
