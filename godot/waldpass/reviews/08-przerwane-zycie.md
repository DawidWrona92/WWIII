# Iteracja II — przerwane życie

Pięć bliskich kadrów pokazuje różne historie. Przy hotelu ktoś przygotował samochód do wyjazdu, położył walizki przy otwartych drzwiach i dołożył bagaż na dach. Gdy przestała działać dostawa do sklepu, skrzynka się rozpadła i owoce potoczyły się po podwórzu. Na Passstraße koleiny schodzą z jezdni do auta z uszkodzoną oponą i szybą, przy wyłamanych sztachetach. Przy warsztacie zostawiono otwartą maskę, podnośnik i stół z narzędziami. Przy składzie pozostał zwęglony samochód i nadpalona ziemia. Autobus z otwartymi drzwiami stoi w zatoce, a dalej na uboczu pozostały zapory po niedokończonych pracach drogowych.

Sceny zastępują odpowiednie zwykłe rekwizyty z iteracji I. Pozostałe pojazdy i zdecydowana większość domów zachowują stan codziennego użycia. Zniszczenia są skupione przy miejscach zdarzeń. Wypiek zawiera osobną geometrię stłuczki i pożaru, osobne położenia części oraz niezależne warstwy śladów i zabrudzeń nawierzchni.

`dressing-incidents.json` rejestruje położenie scen, a `civil_vehicles.py` i `dressing_assets.py` składają ich modele. Przy eksporcie grupowanie geometrii po materiałach ogranicza liczbę instancji MultiMesh. Ślad poślizgu, plamy i drobne elementy nie stanowią fizycznych przeszkód.

Pełny audyt Godota obejmuje 2 071 prób osi tras, 3 340 prób krawędzi tras samochodowych, 341 prób dojść i kolizje w strefach lądowania. Kadry porównawcze można odtworzyć z `--tour-views odjazd,dostawa,pobocze,warsztat,sklad`. Stan przed iteracją daje `--dressing-through 1`.
