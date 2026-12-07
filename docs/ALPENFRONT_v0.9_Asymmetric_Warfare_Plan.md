# ALPENFRONT: 1985 — plan v0.9: Asymmetric Warfare

> **Uwaga (2026-12-07):** Ten plik jest historycznym dokumentem planistycznym roadmapy `AW-00`–`AW-39` (wszystkie 40 etapów zostało zrealizowanych). Aktualnym, wiążącym źródłem prawdy dla zespołu twórców gry (**Kuźnia Animacji + Godot**) jest **[ALPENFRONT_v0.9_GDD.md](ALPENFRONT_v0.9_GDD.md)** oraz przegląd gotowości **[AW-39_Readiness_Review.md](audits/AW-39_Readiness_Review.md)**.

**Status:** zrealizowany (wszystkie etapy AW-00 – AW-39 zamknięte w v0.9.0).  
**Punkt odniesienia:** Simulation Lab v0.8 / GDD v1.0-RC2.  
**Data decyzji:** 2026-12-03.

## 1. Nadrzędna decyzja projektowa

> Symetria szans, nie symetria możliwości. Nie balansujemy BMD względem M113, lecz całą doktrynę VDV względem całej doktryny 101st Airborne.

Obie frakcje mają różne mocne i słabe strony, odmienną krzywą nauki, styl dowodzenia oraz strukturę jednostek. Gracz ma osiągać zwycięstwo dzięki umiejętności wykorzystania własnych narzędzi i adaptacji do przeciwnika, nie dzięki ukrytym bonusom. Inspiracją jest filozofia zróżnicowanych frakcji Company of Heroes, a nie założenie o konkretnych wynikach jego AI.

**Cel:** przy porównywalnych kompetencjach i reprezentatywnej mieszance skutecznych stylów obie strony mają porównywalne szanse w każdym trybie. Robocza bramka 45–55% jest kryterium oceny, nie celem funkcji optymalizującej parametry w trakcie meczu. Nie wymagamy 50:50 dla każdej kombinacji strategii.

## 2. Diagnoza v0.8

W serii laboratoryjnej raportowano 80% zwycięstw USA w Conquer i 24% w Extraction. Kontrola identycznych katalogów dała odpowiednio 52% i 76%. Każda konfiguracja zawierała 25 niezależnych seedów, rozgrywanych w obu pozycjach. Zgodność 100/100 par po zamianie pozycji nie dowodzi neutralności identyfikatorów frakcji, a zgodność 8/8 par odwróconego planowania nie dowodzi transakcyjności wszystkich operacji. Wyniki stanowią hipotezy do dalszej weryfikacji, nie zatwierdzony balans.

Obecny model testuje głównie bezpośrednią walkę i realizację celów przez uniwersalne AI. Nie pozwala jeszcze wiarygodnie wycenić unikatowej wartości transportu, rozpoznania, wsparcia i logistyki. Nie należy kompensować tej luki zwiększaniem DPS ani kopiowaniem odpowiedników między frakcjami.

## 3. Tożsamość frakcji

| Obszar | 101st Airborne (USA) | VDV (ZSRR) |
|---|---|---|
| Fundament | Aeromobilność, elastyczność, informacja | Mechanizacja, tempo, organiczne wsparcie |
| Piechota | Większe, samodzielniejsze drużyny | Mniejsze, liczniejsze niezależne drużyny |
| Transport | Łatwiejszy dostęp do transportu lotniczego; naziemny jako wsparcie | Pojazdy naziemne jako integralna część zgrupowania |
| Wsparcie | Elastyczne przydziały i specjalizacja | Mobilne wsparcie organiczne |
| Logistyka | Rozproszone i elastyczne punkty obsługi | Utrzymanie sprawności większej liczby pojazdów |
| Słabości | Koszt jednostek, ograniczony lekki pancerz, zależność od dostępności lotnictwa | Koszty utrzymania sprzętu, mniejsze drużyny, zależność od transportu naziemnego |
| Wartość doświadczenia | Zachowanie doświadczonych ludzi | Zachowanie wyspecjalizowanych operatorów i załóg |

