# Iteracja II — sieć komunikacyjna i podłoże

Do grafu dodano cztery lokalne stanowiska i siedem połączeń. Zachodnia ścieżka przechodzi od polany przy Riedweg przez obrzeże sadu Oberhof. Wschodnia ścieżka wiedzie miedzą Sattelwald. Przez plac drewna biegnie osobny, wolniejszy dojazd łączący leśnictwo ze składem. Stanowiska piesze używają wartości terenu, osłony i ukrycia już występujących na mapie. Zachowano wszystkie najkrótsze odległości do oryginalnych punktów z obu startów. Dotyczy to ruchu pieszego i pojazdów.

Asfalt oznacza trasę `road`, a wcześniej pokryte asfaltem trasy `dirt` mają nawierzchnię gruntową. Riedweg i Forstzufahrt mają lokalnie żwirową nawierzchnię. Drogi, grunt, ścieżki, mokra łąka, błoto, skała, woda i las otrzymują rozróżnialną warstwę wizualną i klasy odczytywane przez inspekcję Godota. Wizualizacje `riedweg-siec`, `holzlager-siec` i `sattel-siec` są dostępne z poziomu spaceru.

Obie reprezentacje nowych łączników używają współrzędnych `via`. Symulator przechodzi wzdłuż kolejnych odcinków i stosuje istniejące wartości ruchu według typu nawierzchni. Zamiana stron obejmuje także punkty pośrednie. Symulator kieruje rozkaz na stanowisko. Gracz może wybrać inną trasę, zlecając marsz przez nazwane stanowisko pośrednie.

Audyt Godota obejmujący 13 stanowisk, 21 tras, 2876 prób osi, 3746 prób krawędzi i 35 dojść przeszedł bez błędów. Testy rozkazów potwierdziły dojście obu frakcji na stanowiska piesze oraz odrzucenie rozkazu pojazdu. Wynik jest taki sam po zamianie startów. Błoto i głębokość wody są metadanymi sceny. Model ugrzęźnięcia zależny od mokrości podłoża pozostaje poza zakresem działania obecnego symulatora.
