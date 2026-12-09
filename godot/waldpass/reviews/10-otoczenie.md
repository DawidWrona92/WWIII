# Iteracja IV — świat poza mapą

Grywalna warstwa A ma nadal 3200 × 2000 m. Kontrakt AW-17, siatka wysokości, maska asfaltu, hydrologia, indeks podłoża, źródło wysokości PNG i maska napraw pozostały identyczne bajtowo. Drogi do zachodniego i wschodniego sektora startowego mają wizualne przedłużenia biegnące dalej do dolin. Granica jest komunikowana napisem HUD, który pojawia się przy krawędzi. Kamera RTS i pieszy inspektor zachowują dotychczasowe ograniczenie punktu na mapie.

Warstwa B sięga 940 m od krawędzi. Łączy próbki wysokości na granicy z nową rzeźbą, cieniem w zagajnikach, grupami gospodarstw, polami i dolinami dwóch istniejących cieków. Wewnętrzny skraj otoczenia ma rozstaw próbek zgodny z siatką mapy. Riedbach i Kalter Graben mają dalszy wizualny przebieg. Małe lasy rozrzedzają się ku odległym zboczom i omijają drogi oraz gospodarstwa.

Warstwa C obejmuje dalsze stoki, grzbiety, kotliny i plamy lasu. Zasięg siatki wynika z zasięgu kamery 7800 m i jej maksymalnej odległości od punktu skupienia 4350 m. Rozstaw pierścieni rośnie z odległością od mapy. Obie warstwy zewnętrzne służą wyłącznie do przedstawienia krajobrazu w Godocie.

## Odbiór

- Audyt Godota obejmuje 52 kafle otoczenia i 76 154 wierzchołki. Największy błąd wysokości na styku warstw wyniósł około 0,00002 m. Promienie na zewnątrz granicy nie wykryły kolizji.
- Ruch w warstwie A ma 2 071 prób osi tras, 3 340 prób krawędzi tras samochodowych i 341 prób dojść. Osobne próby sprawdzają strefy lądowania, platformy obserwacyjne i kolizję mostku.
- Widoki `west_edge`, `east_edge`, `east_close`, `south_edge`, `watchpoint` i `max_zoom` materiałowo pokazują rozbudowę świata także przy małej odległości i maksymalnym oddaleniu. `--no-surroundings` przywraca bazowy widok do porównań.
- Pomiary wywołań rysowania i czasu klatek są przy renderach. Sprzęt w chmurze używał programowego llvmpipe, więc pomiary czasu nie wyznaczają budżetu wydajności dla docelowej karty graficznej.
- Kompaktowe modele cywilne są eksportowane w dwóch poziomach szczegółowości, a ich instancje przełączają model po 156 m. Drobne napisy i wyposażenie wyłączają się z odległości. PBR terenu i ścian bazuje na licencjonowanym katalogu CC0 sceny. Kadłuby, elewacyjne detale i ubranie planszy są własnymi modelami i materiałami produkowanymi w projekcie. Dokumentacja źródeł i zasad wykorzystania zdjęć jest w raporcie iteracji I.
