# Iteracja III — skrzyżowania i tereny przejściowe

Węzły na obu końcach drogi dolinnej miały trzy osie schodzące się pod podobnym kątem. Główna droga zachowała płynny ciąg. Boczne odnogi dochodzą poprzecznie za pomocą łuków z ciągłą styczną. Łuki są modyfikacją fizycznego przebiegu przy węzłach. Zachowano kotwice i koszty grafu Conquer i Extraction. Ścieżkę od zachodniej polany przesunięto z dala od istniejącego drożnego dojazdu do zachodniego gospodarstwa, a odcinek przy Oberhof poprowadzono między istniejącymi działkami.

Słupki stosuje się na drogach asfaltowych. Leśne łączniki zachowują użytkowy charakter bez regularnego oznakowania szosowego. Dodatkowe pasy roślinności leżą na zboczu przy placu drewna, pod rumowiskiem i na skraju polany i łąki. Młode brzozy oraz tarnina mają przestrzenne liście i gałęzie. Otwarte części łąk pozostają czytelne z kamery RTS.

Kadry `west_junction` i `east_junction` pokazują skrzyżowania z tej samej kamery przed zmianą i po niej. `polana-taktyka` i `zagajnik-taktyka` pokazują przechodzenie od otwartego terenu do podszytu z poziomu oczu. Audyt fizyki Godota obejmuje obiekty z iteracji cywilnych wzdłuż dojść i osi tras. Przeszedł bez regresji lądowisk, sektora, terenu łagodnego przy wiosce ani kontynuacji świata poza mapą.

Geometrię ustawiono w Kuźni z istniejących prymitywów i generatorów roślin. Odczyty PBR oraz licencje dla materiałów terenu pozostają we wspólnym katalogu sceny. Bramka odbiorcza sprawdza nawierzchnie, spadki, przeszkody i dostępność budynków.
