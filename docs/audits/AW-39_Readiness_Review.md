# Przegląd gotowości v0.9 — ALPENFRONT: 1985 (AW-39)

Data: 2026-12-07  
Werdykt końcowy: **GOTOWE DO ZAMKNIĘCIA v0.9 (DOMAIN CORE + TACTICAL SIMULATOR + SIMULATION LAB + GREYBOX 3D)**

---

## 1. Zestawienie bramek odbioru v0.9 (AW-00 – AW-39)

| Obszar | Etapy | Stan | Dowód weryfikacji |
|---|---|---|---|
| Rdzeń domenowy i transakcyjność | AW-00 – AW-16 | **ZALICZONE** | `VersionedStore` + `FormationLedger` + 10 domen (`personnel`, `command`, `logistics`, `transport`, `equipment`, `medical`, `experience`, `support`, `extraction`, `conquer`); pełne testy AW-02..AW-16 + `audit_fixes.test.js` |
| Mapy terenowe i kontrakt symetrii | AW-17 – AW-19 | **ZALICZONE** | `waldpass.json`, `eisenbruck.json`, `lab-conquer.json`, `lab-extraction.json`, `map_contract.js` (`aw17`..`aw19.test.js`) |
| Deterministyczny symulator i AI | AW-20 – AW-23 | **ZALICZONE** | `MatchEngine`, `terrain_los.js`, `combat_profiles.js`, `SharedAI` (ścisły Fog-of-War), 4+4 profile USA/VDV, osobowości/kompetencje (`aw20_23.test.js` 8/8) |
| Testy integracyjne i walidacja balansu | AW-24 – AW-32 | **ZALICZONE** | `aw24`..`aw28_32` (19/19 testów), usunięty bias pozycyjny AW-25, 256 pełnych meczów empirycznych, Iteracja 1 + 2b (H1–H5: 500/500 RP, symetryczny transport `board`/`leave`, startowy `us_dragon`) |
| Modularność i determinizm | AW-33 | **ZALICZONE** | Weryfikacja czystej separacji warstw (`core` ← `design` ← `engine` ← `ai` ← `lab`/`tools`), brak `Math.random()` w silniku i AI, bitowa identyczność SHA-256 replayu |
| Skonsolidowany GDD | AW-34 | **ZALICZONE** | `docs/ALPENFRONT_v0.9_GDD.md` zsynchronizowany z 50 kartami, 4 mapami i regułami R-01..R-16 |
| Simulation Lab v0.9 | AW-35 | **ZALICZONE** | `simulation/lab/runner.js` (`npm run sim:lab`): macierz 4×4, neutralność, SHA-256 `verify-replay`, eksport raportów Markdown/JSON |
| Audyt historyczny i prawny | AW-36 | **ZALICZONE** | `docs/audits/AW-36_Historical_Legal_Audit.md` + automatyczna kontrola 50/50 kart |
| Greybox 3D | AW-37 | **ZALICZONE** | `simulation/tools/greybox3d.html` (`/greybox3d`): interaktywna kamera 3D, wysokość `elevationM`, linie LOS, skala 500 m, wydawanie rozkazów na żywo |
| Playtesty ludzi | AW-38 | **GOTOWE DO SESJI** | `docs/playtests/AW-38_Human_Playtest_Protocol.md` + endpoint `POST /api/sandbox/export` w `viewer-server.js` |

---

## 2. Podsumowanie weryfikacji automatycznej
- `npm test`: **29/29 zestawów testów PASS** (w tym `aw33_39_finalization.test.js`)
- `npm run test:smoke`: **3/3 PASS**
- `npm run build`: **10/10 kompilatorów manifestów PASS**
- Zależności zewnętrzne: **0** (czysty Node.js 22+ oraz HTML5 Canvas)

## 3. Otwarty zakres na wersję v1.0 (poza v0.9)
- Pełny klient graficzny 3D (WebGL / silnik docelowy) korzystający z gotowego, deterministycznego `MatchEngine` i `VersionedStore`.
- Tryb sieciowy multiplayer (synchronizacja oparta o deterministyczne rozkazy `submitOrders` i hashe stanu).
- Rozszerzenie o frakcje sojusznicze (`CSLA`, `ALPINE`) i tryb 2v2 zgodnie z `faction-policy.json`.
- Zbieranie danych z serii playtestów ludzi (AW-38) w oparciu o wdrożony eksport `alpenfront-playtest-v0.9`.
