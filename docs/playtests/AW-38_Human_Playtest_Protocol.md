# Protokół playtestów ludzi — ALPENFRONT v0.9 (AW-38)

Data: 2026-12-07

## 1. Cel playtestów
Zweryfikowanie **czytelności sytuacji taktycznej**, **poczucia sprawczości gracza**, **jasności asymetrii 101st Airborne vs VDV** oraz **ergonomii rozkazów** w trybach **2D Tactical Sandbox** (`/`) oraz **Greybox 3D** (`/greybox3d`).

## 2. Procedura sesji (z zamianą frakcji i pozycji)
1. Uruchom lokalnie serwer z katalogu `simulation/`:
   ```bash
   npm run sim:view
   ```
2. Otwórz w przeglądarce `http://localhost:3085/` (widok 2D) lub `http://localhost:3085/greybox3d` (prototyp 3D).
3. Rozegraj **parę meczów** na tym samym seedzie (np. `seed = 42`):
   - **Mecz A:** Człowiek jako **USA (101st)** vs AI **VDV (`standard` / `balanced`)** na `waldpass` (Conquer) lub `eisenbruck` (Extraction).
   - **Mecz B:** Człowiek jako **VDV** vs AI **USA (`standard` / `balanced`)** na tej samej mapie i tym samym seedzie.
4. Po zakończeniu każdego meczu kliknij **„Eksport Playtest (AW-38)”** (endpoint `POST /api/sandbox/export`), co zapisze plik JSON ze schematem `alpenfront-playtest-v0.9` zawierający telemetrię, liczbę rozkazów, straty, wynik oraz notatki.

## 3. Karta oceny gracza (skala 1–5)
| Kryterium | Pytanie kontrolne | Skala |
|---|---|---|
| Czytelność terenu i LOS | Czy wysokość grani, osłona, drogi i blokady LOS (w tym dym) są natychmiast zrozumiałe? | 1–5 |
| Sprawczość dowódcy | Czy decyzje o desancie UH-60, użyciu PPK Dragon, dymu i rezerw mają odczuwalny wpływ na wynik? | 1–5 |
| Przejrzystość logistyki | Czy braki amunicji `A/X`, paliwa `F` i statusy załóg są czytelne przed wydaniem rozkazu? | 1–5 |
| Uczciwość AI | Czy AI zachowuje się wiarygodnie w ramach Fog-of-War (bez wrażenia „wszechwiedzy”)? | 1–5 |
| Odczucie asymetrii | Czy gra USA i gra VDV wymagają realnie odmiennego stylu dowodzenia? | 1–5 |

## 4. Archiwizacja wyników
Zapisane pliki `alpenfront_playtest_*.json` należy umieszczać w lokalnym katalogu sesji (poza repozytorium lub w dedykowanym folderze raportów), aby porównać wyniki par `USA ↔ VDV` oraz zidentyfikować ewentualne problemy UX przed przejściem do silnika 3D v1.0.
