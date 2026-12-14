# ALPENFRONT 1985 — grafika, ruch i wydajność

**Kierunek.** Z wysokości kamery RTS gracz od razu rozpoznaje drogę, skraj lasu, położenie drużyny i kierunek jej ruchu. Po zbliżeniu widzi ciężar pojazdu, pracę nóg i różnice materiałów. Inspiracją jest czytelność WARNO. Własny charakter gry budujemy wokół alpejskiej doliny pod koniec września 1985 roku.

## Gdzie wrócić po przerwie

- **Teraz — 1.1.** Ustalić trzy odtwarzalne kadry Waldpass. Potem zacząć od trawy na średnich ustawieniach (2.1).
- **Baza —** WWIII `1c097ad`, Skills `07a90392`, Godot 4.6.3. Gałąź `graphics/visual-quality-performance`. [Stan integracji](PLAN-INTEGRACJI.md) opisuje grę do I5c.
- **Sprawdzone na bazie —** wypiek mapy, zgodność powtórki z Lab, 21 kontroli sceny meczu i osadzenie 50 jednostek. Pomiaru płynności na sprzętowym GPU jeszcze brakuje.

### Jak korzystać z planu

Jeden podpunkt to propozycja na jedną sesję. Możemy zmienić kolejność, podzielić zadanie lub je skreślić, jeśli porównanie obrazów albo pomiar wskazuje lepszy kierunek. Przy zmianie priorytetu wystarczy poprawić „Teraz” i dopisać powód. Jeśli zadanie rośnie, kończymy najpierw jeden kadr, jeden materiał lub jeden klip.

1. Na starcie sprawdź `git status -sb` i `git log -5 --oneline`. Po odtworzeniu środowiska sprawdź także gałąź na origin. Zachowaj lokalne zmiany.
2. Zrób mały commit po pierwszym odtwarzalnym wyniku, kolejny po poprawce i sprawdzeniu. Przed długim wypiekiem zabezpiecz źródła. Wysyłaj postęp na gałąź roboczą i sprawdzaj zgodność skrótów lokalnego i zdalnego commita. Przy braku dostępu zaznacz, że kopia jest tylko lokalna.
3. Na koniec zaktualizuj „Teraz” i dopisz przy zadaniu krótki wynik, sposób odtworzenia oraz co zostało. Odhaczaj wykonane prace. Ocenę Dawida, pomiar GPU i testy zapisuj osobno. Przy przerwanej pracy oznacz commit jako WIP i podaj pierwszą czynność po powrocie.
4. Przy zmianie obrazu pokaż PRZED/PO w tym samym kadrze. Dla ruchu użyj krótkiej sekwencji. Po ocenie wybieramy, co warto przenieść na kolejne zasoby.

### Co porównujemy

- Najpierw typowe oddalenie RTS na średnich ustawieniach. Zbliżenie służy do oceny detalu, szeroki plan do wychwycenia migotania, nagłego zanikania i utraty orientacji.
- Porównujemy ten sam sprzęt, rozdzielczość, ustawienia, trasę kamery i moment meczu. Po rozgrzaniu sceny zapisujemy medianę i 95. percentyl czasu klatki w ms, liczbę wywołań rysowania oraz, jeśli dostępne, zużycie pamięci GPU. Przy dużym rozrzucie powtarzamy próbę.
- Budżet ustalimy po pomiarze na słabszym komputerze. Do tego czasu pilnujemy kosztu względem wersji wyjściowej. W chmurze bez GPU można sprawdzić geometrię, import i logikę. Wynik FPS z takiej sesji nie określa wymagań gry.
- Kuźnia dostarcza generatory, przepisy i eksport. Zaczynamy od [źródeł Waldpass](../godot/waldpass/README.md) lub [przepisów modeli](../assets/README.md). Zmianę wspólnego generatora sprawdzamy też na drugim przykładzie. Godot odpowiada za prezentację, a MatchEngine za stan meczu. Przy zmianie samej grafiki oczekujemy niezmienionej powtórki.

## 1. Powtarzalne porównania

- [ ] **1.1 Kadry.** Wykorzystać istniejące widoki Waldpass i poligonu. Zapisać ustawienia kamery dla wioski z góry, skraju lasu z drogi i drużyny przy pojeździe. Po ponownym uruchomieniu odtworzyć ujęcia i porównać położenie punktów orientacyjnych.
- [ ] **1.2 Ruch kamery.** Zapisać krótki przejazd od zbliżenia do widoku strategicznego nad wioską. Powtórzyć go dwukrotnie i oznaczyć miejsca widocznych przeskoków detali.
- [ ] **1.3 Pomiar.** Rozszerzyć istniejące statystyki F9 w `godot/scripts/Graphics.gd` o zapis próbek z jednego przejazdu. Sprawdzić obliczenia na znanym zestawie czasów klatek.
- [ ] **1.4 Punkt odniesienia.** Na dostępnym komputerze z GPU zmierzyć ten sam przejazd na niskich i średnich ustawieniach. Zapisać konfigurację sprzętu, wyniki i wstępny cel płynności. Bez GPU można równolegle pracować nad 2.1.