Są to kierunki projektowe, nie zatwierdzone mnożniki ani twierdzenia o dokładnych historycznych etatach. Obie strony mogą wybierać alternatywne style; żadna doktryna nie jest przymusowa.

## 4. Reguły projektowania jednostek i ekonomii

- Każda z **50 kart USA/ZSRR** (rozszerzonych z bazy 43 kart v0.8 po audycie historycznym AW-05/06; frakcje ČSLA i Bundesheer + Alpini pozostają w odłożonym zakresie AW-05.2) ma rolę, warunki użyteczności, koszt alternatywny, słabość, zależność od wsparcia oraz dostępny sposób przeciwdziałania w grze.
- Nie tworzyć odpowiednika każdej jednostki tylko po to, aby wyrównać katalog.
- Dostępność, rezerwy, czas dostawy, wymagania logistyczne, koszt i pojemność są niezależnymi dźwigniami. Najpierw badać, która z nich ogranicza użyteczność roli.
- Zachować skończone zapasy, indywidualne XP i utratę doświadczenia wraz ze stratą człowieka, uzupełnienia, obsługę pojazdów, teren, LOS i transport.
- Nie zmieniać statystyk bez hipotezy, scenariusza pomiarowego, jawnego diffu danych i testu kontrolnego. Nie wymuszać równości HP × DPS.
- Wszystkie ograniczenia gracza obowiązują AI. Brak bonusów do obrażeń, widoczności, pieniędzy, trafień, rezerw i ukrytej pomocy dla przegrywającego.
- Ekonomia ma umożliwiać używanie charakterystycznego sprzętu przed rozstrzygnięciem meczu. Cel 6–10 zakupów na gracza traktować jako hipotezę projektową, nie niezależny dowód jakości.

## 5. Tryby i mapy

**Extraction:** zachować obowiązkowy sprawny pojazd naziemny z wolną ładownią do punktowania. Transport lotniczy pozostaje mechaniką przemieszczania ludzi, nie obejściem reguły ewakuacji celu. Projektować różnorodne strefy terenu i dostępne opcje obsługi misji, aby obie tożsamości frakcji miały znaczenie. Nie wracać do sztucznej minimalnej godziny wygranej. Zmierzyć aktywność w przedziałach czasu, czas bez dostępnych decyzji i rozkład czasu zakończenia. Rozwiązać konflikty ładunku i obustronną blokadę zgodnie z jednolitymi regułami.

**Conquer:** sektory o różnorodnej charakterystyce (zabudowa, otwarte obszary, zieleń, przemysł). Rozważyć jawne funkcje sektorów: zaopatrzenie, serwis, rozpoznanie, infrastruktura lotnicza, rezerwy i punkty zwycięstwa. Każda korzyść musi mieć mierzalny wpływ i koszt alternatywny. Nie wprowadzać frakcyjnych mnożników punktów.

**Mapy:** zachować symetryczne LAB jako kontrolę techniczną. Mapy właściwe nie muszą być geometrycznie identyczne; muszą zapewniać porównywalne możliwości realizacji celu przez obie doktryny. Testować obie pozycje i rotację niezależnie od tożsamości frakcji.

## 6. AI i osobowości

Wspólny silnik reguł, wspólne API rozkazów, ten sam zakres dostępnej informacji, ten sam budżet obliczeniowy. Oddzielić profil preferencji od mechaniki symulacji. Profil ma ustalać priorytety ról, zakupów, gospodarowania zasobami oraz wyboru celów gry; nie zmienia statystyk i nie może odczytywać ukrytego stanu przeciwnika.

Profile początkowe USA: aeromobilny, piechoty, wsparcia, mieszany. Profile VDV: zmechanizowany, piechoty, artyleryjski, mieszany. Dopuszczalne dodatkowe osobowości defensywna i agresywna, niezależne od frakcji. Poziomy trudności różnią kompetencje decyzyjne, nie legalność działania.

Każdy profil musi mieć test scenariuszowy dowodzący, że rzeczywiście korzysta z przypisanych mechanik, i telemetrię nieudanych decyzji. Nie porównywać dojrzałego profilu jednej strony z niedopracowanym profilem drugiej jako dowodu balansu.

## 7. Roadmapa (kanoniczna 40-punktowa, zsynchronizowana z `docs/ROADMAP_STATUS.md`)

