# AW-03 — skończony personel i rezerwy
Data: 2026-12-03. Status: zaliczony izolowany moduł domenowy. AW-04 może rozpocząć pracę nad strukturami frakcji. Integracja z walką, transportem, medycyną, AI i legacy nadal otwarta.

## Reguły
- Jeden niezmienny manifest osób i stanowisk. Każda osoba ma ID, stronę, kwalifikacje, XP, stan, bieżące stanowisko i rewizję. Brak API tworzenia ludzi w bitwie.
- Personel, kit i RP w jednym VersionedStore; wszystkie zmiany straty, przydziału i kosztu są atomowe. Rewizja odrzuca spóźnione zdarzenia. Przydział rezerwy rezerwuje wolne stanowisko i pobiera RP; nie może zakończyć się wcześniej niż czas transportu i potwierdzenie hosta. Brak automatycznej teleportacji, refundacji po wysłaniu lub automatycznego leczenia.
- Osoby przydzielone do zarezerwowanych kitów nie są dodatkową pulą uzupełnień. Zniszczenie kitu wymaga pełnej listy dyspozycji aktualnie przydzielonych osób: dead, wounded, detached, z ich aktualnymi rewizjami. Zniszczonego kitu nie można odtworzyć. Ocalali nie przechodzą automatycznie do odwodu. Śmierć ostatniego przydzielonego członka aktywnej drużyny infantry oznacza utratę kitu. Pusty sprzęt może pozostać sprawny; innych przypadków końca drużyny dotyczy jawne zdarzenie loss.
- Weteran zachowuje XP i ID podczas zranienia, leczenia, odzyskania, ponownej dostawy i zmiany stanowiska. Poległy oraz wycofany są stanami końcowymi w tej wersji.
- Uzupełnienia i transfery tylko na uprawnione, wolne stanowiska własnej aktywnej jednostki. Zablokowany przydział nie zmienia RP ani stanu. Po utracie docelowego kitu osoba w dostawie oczekuje jawnego rozstrzygnięcia (abort/death/wound), nie znika ani nie wraca automatycznie.
- Potwierdzenia fizycznej dostawy, ewakuacji, leczenia, odzyskania i transferu należą do zaufanego hosta. Nie wystawiać personEvent bezpośrednio graczowi. Nie ma jeszcze pozycji, modelu obrażeń, progów sprawności załogi, kosztu materiałów medycznych ani symulacji transportu.
- Koszt uzupełnienia 18 RP, 20 s dostawy i 60 s leczenia to parametry demonstracyjne, nie końcowy balans. Rezerwiści naziemni otrzymują deterministycznie rozdzielone kwalifikacje z istniejących ról; piloci/copiłoci mają odrębną pulę. Nie jest to historyczna struktura wyszkolenia.

## Fixture i wyniki
P1 USA: 241 przydzielonych + 45 rezerwy naziemnej + 4 pilotów = 290. VDV: 231+45+4=280. P0 USA 165+45=210, VDV 155+45=200, bez lotnictwa. Dane odziedziczone, nie zatwierdzony etat. SHA-256 źródła legacy a5d140c96fc10d60dfabcee4692233a4f2ca33d913bdd49f870919c73171f656.
- 35/35 regresji AW-02; 26/26 AW-03, w tym 6000 operacji na 40 seedach (977 zaakceptowanych, 5023 odrzuconych bez mutacji); pełny cykl 43 kart, test odwróconej kolejności stron; Chromium PASS.
- `node simulation/tests/aw02_smoke.js` i `node simulation/tests/aw03_smoke.js` odtwarzają próby kart i odzyskania weterana z projekcji referencyjnej.
- Moduły core/personnel.js (SHA-256 412c70159c3c325b3833dd8c8e607600a95a520b5ac2d673bc717cccc790734b) i core/formation_ledger.js (SHA-256 2fdece0e984a975502de2a6393ed74870afc9141965c9a223b4ea626174b610c) są identyczne z testowanymi lokalnie.
- Pełny pakiet z 4 manifestami, testami, źródłem danych i HTML dostarczono osobno. Nie przesłano ZIP ani pełnych testów do repozytorium. Nie wykonywano nowych meczów i nie zmieniano parametrów walki.

## Dalej
AW-04: struktury zgrupowań USA i VDV, odrębne role i kwalifikacje, pula egzemplarzy oraz personelu według skali bitwy. AW-05: weryfikacja historyczna. AW-12/13: rzeczywisty model medyczny, doświadczenie, sprawność oraz obsługa załóg. AW-01 i AW-33 nadal bramkują integrację, nie utrzymywać dwóch zapisowalnych kopii stanu. 
