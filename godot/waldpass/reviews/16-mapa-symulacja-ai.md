# Etap 6 — mapa 3D spięta z symulacją i AI

## Kontrakt symulacji liczony z wypieku

`simulation/design/maps/waldpass.json` nie trzyma już ręcznie wpisanej osłony, ukrycia ani długości tras. Liczy je `source/contract_sync.py` z wypieczonego terenu i obiektów. Wypiek zapisuje wynik do kontraktu, a `tests/audit_bake.py` (`test_measured_contract`) przerywa pracę, gdy kontrakt rozjedzie się z wypiekiem.

- **Osłona miejsca**: udział powierzchni w zasięgu 12 m od muru, drewna, pojazdu, skały lub budynku, z lasem (3 pnie w promieniu 12 m) i zabudową. Rów przydrożny liczy się jako pół osłony: chroni tylko leżącego strzelca.
- **Ukrycie miejsca**: las, krzewy i trawa w zasięgu 4 m oraz zabudowa.
- **Długość trasy**: długość wyprofilowanej osi drogi w 3D.

Pomiar pokazał, że ręczny kontrakt ukrywał przewagę terenu po stronie wschodniej:

| Zachód | osłona/ukrycie | Wschód | osłona/ukrycie |
|---|---:|---|---:|
| sad Oberhof (wpisane 65/80) | 41/30 | żywopłot Sattel (wpisane 65/80) | 72/56 |
| Riedweg (15/10) | 32/21 | plac drewna (60/35) | 75/75 |
| baza US (40/20) | 31/13 | baza VDV (40/20) | 31/11 |

## Neutralność mapy

Simulation Lab rozgrywa każdy seed dwa razy: normalnie i z zamienionymi stronami. Efekt pozycji to różnica wyniku US między zachodem a wschodem. 0 oznacza neutralną mapę, a wartość ujemna przewagę wschodu.

Pomiar odsłonił asymetrię w grafie dróg. Wschód jechał do lasu i do swojego rejonu wyjściowego szosą, zachód gruntówką: ten sam dystans zajmował zachodowi o 27% (las) i 42% (rejon wyjściowy) więcej czasu. Odcinki `US:HOME → wp-west-staging → wp-south-forest` są teraz szosą. Wypiek kładzie na nich asfalt. Test `aw17_flank` porównuje czas przejazdu, a nie same metry.

| Tryb (64 pary) | Efekt pozycji przed | Po |
|---|---:|---:|
| Conquer | +0,04 | +0,06 |
| Extraction | −0,23 | +0,02 |

Extraction ma teraz po 3 cele z każdej strony (dodany `obj:wp06` w rejonie wyjściowym VDV).

**Otwarte, poza mapą: balans frakcji.** Niezależnie od pozycji US wygrywa Conquer (88% meczów, wcześniej 74%), a VDV Extraction (98%, wcześniej 92%). Część zmiany w Conquer daje zmierzony kontrakt, a część flankowanie AI. Wyrównanie wymaga zmian w doktrynach i siłach stron, nie w terenie.

## AI na flankach

SharedAI wysyła piechotę bokiem, gdy przy celu widać wroga w promieniu 650 m albo pododdział ma straty. Wybiera miejsce poza bezpośrednią drogą o najlepszym ukryciu i osłonie, z objazdem najwyżej 1,5 raza dłuższym. Rozkaz ruchu przyjmuje `viaSite`. Zachowanie jest lustrzane: US obchodzi przez sad Oberhof, VDV przez żywopłot Sattel. Spokojna piechota idzie prosto.

## Resztki etapu 5

- **Rowy przydrożne**: 11,9 km wzdłuż szos i gruntówek; wcześniej powstawało 0,6 km. Dwa błędy:
  - Trasy kontraktu dzielą jezdnię, więc wygaszanie przy „innej trasie” kasowało rów na wspólnych odcinkach. Rów idzie teraz po krawędzi sumy jezdni i przerywa się tylko przy ścieżkach i miedzach.
  - Rów w kształcie V szerokości 4 m znikał na siatce wysokości o oczku 4 m. Ma teraz płaskie dno szerokości oczka siatki.
  
  Dno rowu jest wilgotne i ciemniejsze w shaderze. Łańcuchy osłon stoją za rowem (14,2 m od osi).
- **Obiekty nieosadzalne**: wypiek usuwa obiekt, którego nie da się postawić płasko, zamiast zostawiać go w powietrzu. Dziś dotyczy to 8 płotów na stromych stokach Riedhofu. Samochód z lasu został przeniesiony na płaskie miejsce.
- **Obrzeża lądowisk i baz**: pierścienie kłód i murków co ok. 41 m wokół obu baz, lądowiska zachodniego i obu rejonów wyjściowych, z przerwami na drogi.
- **Cache modeli obiektów** liczony z treści `assets.py`, a nie z samego istnienia pliku.

## Audyty

- `audit_bake`: 11 testów OK.
- `audit_tactical --check`: 96,2% podejść osłoniętych, najdłuższa luka 70 m.
- Audyt sceny Godot: 0 błędów.
- `npm test`: wszystkie zestawy OK.