Poniższa 40-punktowa numeracja (`AW-00`–`AW-39`) zastępuje pierwotną 10-punktową listę roboczą. Bieżący stan wykonania każdego etapu utrzymywany jest w [`docs/ROADMAP_STATUS.md`](ROADMAP_STATUS.md).

| ID | Priorytet | Etap | Kryterium ukończenia |
|---|---|---|---|
| AW-00 | P0 | Zabezpieczenie referencji | Zamrożona baza v0.8, hash danych, seedy i powtarzalny baseline |
| AW-01 | P0 | Neutralność techniczna | Kwalifikacja LAB (swap pozycji, ID, RNG, kolejności) + transakcyjny `VersionedStore`; pełna migracja/integracja pozostaje bramką przed balansem |
| AW-02 | P0 | Skończone zgrupowania | Rejestr skończonych kitów, rewizji i trwałych strat w `VersionedStore` |
| AW-03 | P0 | Odwody i rezerwy osobowe | Indywidualni żołnierze, kwalifikacje, dyspozycje strat i XP bez produkcji ludzi |
| AW-03.1 | P0 | Imiona, nazwiska i stopnie | Deterministyczna, czysto wizualna tożsamość żołnierzy per narodowość |
| AW-04 | P0 | Reorganizacja struktur frakcji | Trzy addytywne skale (`company`, `reinforced`, `battalion`) i deterministyczny kompilator |
| AW-05 | P0 | Audyt historyczny wyposażenia | Przesiew historyczny kart i źródeł (uzupełniony przez AW-05.1–05.3: kanon 1985, 4 frakcje z priorytetem USA/ZSRR, zamrożony katalog pojazdów) |
| AW-06 | P0 | Audyt istniejących i nowych jednostek | 50 kart USA/ZSRR, stanowiska, role, zasoby `A/X/F/B/M`, wspólna pojemność i kontrakt `evaluateAction`/`checkLoad` |
| AW-07 | P0 | Mobilne dowództwa | Węzły C2, załoga, epoki punktów odbioru, atomowe `call` i jawny `reroute` |
| AW-08 | P0 | Ekonomia i zakupy | Sześć manifestów skali, wspólne pule kadłubów, ceny i przepustowość RP bez strojenia zwycięstw |
| AW-09 | P0 | Asymetryczna logistyka | Skończone zapasy, magazyny bazowe, puste FOB, atomowe transfery i księgowanie strat |
| AW-10 | P0 | Transport i wsparcie lotnicze | Abstrakcyjny ruch, lot, przewóz całych drużyn, wspólna pojemność i kontrakt akcji lotniczych |
| AW-11 | P0 | Pojazdy i OPL VDV | Flagi sprawności (`mobility`/`operation`/`communication`), naprawy za kredyty `B` i gotowość OPL |
| AW-12 | P0 | Medycyna i ewakuacja | Indywidualni ranni, stabilizacja za `M`, przewóz, łóżka bazowe i powrót z zachowaniem XP |
| AW-13 | P0 | Doświadczenie, uzupełnienia i załogi | Reguły wpływu/przyrostu XP, przydziały i kwalifikacje istniejących rezerw bez produkcji ludzi |
| AW-14 | P0 | Wsparcie spoza mapy | Skończone pule wsparcia artyleryjskiego/lotniczego/zaopatrzeniowego z budżetów planistycznych, bez darmowych zasobów |
| AW-15 | P0 | Extraction | Reguły celu ekstrakcji, obsługa `objectives` w `TransportDomain`/`LogisticsDomain`, konflikty ładunku i brak sztucznej blokady czasowej |
| AW-16 | P0 | Conquer | Sektory o zróżnicowanych funkcjach (zaopatrzenie, serwis, rozpoznanie, lotnictwo, VP) z mierzalnym kosztem alternatywnym |
| AW-17 | P1 | Waldpass | Mapa kampanijna nr 1 z testami dostępności, tras i neutralności pozycji |
| AW-18 | P1 | Eisenbrück | Mapa kampanijna nr 2 z testami dostępności, tras i neutralności pozycji |
| AW-19 | P0 | LAB | Zaktualizowane mapy kontrolne LAB (Conquer + Extraction) pod nowy model domenowy |
| AW-20 | P0 | Wspólny rdzeń AI | Jedno API rozkazów, brak dostępu do ukrytego stanu przeciwnika, wspólny budżet decyzyjny i telemetria odrzuconych rozkazów |
| AW-21 | P0 | AI USA | Profile 101st Airborne (aeromobilny, piechoty, wsparcia, mieszany) korzystające z własnych mechanik |
| AW-22 | P0 | AI VDV | Profile VDV (zmechanizowany, piechoty, artyleryjski, mieszany) korzystające z własnych mechanik |
| AW-23 | P1 | Osobowości i kompetencje AI | Poziomy kompetencji i osobowości (defensywna/agresywna) bez zmiany legalności reguł |
| AW-24 | P0 | Testy scenariuszowe jednostek | Każda z 50 kart przechodzi test roli, kosztu i kontrmechaniki w symulacji |
| AW-25 | P0 | Testy neutralności | Pełna kwalifikacja neutralności na zintegrowanym silniku (swap pozycji, ID, RNG, kolejności) |
| AW-26 | P0 | Testy ekonomii i logistyki | Pomiar wydatków, niedoborów `A/X/F/B/M`, czasu oczekiwania i przepustowości dostaw w meczach |
| AW-27 | P0 | Testy mechanik | Integracyjne testy C2, transportu, napraw, medycyny, XP i wsparcia spoza mapy |
| AW-28 | P0 | Macierz doktryn AI | 4 × 4 profile na mapę, ≥100 niezależnych seedów/komórkę z obu pozycji (3 200 meczów/mapę) |
| AW-29 | P1 | Strategie dominujące | Identyfikacja i analiza strategii bez skutecznej odpowiedzi przeciwnika |
| AW-30 | P1 | Jednostki nieprzydatne | Analiza kart o zerowym/marginalnym użyciu i diagnoza wąskiego gardła (koszt/dostępność/rola) |
| AW-31 | P1 | Kalibracja rzeczywistych luk | Jedna hipoteza na zmianę, kontrola regresji między trybami, weryfikacja na zbiorze holdout |
| AW-32 | P0 | Niezależna walidacja | Ponowna kwalifikacja na nieoglądanych seedach holdout z przedziałami Wilsona i bootstrap |
| AW-33 | P0 | Modularność i determinizm | Deterministyczny replay, fixed-point / brak dryfu międzyplatformowego, rozdzielone moduły silnika |
| AW-34 | P1 | Skonsolidowany GDD | Jeden aktualny dokument GDD zsynchronizowany z plikami JSON i numerowanymi regułami |
| AW-35 | P0 | Simulation Lab v0.9 | Powtarzalne narzędzie uruchamiania serii meczów, telemetrii i raportów statystycznych |
| AW-36 | P1 | Weryfikacja historyczna i prawna | Ostateczna kontrola nazw, oznaczeń, źródeł historycznych i zgodności prawnej |
| AW-37 | P1 | Greybox 3D | Prototyp 3D z czytelnym terenem, LOS, skalą i podstawowym UI rozkazów |
| AW-38 | P1 | Playtesty ludzi | Testy porównywalnych graczy z zamianą frakcji i pozycji; ocena czytelności i sprawczości |
| AW-39 | P0 | Przegląd gotowości | Końcowy audyt warunków odbioru v0.9 i decyzja o zamknięciu wersji |

