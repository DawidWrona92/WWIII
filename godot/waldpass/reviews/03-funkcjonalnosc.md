# Iteracja III — podłoże, geometria i dane dla gry

**Przed.** Mieszane tekstury i kolizje opisywały scenę, ale integracja nie miała rozróżnienia podłoża, fizycznej blokady i wizualnej roślinności. Dwa lokalne dojazdy zatrzymywały się przy poboczu zamiast dochodzić do jezdni.

**Po.** Osie obu dojazdów przedłużono do istniejącej drogi. Wypiek zawiera 10 klas podłoża w rastrze 1 m oraz próbki wilgotności i głębokości. Godot umożliwia przełączanie podglądu klas klawiszem G. Świat przesyła osobne dane o podłożu i nachyleniu, roślinności bez kolizji oraz geometrii przecinającej promień. Typ kolizji rozróżnia m.in. bryłę domu, skałę, pień, ogrodzenie i skład. Zestaw nazw i barw jest w manifeście. Porównanie zwykłego kadru z widokiem diagnostycznym oraz legenda są w katalogu III.

**Kontrola.** AW-17 4/4 i wypiek 8/8. Natywny audyt ponownie sprawdził 20 połączeń Conquer i Extraction oraz 32 podejścia. Punkt drogi sklasyfikowano jako asfalt, oczko jako wodę o głębokości próbki 0,60 m, a poziomy promień w osadzie zatrzymał się na bryle domu. Potwierdzono obecność kępy roślinności w miejscu bez kolizji. Surowe pomiary kamery całej mapy i RTS są w pliku `performance.json` w katalogu III.

**Granica integracji.** Klasy i zapytania opisują reprezentację wizualną i fizyczną. Nie przypisują mnożników ruchu, ochrony ani widoczności. Zasady gry, osłony, FOB, Conquer i Extraction nadal wynikają z kontraktu AW-17 i referencyjnej symulacji WWIII. Docelowy klient może wyświetlać te dane, a ewentualny wpływ podłoża na mechanikę wymaga decyzji projektowej.

**Źródła i Kuźnia.** Geometrię oraz zakres rozgrywki porównano z [GDD](../../../docs/ALPENFRONT_v0.9_GDD.md) i plikiem [Waldpass](../../../simulation/design/maps/waldpass.json). Etap wykorzystuje dotychczasowe zasoby bez zmian generatorów Kuźni.
