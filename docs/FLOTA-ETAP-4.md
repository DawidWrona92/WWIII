# Etap 4 · karta floty

[Plan i kolejność prac](PLAN-GRAFIKI.md) · [Wzorzec materiałów](GRAFIKA-WALDPASS.md)

**Baza galerii z 14 grudnia 2026** · WWIII `654ccb7` · Godot 4.6.3. Numery odpowiadają kolejności plików GLB z tej wersji, alfabetycznie najpierw w `assets/out/vehicles`, potem w `assets/out/air`. Po dodaniu modeli zachowujemy dotychczasowe numery.

**Pierwsza sesja** obejmuje kabinę i drzwi nr 14. Po sesji wpisz w odpowiednią kolumnę numer kroku i skrót commita. Kreska oznacza zadanie otwarte. Dla elementów nieobecnych w danej konstrukcji wpisz „n/d” z powodem. Przy wspólnym wypieku odnotuj wynik oględzin każdego wariantu.

| Nr | Powierzchnie | Trójkąty | Bryła i części | Wnętrze i obsada | Materiały | Ruch i LOD | Odbiór |
|---:|---:|---:|---|---|---|---|---|
| 01 | 216 | 13344 | — | — | — | — | — |
| 02 | 218 | 13552 | — | — | — | — | — |
| 03 | 226 | 12812 | — | — | — | — | — |
| 04 | 229 | 13336 | — | — | — | — | — |
| 05 | 25 | 7296 | — | — | — | — | — |
| 06 | 28 | 7312 | — | — | — | — | — |
| 07 | 27 | 7392 | — | — | — | — | — |
| 08 | 23 | 3272 | — | — | — | — | — |
| 09 | 26 | 3520 | — | — | — | — | — |
| 10 | 24 | 5884 | — | — | — | — | — |
| 11 | 26 | 3696 | — | — | — | — | — |
| 12 | 15 | 3024 | — | — | — | — | — |
| 13 | 26 | 7036 | — | — | — | — | — |
| 14 | 32 | 9384 | — | — | 4.1–4.2 · `7400be1` | — | — |
| 15 | 35 | 9408 | — | — | — | — | — |
| 16 | 34 | 9664 | — | — | — | — | — |
| 17 | 14 | 2960 | — | — | — | — | — |
| 18 | 17 | 3496 | — | — | — | — | — |
| 19 | 33 | 11556 | — | — | — | — | — |
| 20 | 28 | 9780 | — | — | — | — | — |
| 21 | 31 | 10044 | — | — | — | — | — |
| 22 | 32 | 8584 | — | — | — | — | — |
| 23 | 26 | 9624 | — | — | — | — | — |
| 24 | 23 | 6628 | — | — | — | — | — |
| 25 | 24 | 9380 | — | — | — | — | — |
| 26 | 26 | 9868 | — | — | — | — | — |
| 27 | 27 | 9644 | — | — | — | — | — |

## Jak odtworzyć pomiar

Po imporcie w Godocie utwórz jedną instancję każdego pełnego GLB. Dla wszystkich węzłów `MeshInstance3D` z siatką zsumuj `mesh.get_surface_count()` i `mesh.get_faces().size() / 3`, tak jak w `godot/tests/truck_finish.gd`. Liczymy każde wystąpienie siatki. Kolumny opisują model przed zmianami. Rzeczywistą liczbę wywołań rysowania mierzymy osobno podczas gry.

Audyt `assets/tools/qc_audit.py` przeszedł dla 50 z 50 zasobów, w tym 27 z tej tabeli. Kontrola plików nie ocenia wyglądu. Szczególnej uwagi wymagają pozycje 01–04 z 216–229 powierzchniami. Przed dodaniem detali sprawdź, które powtarzalne elementy da się scalić bez utraty ruchu.

## Co zapisać przy odbiorze modelu

- Porównanie w tych samych kadrach w słońcu, cieniu i z kamery RTS. Dla kabin także widok przez szybę i test otwarcia drzwi w podglądzie.
- Krótki przejazd lub przelot oraz zmiana odległości kamery. Sprawdź kontakt z podłożem, stabilność detali, przenikanie części i widoczność obsady.
- Wynik po zmianie dla geometrii, powierzchni i tekstur. Dołącz pomiar grupy z punktu 4.4g albo oznacz brak pomiaru GPU. Zapisz ocenę wizualną oddzielnie.