Nie zatwierdzać balansu (`AW-31`/`AW-32`) przed przejściem integracyjnych bramek technicznych (`AW-25`). Zanim powstanie pełny zestaw 40 etapów, zalecany jest wczesny **Vertical Slice** (minimalny działający mecz na 1 mapie w skali `company`) w celu wczesnej weryfikacji adapterów i wydajności.

## 8. Protokół pomiaru

1. **Kontrola techniczna:** identyczne katalogi, zasoby i profile; niezależna zamiana pozycji, etykiet frakcji, identyfikatorów i kolejności. Inwarianty rozliczenia ticka oraz deterministyczny replay. Bramka 45–55% punktowego wyniku dla każdej mapy kontrolnej; oceniać również różnice par i niepewność, nie wyłącznie średnią.
2. **Testy ról:** wszystkie 50 kart USA/ZSRR; scenariusze mierzą konkretne działanie, koszt, niezawodność oraz reakcję na kontrmechanikę. Sam zakup lub istnienie encji nie zalicza testu.
3. **Macierz doktryn:** 4 × 4 profile na mapę. Minimum 100 niezależnych seedów na komórkę w serii kwalifikacyjnej, każdy seed z obu pozycji (3200 meczów na mapę). Próby strojenia odseparować od seedów walidacyjnych.
4. **Metryki:** W/D/L, wynik punktowy (W + 0,5D)/N, czas, aktywność celów, zakup i użycie kart, wydatki, zużycie i braki zasobów, straty, doświadczenie, wykorzystanie zdolności oraz nieudane rozkazy. Przedziały Wilsona dla proporcji zwycięstw; przedziały dla wyniku z remisami i różnic par przez bootstrap po niezależnych seedach.
5. **Interpretacja:** oddzielać wyniki według mapy, trybu, profilu i poziomu kompetencji. Nie maskować 80:20 w jednym trybie przez 20:80 w drugim. Nie wymagać wyrównania każdego pojedynku profili; badać istnienie skutecznych odpowiedzi i brak strategii dominującej wszystkie inne.
6. **Walidacja graczy:** porównywalny poziom umiejętności, zmiana frakcji i pozycji, oddzielna ocena łatwości nauki i sufitu umiejętności. AI jest instrumentem badawczym, nie substytutem playtestów.

