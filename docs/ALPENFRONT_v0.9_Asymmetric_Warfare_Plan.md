# ALPENFRONT: 1985 — plan v0.9: Asymmetric Warfare

**Status:** przyjęty kierunek projektowy; implementacja i walidacja przed nami.  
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

- Każda z 43 kart ma rolę, warunki użyteczności, koszt alternatywny, słabość, zależność od wsparcia oraz dostępny sposób przeciwdziałania w grze.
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

## 7. Roadmapa

| ID | Priorytet | Zadanie | Kryterium ukończenia |
|---|---|---|---|
| AW-00 | P0 | Zamrozić bazę v0.8 i dane, przygotować manifest | Wersja, hash danych, seedy, konfiguracje i powtarzalny baseline |
| AW-01 | P0 | Domknąć neutralność techniczną | Testy identycznego katalogu z niezależnym swap pozycji, ID, RNG i kolejności; konflikty rozliczane bez przewagi strony |
| AW-02 | P0 | Uszczegółowić doktryny i audyt 43 kart | Macierz rola–wartość–słabość–koszt–kontrmechanika–test, brak bezcelowych kart |
| AW-03 | P0 | Dostosować dostępność sprzętu i ekonomię | Jednoczynnikowe eksperymenty, pomiar wydatków, niedoborów, zakupów, użycia i czasu oczekiwania |
| AW-04 | P0 | Przebudować cele i funkcje map pod oba style | Rytm Extraction bez blokady czasowej, różnorodność Conquer, testy dostępności i neutralności |
| AW-05 | P0 | Wspólny rdzeń AI oraz dwa zestawy profili | Każdy profil realizuje własne role w scenariuszach; brak cheatów; wspólne ograniczenia |
| AW-06 | P0 | Macierz eksperymentów i testy kompetencji | Niezależne seedy, obie pozycje, pełne wyniki z remisami, przedziały ufności |
| AW-07 | P1 | Kalibracja zidentyfikowanych luk | Jedna hipoteza na zmianę, kontrola regresji między trybami, holdout |
| AW-08 | P1 | Aktualizacja jednego GDD i symulatora | Aktualne JSON jako źródło liczb, numerowane reguły, testy, changelog |
| AW-09 | P1 | Playtesty ludzi i greybox 3D | Czytelność, różnorodność stylów, odczuwalna sprawczość i brak dominującej strategii |

Nie zatwierdzać balansu AW-07 przed przejściem AW-01. AW-02–AW-05 można projektować równolegle; rezultaty meczów traktować jako eksploracyjne do chwili spełnienia bramki technicznej.

## 8. Protokół pomiaru

1. **Kontrola techniczna:** identyczne katalogi, zasoby i profile; niezależna zamiana pozycji, etykiet frakcji, identyfikatorów i kolejności. Inwarianty rozliczenia ticka oraz deterministyczny replay. Bramka 45–55% punktowego wyniku dla każdej mapy kontrolnej; oceniać również różnice par i niepewność, nie wyłącznie średnią.
2. **Testy ról:** wszystkie karty; scenariusze mierzą konkretne działanie, koszt, niezawodność oraz reakcję na kontrmechanikę. Sam zakup lub istnienie encji nie zalicza testu.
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

## 10. Status i granice decyzji

Ten dokument utrwala uzgodniony kierunek. Nie stanowi potwierdzenia implementacji v0.9 ani zatwierdzenia balansu. Proponowane parametry, szczegóły sektorów i profile ekonomii wymagają eksperymentów. Wcześniejsze otwarte zobowiązania techniczne (pełna transakcyjność, fixed-point, determinizm międzyplatformowy, modularność) nie zostają anulowane.
