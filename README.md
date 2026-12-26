# ALPENFRONT: 1985 — Pakiet Projektowo-Symulacyjny v0.9.0

Deterministyczny rdzeń domenowy, symulator taktyczny z terenem i Fog-of-War, AI doktrynalne (USA 101st Airborne vs ZSRR WDW), Simulation Lab v0.9 oraz interaktywne prototypy 2D i Greybox 3D dla gry wojennej **ALPENFRONT: 1985** (pipeline docelowy: **Kuźnia Animacji + Godot**).

---

## Najważniejsze dokumenty dla zespołu

1. **[Skonsolidowany GDD v0.9 (`docs/ALPENFRONT_v0.9_GDD.md`)](docs/ALPENFRONT_v0.9_GDD.md)** — jedyne aktualne źródło prawdy: kanon wrzesień 1985, reguły domenowe `R-01`–`R-16`, zakres v1.0 dla Godot oraz pełny **kontrakt integracyjny API** (`observe`, `submitOrders`, replay).
2. **[Przegląd gotowości v0.9 (`docs/audits/AW-39_Readiness_Review.md`)](docs/audits/AW-39_Readiness_Review.md)** — zestawienie wszystkich 40 etapów (`AW-00`–`AW-39`) i dowody weryfikacji.
3. **[Raport walidacji balansu (`docs/audits/AW-24_32_Integration_And_Balance_Validation.md`)](docs/audits/AW-24_32_Integration_And_Balance_Validation.md)** — wyniki 256 pełnych meczów empirycznych, analiza neutralności i kalibracje `H1`–`H5`.
4. **[Audyt historyczny i prawny (`docs/audits/AW-36_Historical_Legal_Audit.md`)](docs/audits/AW-36_Historical_Legal_Audit.md)** — weryfikacja 50 kart wyposażenia z 1985 r.
5. **[Protokół playtestów ludzi (`docs/playtests/AW-38_Human_Playtest_Protocol.md`)](docs/playtests/AW-38_Human_Playtest_Protocol.md)** — instrukcja sesji i eksportu telemetrii `alpenfront-playtest-v0.9`.
6. **[Plan grafiki, ruchu i wydajności](docs/PLAN-GRAFIKI.md)** — bieżące zadanie, porównania Waldpass i praca w krótkich sesjach.
7. **[Dokumentacja zmian graficznych w Waldpass](docs/GRAFIKA-WALDPASS.md)** — porównania, pomiary, receptury materiałów i testy.
8. **[Zmiany i innowacje, 22–25 grudnia 2026](docs/ZMIANY-I-INNOWACJE.md)** — przegląd commit po commicie, z podziałem na gałęzie.

---

## Szybkie uruchomienie (wymagany Node.js 22+, zero zależności zewnętrznych)

```bash
cd simulation

# 1. Pełna regresja 29 zestawów testów (AW-02..AW-39 + audit_fixes):
npm test

# 2. Interaktywny Viewer 2D / Sandbox ('/') oraz Greybox 3D ('/greybox3d') na porcie 3085:
npm run sim:view

# 3. Simulation Lab v0.9 (macierz doktryn 4x4, weryfikacja SHA-256 replayu):
npm run sim:lab -- --cmd verify-replay --map lab-extraction --mode extraction --base-seed 1985
npm run sim:lab -- --cmd matrix --map waldpass --mode conquer --scale company --seeds 2 --format md
```

---

## Gra w Godocie (Godot 4.6, jeden projekt w katalogu głównym)

Po pobraniu repozytorium jedno polecenie przygotowuje wszystko do gry (potrzebne: Python 3.11+, Node 22+, Godot 4.6, git):

```bash
python3 bake_all.py --verify
```

Skrypt pobiera Kuźnię (repozytorium Skills, przypięty commit) do `.cache/`, zakłada własne środowisko Pythona (numpy, pillow), wypieka mapę Waldpass do `godot/waldpass/baked/`, sprawdza zgodność z kontraktem symulacji, importuje projekt w Godocie, a z `--verify` rozgrywa mecz bez okna i porównuje hash powtórki z Simulation Lab. Pierwszy raz trwa kilkanaście minut (sam wypiek ok. 6 min), kolejne uruchomienia kilka sekund, bo aktualnej mapy nie wypieka ponownie (`--force` wymusza). Godot spoza PATH: `--godot /ścieżka/do/godot` albo zmienna `GODOT`. Modele jednostek, animacje, sceny drużyn i ikony są w repozytorium i nie wymagają wypieku.