## 9. Warunki odbioru v0.9

- [ ] Neutralność techniczna potwierdzona, pozostałe ograniczenia jawnie udokumentowane.
- [ ] Obie frakcje mają odmienny, działający styl gry oraz co najmniej kilka wartościowych alternatyw.
- [ ] Każda karta ma sprawdzoną rolę; nieużywane karty są analizowane, a nie ukrywane.
- [ ] Oba tryby umożliwiają realne wykorzystanie zalet obu frakcji.
- [ ] Wyniki kwalifikacyjne z niezależnymi seedami i przedziałami niepewności; cel 45–55% per tryb przy porównywalnych kompetencjach.
- [ ] Brak ukrytych handicapów, dynamicznej korekty wyniku, kopiowania statystyk dla symetrii i selekcji korzystnych seedów.
- [ ] Jeden aktualny GDD, wersjonowane dane i testy regresji.

**Definicja sukcesu:** jedna gra, dwie filozofie dowodzenia, wiele skutecznych stylów, porównywalne szanse zwycięstwa.

## 10. Status, otwarte decyzje i granice

Ten dokument utrwala uzgodniony kierunek. Nie stanowi potwierdzenia implementacji v0.9 ani zatwierdzenia balansu. Proponowane parametry, szczegóły sektorów i profile ekonomii wymagają eksperymentów. Wcześniejsze otwarte zobowiązania techniczne (pełna transakcyjność, fixed-point, determinizm międzyplatformowy, modularność) nie zostają anulowane.

**Otwarte decyzje projektowe i architektoniczne wymagające rozstrzygnięcia przed pełną integracją:**
- **Silnik walki:** decyzja, czy migrować kod legacy v0.8 (z zewnętrznego archiwum), czy zbudować nowy lekki rdzeń walki bezpośrednio na `VersionedStore`.
- **Termin kampanii (AW-05.2):** wybór między końcem września a początkiem listopada 1985 (wpływa na `calendarMonth`, stopnie USA `SP4`/`SPC` i oprawę map).
- **Początkowe RP VDV (AW-08):** weryfikacja odziedziczonej różnicy +175 RP na start dla ZSRR — wyzerować jako czysty baseline albo przetestować jawnie jako hipotezę w `AW-26`.
- **Pojemność BMD-1 (AW-06):** rozstrzygnięcie 4 miejsc desantu względem 6-osobowej drużyny Desantników.
- **Przedziały ufności AW-01E:** ponowna kwalifikacja neutralności na zintegrowanym silniku w `AW-25` (w AW-01E przedziały 95% Wilsona/bootstrap i kohorta holdout City nie mieściły się w całości w paśmie 45–55%).
