# Iteracja I — osłony i ukrycie

Dodano 18 nazwanych pasów roślinności od Buchenrainu, Riedbachu i pól po Sattelwald, Scheibenbachwald i Falkenleiten. Miedze, brzegi cieku, zdziczały sad i krawędzie lasu mają własne zestawy wysokich traw, trzcin, paproci, tarniny i samosiejek. 3851 nowych instancji roślin rozmieszczono nieregularnie, z wolnym środkiem otwartych przestrzeni, wyłączeniem wody, głównych dróg, dojść i lądowisk. Zastosowano siedem oryginalnych modeli Kuźni dla roślinności, powalonego drewna i betonowych elementów przy składzie. Mniejsze rośliny znikają wcześniej niż krzewy i samosiejki.

Dwadzieścia fizycznych obiektów uzupełnia istniejące kamienne murki, głazy, pojazdy i drewno. W inspekcji mur i skała są osłoną fizyczną, drewno i pojazdy cywilne osłoną częściową. Wysoka roślinność jest ukryciem przestrzennym. Zwykłe przedmioty z kolizją mogą otrzymać wynik bez osłony, np. słupki i znaki. Wybrane pasy roślinności można porównać w widokach `riedbach-taktyka`, `miedza-taktyka`, `las-taktyka` i `sklad-taktyka`. `--no-tactical` daje ujęcie sprzed iteracji.

Godot wykrywa roślinność w pobliżu sprawdzanego punktu i prowadzi osobny promień fizyczny. Symulacja AW-17 na tym etapie nadal korzysta z wartości osłony, ukrycia i LOS zapisanych w kontrakcie stanowisk. W żadnym z silników małe zarośla nie stają się barierą dla pojazdu. Nie zmieniono zatwierdzonych współczynników walki ani rozpoznania.

Audyt Godota obejmujący drogi, dojścia i lądowiska przeszedł bez błędów. Testy wypieku i kontraktu AW-17 przeszły. Repozytorium Kuźni nie wymagało zmian.
