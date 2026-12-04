# AW-07 — mobilne dowództwa ALPENFRONT: 1985

Data: 2026-12-04. Baza d378b41. Status: działający opcjonalny moduł domenowy w FormationLedger, nie integracja z mapą. Wszystkie siedem kart C2 z AW-06: us_cmd, us_m35_c2, us_uh60_c2, vdv_cmd, su_uaz_c2, su_gaz_c2, su_bmd1k. Aliasy legacy z katalogu, walidacja strony, rodzaju i stanowisk. Pozostałe dwie frakcje bez zmian; US/VDV nadal kompatybilny model 1v1.

## Mechanika
- Jeden VersionedStore zawiera RP, osoby, konkretne kity, stan węzłów C2 oraz trasy zamówień. Żaden węzeł nie przyznaje nowych sił, RP ani magazynów. Nie powiela puli UH-60A, M35, UAZ, GAZ lub personelu.
- Stan węzła: stowed → deploying → deployed. Zaufany host zgłasza abstrakcyjne siteId, stationary, eligible, landed; zmiana lub utrata kwalifikacji miejsca zamyka punkt. Śmigłowiec nie aktywuje C2 w locie. Czas konfiguracji zadany przez manifest (10 s w testach, NIE finalny balans). Aktywacja wymaga aktywnej jednostki i rzeczywiście przydzielonego kwalifikowanego oficera oraz radiooperatora z AW-06. Nie wprowadzamy premii do walki, morale ani ekonomii.
- Zranienie, śmierć lub odłączenie kluczowej osoby, utrata/wycofanie kitu powodują dezaktywację czynnego lub konfigurowanego węzła w tej samej transakcji. Przywrócenie obsady nie aktywuje automatycznie węzła. Stanowiska niekrytyczne nie są sztucznie wymagane do funkcji command. Sprawność jest na razie stanem assigned z AW-03, nie modelem HP/urazów.
- Stałe wejścia HOME_US i HOME_VDV są jawnie wybieranymi abstrakcyjnymi alternatywami; utrata wszystkich mobilnych punktów nie blokuje całkowicie wezwania skończonej rezerwy. Nie oznacza to bezpiecznej drogi lub teleportacji. W przyszłości host sprawdza realną dostępność wejścia. To decyzja projektowa, nie polecenie użytkownika.
- Call pobiera RP, rezerwuje istniejący kit i zapisuje docelowy punkt oraz epokę w jednej transakcji. Każda dostawa ma własną rewizję. Dispatch/arrival wymaga potwierdzenia hosta z aktualnym unitId, kitRevision, event, target, epoch, revision i ponownej walidacji gotowości. Minimalny czas transportu z AW-02 nadal obowiązuje. Nie używać confirmed jako dowodu rzeczywistej obecności bez adaptera mapy.
- Gdy punkt odbioru przestaje działać, kit nadal jest ordered lub in_transit, a RP pozostają rozliczone. Gracz/host musi jawnie przeadresować zamówienie. Brak automatycznej zmiany celu, refundacji lub straty. Nowa aktywacja tego samego punktu ma inną epokę; stary komunikat nie może aktywować dostawy. Anulowanie tylko przed dispatch zgodnie z AW-02. Utrata podczas transportu jest trwała, z dyspozycjami osób; nie jest automatycznie skutkiem utraty dowództwa.
- Reconcile sprawdza zmiany personelu i kitu przed atomową publikacją. Rewizje punktu i trasy monotoniczne. Powtórzone identyczne zgłoszenie site jest no-op. Brak ukrytego wyboru kolejności między stronami.

## API i integracja
Manifest opcjonalnie zawiera command:{schema:1,setupSeconds:N}. Wymagany personnel i przynajmniej jedna karta C2 per strona. Zwykłe manifesty AW-05 nie mają tej opcji, zachowują poprzednie API. Nowa domena nie dopisuje sama nowych jednostek do manifestu. Testowy manifest nie jest kampanią.
- commandView() — odczyt homes, nodes, routes i gotowości (null przy opt-out).
- commandEvent(side,id,revision,type,args) — zaufane site/deploy/activate/pack.
- call(side,id,kitRevision,destination) — włączony C2 wymaga jawnego celu.
- reroute(side,id,kitRevision,routeRevision,destination) — tylko ordered/in_transit.
- event(side,id,kitRevision,type,outcomes,delivery) — przy dispatch/arrival delivery={confirmed:true,unitId,kitRevision,event,target,epoch,revision}; loss nie wymaga działającego C2.
- batch(call/cancel) przenosi destination; brak bezpośredniej autoryzacji sieciowej.
API to granica domeny dla zaufanego hosta, nie interfejs niezweryfikowanego klienta. Potwierdzenia, ruch, fizyczne dostawy, faktyczna dostępność stałego wejścia, zajętość, transport personelu i zaopatrzenia, aktywacja w UI, synchronizacja kolejki, multiplayer pozostają adapterami. Nie ma pojemności kolejki ani kosztu zmiany trasy; AW-08/09/10 mają ustalić przepustowość, zasoby i fizyczne czasy. Dowództwo nie punktuje Extraction. Nie zmieniono katalogu historycznego, cen, liczebności, parametrów bojowych ani reguł trybów.

## Weryfikacja
24 grupy testów AW-07 na rzeczywistych modułach repozytorium i nowych źródłach w izolowanym środowisku JS z prostym CommonJS loaderem i odpowiednikiem assert. Sprawdzono 7 typów i po 2 krytyczne stanowiska, opóźnienie aktywacji, utratę przed/w trakcie dostawy, stale token, ponowną aktywację, rezerwę, nieudane operacje bez mutacji, legacy opt-out oraz odwróconą kolejność batch. Potwierdzenia są związane z konkretnym kitem, rewizją i fazą dostawy; dodatkowe próby odzyskania oficera i wezwania rezerwowego C2. Ponownie wykonano dokładny skrypt AW-06 (1137 prób). Zapisano test Node i rozszerzono npm test; nie uruchomiono pełnej regresji Node w tej sesji. Nie przeprowadzano meczów. Nie twierdzimy, że moduł działa już w starym symulatorze ani że awarie C2 są zweryfikowane fizycznie na mapie.

AW-08: zaprojektować ekonomię skali, ustalić skończone przydziały C2 i wspólne pule pojazdów, wygenerować manifest kampanii z command oraz przeliczyć personel i RP. AW-09/10: zasoby, transport i dostawy, bez teleportacji. AW-12/13: personel i obrażenia. AW-01/AW-33 pozostają bramkami integracyjnymi.