```bash
godot --path .
```

Menu główne: gra pojedyncza z wyborem strony (US lub VDV), mecz AI kontra AI, poligon ze wszystkimi jednostkami na Waldpass, podgląd mapy i zbrojownia drużyn. Klawisz F10 wraca do menu z każdej sceny.

Mecze rozstrzyga `MatchEngine` w procesie Node 22 (`simulation/tools/godot_bridge.js`), uruchamianym przez Godota: `node` musi być w PATH albo w zmiennej `ALPENFRONT_NODE`. W meczu (sterowanie wzorowane na Company of Heroes i WARNO, opis w `docs/PLAN-INTEGRACJI.md`, I3e):

- LPM zaznacza jednostkę, przeciągnięcie LPM zaznacza ramką, Shift dodaje do zaznaczenia, a dwuklik zaznacza wszystkie jednostki tego typu.
- PPM wysyła jednostki za osłonę pod kursorem (gra pokazuje to przed kliknięciem). Przeciągnięcie PPM ustawia front.
- Shift + PPM dodaje odcinek do kolejki, a F + PPM wybiera najszybszą drogę.
- PPM piechotą na transporcie: wsiadanie. U: wysadzenie. R: odwrót. C, potem LPM: własny dym (tylko jednostki, które go mają). Shift + C: zasłona artylerii (dowództwo, obserwator).
- Przytrzymane V: strefy widoczności zaznaczonej jednostki jak w WARNO (ciemne: nie widzi, kreskowane: wróg może się ukryć, czyste: wykryje) i linia wzroku do kursora. Shift + V: strefy z miejsca pod kursorem.
- G: tryb ognia (swobodny, odpowiedź, wstrzymaj).
- Ctrl + 1–9 zapisuje grupę, a 1–9 ją zaznacza.
- Kamerę przesuwają WASD i krawędzie ekranu, obracają Q/E i ŚPM, przybliża kółko.
- B: posiłki. Spacja: pauza. F9: wydajność. F10: menu.

```bash
# Audyt osadzenia 50 jednostek na terenie (szczelina pod stopami, kołami i płozami):
godot --headless --path . res://godot/scenes/Poligon.tscn -- --poligon-audit /tmp/poligon.json

# Mecz z Godota przez pomost ma hash replayu Simulation Lab:
godot --headless --path . -s res://godot/tests/bridge_replay_test.gd -- --mode conquer --seed 1985
```

---

## Struktura repozytorium

- `docs/` — GDD v0.9, raporty audytowe (`audits/`), protokół playtestów (`playtests/`), status roadmapy (`ROADMAP_STATUS.md`).
- `simulation/core/` — transakcyjny `VersionedStore`, `FormationLedger` i 10 domen (`personnel`, `command`, `logistics`, `transport`, `equipment`, `medical`, `experience`, `support`, `extraction`, `conquer`).
- `simulation/design/` — kanoniczne pliki JSON (`scenario-1985.json`, `unit-catalog-aw06.json`, `economy-aw08.json`, 4 mapy w `maps/`), `map_contract.js` i kompilatory manifestów.
- `simulation/engine/` — deterministyczny symulator terenowy `MatchEngine`, geometria LOS/dym/wysokości `terrain_los.js`, profile 50 kart `combat_profiles.js` i CLI.
- `simulation/ai/` — bez-oszustwowy rdzeń `SharedAI` (ścisły Fog-of-War), 4 profile USA, 4 profile VDV, 3 osobowości i 3 poziomy kompetencji.
- `simulation/lab/` — Simulation Lab v0.9 (`stats.js` — przedziały Wilsona/bootstrap/SHA-256; `runner.js`).
- `simulation/tools/` — lokalny serwer HTTP (`viewer-server.js`), 2D Viewer/Sandbox (`viewer.html`) i Greybox 3D (`greybox3d.html`).

---

## Status prawny
Wszelkie prawa zastrzeżone — szczegóły w pliku [LICENSE](LICENSE).
