# Audyt AW-36: Weryfikacja historyczna i prawna (ALPENFRONT v0.9)

Data: 2026-12-07

## 1. Zakres kontroli
Audyt obejmuje wszystkie **50 kart jednostek** w `simulation/design/unit-catalog-aw06.json`, katalog pojazdów `simulation/design/vehicle-catalog-1985.json`, scenariusz `simulation/design/scenario-1985.json` oraz generator tożsamości `simulation/core/person_identity_v2.js`.

## 2. Zgodność historyczna (rok 1985)
- **USA — 101st Airborne Division (Air Assault):**
  - Wyłącznie wyposażenie będące w służbie w 1985 r.: M16A1/M203, M60, M21 (zamiast późniejszego M24), M47 Dragon, BGM-71 TOW, FIM-92A Stinger Basic, M224 60 mm, M102 105 mm, M151A2, M35A2, UH-60A, CH-47C, OH-58A, AH-1S Cobra.
  - Struktura 9-osobowej drużyny piechoty powojennej/1985 oraz organiczna sekcja M47 Dragon w składzie startowym `company`.
- **ZSRR — WDW (VDV):**
  - Wyłącznie wyposażenie służbowe 1985 r.: AK-74/RPK-74, PKM, SWD, 9K111 Fagot, 9K32M/9K310, 2B14 Podnos 82 mm, ZU-23-2, D-30 122 mm, UAZ-469, GAZ-66, BMD-1, BMD-1K, BTR-D, Mi-8, Mi-24.
  - Jawne bramki wykluczenia: **BMD-2** (wprowadzony dopiero w 1985/później w ograniczonych partiach) pozostaje wykluczony (`exclude`), a `2S9 Nona-S` oznaczona zgodnie z polityką `vehicle-catalog-1985.json`.
  - 6-osobowa drużyna desantowa oraz osobna 3-osobowa załoga BTR-D.
- **Frakcje sojusznicze (`CSLA`, `ALPINE`):** jawnie odroczone poza v0.9 bez fabrykowania niedostępnego uzbrojenia.

## 3. Zgodność prawna i oznaczenia
- **Brak zakazanych symboli i nazw:** kod, JSON-y, mapy i interfejsy (2D Viewer / Greybox 3D) nie zawierają zakazanych symboli politycznych, realnych danych osobowych ani zastrzeżonych znaków towarowych marek komercyjnych (nazwy wojskowych desygnatów państwowych typu M35, UH-60A, BMD-1, GAZ-66 są powszechnymi oznaczeniami historyczno-wojskowymi).
- **Generator tożsamości (`person_identity_v2.js`):** korzysta wyłącznie z abstrakcyjnych, pospolitych pul imion i nazwisk oraz historycznych stopni wojskowych epoki (USA / ZSRR 1985), deterministycznie hashowanych bez odniesień do rzeczywistych osób.
- **Brak zewnętrznych zależności objętych restrykcyjnymi licencjami:** projekt działa w 100% na wbudowanych modułach Node.js 22+ i czystym HTML5/Canvas bez zewnętrznych bibliotek lub zasobów CDN.

## 4. Werdykt AW-36
**ZALICZONE** — zautomatyzowana weryfikacja 50/50 kart, braku zakazanych ciągów i metadanych historycznych włączona do `simulation/tests/aw33_39_finalization.test.js`.
